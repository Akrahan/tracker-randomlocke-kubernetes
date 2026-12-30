"""Pokémon vivos de una partida y equipo de seis."""
import time

from fastapi import APIRouter, HTTPException, Response
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field

from basedatos import COLUMNAS_ESPECIE, VIVO, conectar, existe_run
from cache import CACHE_EQUIPO_TTL_S, leer_con_cache, poner_cabeceras_cache

router = APIRouter()


def leer_equipo(run_id: int):
    def consultar():
        with conectar() as conn:
            existe_run(conn, run_id)
            return jsonable_encoder(
                conn.execute(
                    "SELECT c.id AS capture_id, c.route, c.species, c.details->>'nickname' AS nickname, c.created_at, "
                    + COLUMNAS_ESPECIE + " "
                    "FROM encounters c "
                    "WHERE c.run_id = %s AND c.event_type = 'captura' "
                    "AND " + VIVO + " "
                    "ORDER BY c.created_at",
                    (run_id,),
                ).fetchall()
            )

    return leer_con_cache(f"team:{run_id}", CACHE_EQUIPO_TTL_S, consultar)


@router.get("/runs/{run_id}/team")
def equipo_activo(run_id: int, response: Response):
    inicio = time.perf_counter()
    datos, estado, ttl = leer_equipo(run_id)
    poner_cabeceras_cache(response, estado, ttl, inicio)
    return datos


def leer_party(conn, run_id: int):
    return conn.execute(
        "SELECT p.position, c.id AS capture_id, c.route, c.species, c.details->>'nickname' AS nickname, "
        + VIVO + " AS alive, "
        + COLUMNAS_ESPECIE + " "
        "FROM party p "
        "JOIN encounters c ON c.id = p.capture_id "
        "WHERE p.run_id = %s ORDER BY p.position",
        (run_id,),
    ).fetchall()


class EquipoNuevo(BaseModel):
    captures: list[int] = Field(max_length=6)


@router.get("/runs/{run_id}/party")
def equipo(run_id: int):
    with conectar() as conn:
        existe_run(conn, run_id)
        return leer_party(conn, run_id)


@router.put("/runs/{run_id}/party")
def cambiar_equipo(run_id: int, equipo: EquipoNuevo):
    if len(set(equipo.captures)) != len(equipo.captures):
        raise HTTPException(status_code=409, detail="Un Pokémon no puede estar dos veces en el equipo")

    with conectar() as conn:
        existe_run(conn, run_id)
        return fijar_equipo(conn, run_id, equipo.captures)


def fijar_equipo(conn, run_id: int, ids: list[int]):
    """Comprueba y sustituye el equipo entero (sin repetidos ya comprobados)."""
    capturas = {
        fila["id"]: fila
        for fila in conn.execute(
            "SELECT c.id, c.route, " + VIVO + " AS vivo "
            "FROM encounters c WHERE c.run_id = %s AND c.event_type = 'captura'",
            (run_id,),
        )
    }
    actuales = {fila["capture_id"] for fila in conn.execute("SELECT capture_id FROM party WHERE run_id = %s", (run_id,))}

    for capture_id in ids:
        if capture_id not in capturas:
            raise HTTPException(status_code=409, detail="Ese Pokémon no está en esta partida")
        if not capturas[capture_id]["vivo"] and capture_id not in actuales:
            raise HTTPException(status_code=409, detail=f"El Pokémon de «{capturas[capture_id]['route']}» está debilitado")

    conn.execute("DELETE FROM party WHERE run_id = %s", (run_id,))
    for posicion, capture_id in enumerate(ids, start=1):
        conn.execute(
            "INSERT INTO party (run_id, capture_id, position) VALUES (%s, %s, %s)",
            (run_id, capture_id, posicion),
        )
    return leer_party(conn, run_id)
