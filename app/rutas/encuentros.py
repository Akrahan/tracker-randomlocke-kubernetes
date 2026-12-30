"""Encuentros de una partida: capturas, fallos, muertes y correcciones."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from basedatos import COLUMNAS_ESPECIE, conectar, existe_run
from cache import invalidar_equipo

router = APIRouter()


class EventoNuevo(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    # La muerte no va aquí: es de una captura concreta (POST /runs/{id}/captures/{id}/death)
    event_type: Literal["captura", "fallo"]
    route: str = Field(min_length=1, max_length=100)
    species: str = Field(min_length=1, max_length=100)
    nickname: str | None = Field(default=None, max_length=20)
    shiny: bool = False


def reglas_bloqueando(conn, run_id: int) -> dict:
    """Las reglas de la partida. FOR UPDATE: comprobar y escribir no es atómico; así dos peticiones a la vez
    no se saltan las reglas."""
    partida = conn.execute("SELECT rules FROM runs WHERE id = %s FOR UPDATE", (run_id,)).fetchone()
    if partida is None:
        raise HTTPException(status_code=404, detail="La partida no existe")
    return partida["rules"]


def especie_oficial(conn, nombre: str) -> str:
    """Solo especies que existen: se busca sin distinguir mayúsculas y se devuelve el nombre oficial
    («pikachu» → «Pikachu»). Así no se cuelan especies inventadas ni erratas."""
    especie = conn.execute("SELECT name FROM species WHERE lower(name) = lower(%s)", (nombre,)).fetchone()
    if especie is None:
        raise HTTPException(
            status_code=422,
            detail=f"«{nombre}» no es una especie de la lista. Elige una de las sugerencias.",
        )
    return especie["name"]


def detalles_captura(nickname: str | None, shiny: bool) -> Jsonb | None:
    detalles: dict = {}
    if nickname:
        detalles["nickname"] = nickname
    if shiny:
        detalles["shiny"] = True
    return Jsonb(detalles) if detalles else None


def comprobar_reglas_evento(conn, run_id: int, evento: "EventoNuevo", reglas_run: dict, excluir: int | None = None,
                            pedir_mote: bool = True, comprobar_zona: bool = True,
                            comprobar_variocolor: bool = True) -> None:
    """Hace cumplir las reglas de la partida (runs.rules, nunca el modo) al registrar o corregir un encuentro.
    `excluir` es la captura que se está corrigiendo: no cuenta como otro encuentro de su zona.
    Al corregir, lo que no cambia no se vuelve a exigir: un Pokémon importado tal cual del juego puede estar
    fuera de las reglas (sin mote, en una zona repetida o variocolor sin la cláusula), y eso no impide corregirlo."""
    captura = evento.event_type == "captura"
    if evento.shiny and not captura:
        raise HTTPException(status_code=422, detail="Solo una captura puede ser variocolor")
    if evento.shiny and comprobar_variocolor and "clausula_variocolor" not in reglas_run:
        raise HTTPException(status_code=422, detail="Esta partida no tiene la cláusula de variocolor")
    if captura and pedir_mote and "motes_obligatorios" in reglas_run and not evento.nickname:
        raise HTTPException(status_code=422, detail="En esta partida los motes son obligatorios")
    # Una captura variocolor no gasta el encuentro de la zona: ni se limita ni cuenta para los siguientes
    if comprobar_zona and "primer_encuentro" in reglas_run and not evento.shiny and conn.execute(
        "SELECT 1 FROM encounters WHERE run_id = %s AND lower(route) = lower(%s) AND id IS DISTINCT FROM %s "
        "AND event_type IN ('captura', 'fallo') AND details->>'shiny' IS NULL",
        (run_id, evento.route, excluir),
    ).fetchone():
        raise HTTPException(status_code=409, detail="Esa zona ya tiene su primer encuentro")


@router.post("/runs/{run_id}/events", status_code=201)
def registrar_evento(run_id: int, evento: EventoNuevo):
    with conectar() as conn:
        reglas_run = reglas_bloqueando(conn, run_id)
        nombre_especie = especie_oficial(conn, evento.species)
        comprobar_reglas_evento(conn, run_id, evento, reglas_run)
        detalles = detalles_captura(evento.nickname if evento.event_type == "captura" else None, evento.shiny)

        fila = conn.execute(
            "INSERT INTO encounters (run_id, event_type, route, species, details) "
            "VALUES (%s, %s, %s, %s, %s) "
            "RETURNING id, run_id, event_type, route, species, created_at",
            (run_id, evento.event_type, evento.route, nombre_especie, detalles),
        ).fetchone()

    invalidar_equipo(run_id)
    return fila


@router.get("/runs/{run_id}/encounters")
def listar_eventos(run_id: int):
    with conectar() as conn:
        existe_run(conn, run_id)
        return conn.execute(
            "SELECT c.id, c.event_type, c.route, c.species, c.details->>'nickname' AS nickname, c.created_at, "
            "(SELECT s.id FROM species s WHERE lower(s.name) = lower(c.species)) AS species_id "
            "FROM encounters c WHERE c.run_id = %s ORDER BY c.id",
            (run_id,),
        ).fetchall()


# ---------- Una captura concreta ----------
def leer_captura(conn, run_id: int, capture_id: int, bloquear: bool = False):
    """Devuelve la captura o da 404. Los id son de toda la base de datos: hay que comprobar que sea de esta partida,
    o desde la dirección se podría tocar un Pokémon de otra. Con `bloquear`, otra petición sobre el mismo Pokémon
    espera a que termine esta transacción."""
    fila = conn.execute(
        "SELECT id, route, species FROM encounters WHERE id = %s AND run_id = %s AND event_type = 'captura'"
        + (" FOR UPDATE" if bloquear else ""),
        (capture_id, run_id),
    ).fetchone()
    if fila is None:
        raise HTTPException(status_code=404, detail="Ese Pokémon no está en esta partida")
    return fila


class CapturaCorregida(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    route: str = Field(min_length=1, max_length=100)
    species: str = Field(min_length=1, max_length=100)
    nickname: str | None = Field(default=None, max_length=20)
    shiny: bool = False


@router.put("/runs/{run_id}/captures/{capture_id}")
def corregir_captura(run_id: int, capture_id: int, datos: CapturaCorregida):
    """Corrige un error al registrar. Conserva el id, así que el Pokémon no pierde su ficha, su sitio en el equipo
    ni su muerte. Como al eliminar, un error de escritura no es historia de la partida: se modifica de verdad."""
    with conectar() as conn:
        reglas_run = reglas_bloqueando(conn, run_id)
        leer_captura(conn, run_id, capture_id)
        nombre_especie = especie_oficial(conn, datos.species)
        evento = EventoNuevo(event_type="captura", route=datos.route, species=nombre_especie,
                             nickname=datos.nickname, shiny=datos.shiny)
        # Lo que no cambia no se vuelve a exigir (puede venir así del guardado del juego)
        antes = conn.execute("SELECT route, details->>'nickname' AS mote, (details->>'shiny') IS NOT NULL AS shiny "
                             "FROM encounters WHERE id = %s", (capture_id,)).fetchone()
        comprobar_reglas_evento(
            conn, run_id, evento, reglas_run, excluir=capture_id, pedir_mote=bool(antes["mote"]),
            comprobar_zona=antes["route"].lower() != datos.route.lower() or antes["shiny"] != datos.shiny,
            comprobar_variocolor=not antes["shiny"],
        )
        fila = conn.execute(
            # Se cambian el mote y el variocolor; lo demás de `details` (el identificador del juego) se conserva
            "UPDATE encounters SET route = %s, species = %s, "
            "details = (COALESCE(details, '{}') - 'nickname' - 'shiny') || COALESCE(%s, '{}'::jsonb) WHERE id = %s "
            "RETURNING id, run_id, event_type, route, species, created_at",
            (datos.route, nombre_especie, detalles_captura(datos.nickname, datos.shiny), capture_id),
        ).fetchone()
        # La fila de la muerte guarda una copia de la ruta y la especie
        conn.execute(
            "UPDATE encounters SET route = %s, species = %s WHERE capture_id = %s",
            (datos.route, nombre_especie, capture_id),
        )
    invalidar_equipo(run_id)
    return fila


@router.post("/runs/{run_id}/captures/{capture_id}/death", status_code=201)
def registrar_muerte(run_id: int, capture_id: int):
    with conectar() as conn:
        existe_run(conn, run_id)
        captura = leer_captura(conn, run_id, capture_id, bloquear=True)  # para que dos peticiones no creen dos muertes
        if conn.execute("SELECT 1 FROM encounters WHERE capture_id = %s", (capture_id,)).fetchone():
            raise HTTPException(status_code=409, detail="Ese Pokémon ya está debilitado")
        fila = marcar_muerte(conn, run_id, captura)
    invalidar_equipo(run_id)
    return fila


def marcar_muerte(conn, run_id: int, captura):
    return conn.execute(
        "INSERT INTO encounters (run_id, event_type, route, species, capture_id) "
        "VALUES (%s, 'muerte', %s, %s, %s) "
        "RETURNING id, run_id, event_type, route, species, created_at, capture_id",
        (run_id, captura["route"], captura["species"], captura["id"]),
    ).fetchone()


# ---------- Corregir errores ----------
# Decisión del 27 oct. (opción A): un error de escritura no es historia de la partida, así que se BORRA de verdad
# (el registro sigue siendo append-only para lo que sí pasó).

@router.delete("/runs/{run_id}/captures/{capture_id}/death", status_code=204)
def revivir(run_id: int, capture_id: int):
    with conectar() as conn:
        existe_run(conn, run_id)
        leer_captura(conn, run_id, capture_id)
        if not conn.execute("DELETE FROM encounters WHERE capture_id = %s", (capture_id,)).rowcount:
            raise HTTPException(status_code=404, detail="Ese Pokémon no está debilitado")
    invalidar_equipo(run_id)


@router.delete("/runs/{run_id}/encounters/{encounter_id}", status_code=204)
def eliminar_encuentro(run_id: int, encounter_id: int):
    with conectar() as conn:
        existe_run(conn, run_id)
        if conn.execute(
            "SELECT 1 FROM encounters WHERE id = %s AND run_id = %s AND event_type IN ('captura', 'fallo')",
            (encounter_id, run_id),
        ).fetchone() is None:
            raise HTTPException(status_code=404, detail="Ese encuentro no está en esta partida")
        # Todo en una transacción: la ficha, el sitio en el equipo, la muerte (si la hay) y la captura o el fallo
        conn.execute("DELETE FROM pokemon_ficha WHERE capture_id = %s", (encounter_id,))
        conn.execute("DELETE FROM party WHERE capture_id = %s", (encounter_id,))
        conn.execute("DELETE FROM encounters WHERE capture_id = %s", (encounter_id,))
        conn.execute("DELETE FROM encounters WHERE id = %s", (encounter_id,))
    invalidar_equipo(run_id)


@router.get("/runs/{run_id}/graveyard")
def cementerio(run_id: int):
    with conectar() as conn:
        existe_run(conn, run_id)
        return conn.execute(
            "SELECT c.id AS capture_id, c.route, c.species, c.details->>'nickname' AS nickname, "
            "m.created_at AS muerto_en, "
            + COLUMNAS_ESPECIE + " "
            "FROM encounters c "
            "JOIN encounters m ON m.capture_id = c.id "
            "WHERE c.run_id = %s AND c.event_type = 'captura' "
            "ORDER BY m.created_at",
            (run_id,),
        ).fetchall()
