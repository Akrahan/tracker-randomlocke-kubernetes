"""Evoluciones: datos oficiales y cambio de especie de una captura."""
from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from basedatos import conectar, existe_run
from cache import invalidar_equipo
from rutas.encuentros import especie_oficial, leer_captura
from rutas.fichas import ESTADISTICAS, lecturas_completas

router = APIRouter()


class Evolucion(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    species: str = Field(min_length=1, max_length=100)


def bases_de_especie(conn, nombre: str):
    return conn.execute(
        "SELECT b.hp, b.attack, b.defense, b.sp_attack, b.sp_defense, b.speed "
        "FROM species s JOIN species_stats b ON b.species_id = s.id WHERE lower(s.name) = lower(%s)",
        (nombre,),
    ).fetchone()


def es_evolucion_de(conn, nueva: str, anterior: str) -> bool:
    """Sube por la cadena desde la especie nueva buscando la anterior."""
    return conn.execute(
        "WITH RECURSIVE cadena AS ("
        " SELECT b.evolves_from FROM species_stats b JOIN species s ON s.id = b.species_id WHERE lower(s.name) = lower(%s)"
        " UNION ALL"
        " SELECT b.evolves_from FROM species_stats b JOIN cadena c ON b.species_id = c.evolves_from"
        ") SELECT 1 FROM cadena c JOIN species s ON s.id = c.evolves_from WHERE lower(s.name) = lower(%s)",
        (nueva, anterior),
    ).fetchone() is not None


@router.get("/species/evolution-data")
def datos_de_evolucion():
    """Lo que la web necesita para evolucionar sola: nombre, tipos, bases y evoluciones oficiales de cada especie."""
    with conectar() as conn:
        filas = conn.execute(
            "SELECT s.id, s.name, b.hp, b.attack, b.defense, b.sp_attack, b.sp_defense, b.speed, "
            "b.evolves_from, b.evolution_level, b.evolution_auto, "
            "(SELECT coalesce(json_agg(json_build_object('name', t.name, 'identifier', t.identifier) ORDER BY st.slot), '[]') "
            " FROM species_types st JOIN types t ON t.id = st.type_id WHERE st.species_id = s.id) AS types "
            "FROM species s JOIN species_stats b ON b.species_id = s.id ORDER BY s.id"
        ).fetchall()
    datos = {
        f["id"]: {"name": f["name"], "types": f["types"], "bases": {e: f[e] for e in ESTADISTICAS}, "evolutions": []}
        for f in filas
    }
    for f in filas:
        if f["evolves_from"] in datos:
            datos[f["evolves_from"]]["evolutions"].append(
                {"to": f["id"], "level": f["evolution_level"], "auto": f["evolution_auto"]}
            )
    return datos


@router.post("/runs/{run_id}/captures/{capture_id}/evolve")
def evolucionar(run_id: int, capture_id: int, datos: Evolucion):
    """El registro pasa a ser de la nueva especie; no comprueba reglas de encuentro porque no es un encuentro. Solo
    admite evoluciones oficiales, directas o de más adelante en la cadena (subir varios niveles de golpe). Si el juego
    las cambia, la especie se corrige con «Corregir datos»."""
    with conectar() as conn:
        existe_run(conn, run_id)
        captura = leer_captura(conn, run_id, capture_id, bloquear=True)
        if conn.execute("SELECT 1 FROM encounters WHERE capture_id = %s", (capture_id,)).fetchone():
            raise HTTPException(status_code=409, detail="Un Pokémon debilitado no puede evolucionar")
        nueva = especie_oficial(conn, datos.species)
        if nueva.lower() == captura["species"].lower():
            raise HTTPException(status_code=409, detail=f"Ya es {nueva}")
        if not es_evolucion_de(conn, nueva, captura["species"]):
            raise HTTPException(status_code=422, detail=f"{nueva} no es una evolución de {captura['species']}")
        cambiar_especie(conn, capture_id, captura["species"], nueva)
    invalidar_equipo(run_id)
    return {"capture_id": capture_id, "species": nueva}


def cambiar_especie(conn, capture_id: int, anterior: str, nueva: str) -> None:
    """IV y EV no cambian: q solo varía en 2·(base nueva − base vieja). Las lecturas guardan ese desplazamiento."""
    conn.execute("UPDATE encounters SET species = %s WHERE id = %s", (nueva, capture_id))
    ficha = conn.execute(
        "SELECT readings, level, hp, attack, defense, sp_attack, sp_defense, speed "
        "FROM pokemon_ficha WHERE capture_id = %s FOR UPDATE",
        (capture_id,),
    ).fetchone()
    if ficha:
        antes, despues = bases_de_especie(conn, anterior), bases_de_especie(conn, nueva)
        lecturas = {}
        if antes and despues:  # una especie anterior a la lista no tiene bases: sus lecturas no se pueden convertir
            for e, lista in lecturas_completas(ficha).items():
                extra = 2 * (despues[e] - antes[e])
                lecturas[e] = [{**x, "shift": x.get("shift", 0) + extra} for x in lista]
        conn.execute("UPDATE pokemon_ficha SET readings = %s, updated_at = now() WHERE capture_id = %s",
                     (Jsonb(lecturas), capture_id))
