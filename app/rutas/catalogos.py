"""Catálogos de consulta: especies, ataques, habilidades y tabla de tipos."""
import time

from fastapi import APIRouter, HTTPException, Query, Response

from basedatos import conectar, escapar_like
from cache import CACHE_ESPECIES_TTL_S, leer_con_cache, poner_cabeceras_cache

router = APIRouter()


def leer_especies(prefijo: str, limit: int):
    def consultar():
        with conectar() as conn:
            filas = conn.execute(
                "SELECT name FROM species WHERE lower(name) LIKE %s ORDER BY name LIMIT %s",
                (escapar_like(prefijo) + "%", limit),
            ).fetchall()
        return [fila["name"] for fila in filas]

    return leer_con_cache(f"species:{prefijo}:{limit}", CACHE_ESPECIES_TTL_S, consultar)


@router.get("/species")
def buscar_especies(
    response: Response,
    q: str = Query(min_length=1, max_length=50),
    limit: int = Query(10, ge=1, le=20),
):
    inicio = time.perf_counter()
    prefijo = q.strip().lower()
    if not prefijo:
        return []
    datos, estado, ttl = leer_especies(prefijo, limit)
    poner_cabeceras_cache(response, estado, ttl, inicio)
    return datos


# ---------- Lo que puede aprender cada especie (C2) ----------
ORDEN_METODO = "CASE sm.method WHEN 'level-up' THEN 0 WHEN 'machine' THEN 1 WHEN 'tutor' THEN 2 ELSE 3 END"


def leer_aprendizaje(species_id: int):
    def consultar():
        with conectar() as conn:
            if conn.execute("SELECT 1 FROM species WHERE id = %s", (species_id,)).fetchone() is None:
                return None
            habilidades = conn.execute(
                "SELECT a.name, sa.hidden FROM species_abilities sa JOIN abilities a ON a.id = sa.ability_id "
                "WHERE sa.species_id = %s ORDER BY sa.slot",
                (species_id,),
            ).fetchall()
            ataques = conn.execute(
                "SELECT m.name, sm.method, sm.level FROM species_moves sm JOIN moves m ON m.id = sm.move_id "
                f"WHERE sm.species_id = %s ORDER BY {ORDEN_METODO}, sm.level, m.name",
                (species_id,),
            ).fetchall()
        return {"abilities": habilidades, "moves": ataques}

    return leer_con_cache(f"learnset:{species_id}", CACHE_ESPECIES_TTL_S, consultar)


@router.get("/species/{species_id}/learnset")
def aprendizaje(species_id: int, response: Response):
    inicio = time.perf_counter()
    datos, estado, ttl = leer_aprendizaje(species_id)
    if datos is None:
        raise HTTPException(status_code=404, detail="Esa especie no existe")
    poner_cabeceras_cache(response, estado, ttl, inicio)
    return datos


# ---------- Catálogos de ataques y habilidades ----------
@router.get("/moves")
def catalogo_ataques(response: Response):
    def consultar():
        with conectar() as conn:
            return conn.execute(
                "SELECT m.name, t.identifier AS type, t.name AS type_name, m.category, m.power, m.accuracy, m.pp, "
                "m.description FROM moves m LEFT JOIN types t ON t.id = m.type_id ORDER BY m.name"
            ).fetchall()

    inicio = time.perf_counter()
    datos, estado, ttl = leer_con_cache("catalog:moves", CACHE_ESPECIES_TTL_S, consultar)
    poner_cabeceras_cache(response, estado, ttl, inicio)
    return datos


@router.get("/abilities")
def catalogo_habilidades(response: Response):
    def consultar():
        with conectar() as conn:
            return conn.execute("SELECT name, description FROM abilities ORDER BY name").fetchall()

    inicio = time.perf_counter()
    datos, estado, ttl = leer_con_cache("catalog:abilities", CACHE_ESPECIES_TTL_S, consultar)
    poner_cabeceras_cache(response, estado, ttl, inicio)
    return datos


# ---------- Tabla de tipos ----------
def leer_tabla_tipos():
    def consultar():
        with conectar() as conn:
            tipos = conn.execute("SELECT id, identifier, name FROM types ORDER BY id").fetchall()
            eficacias = conn.execute("SELECT attack_type_id, target_type_id, factor FROM type_efficacy").fetchall()
        identificador = {t["id"]: t["identifier"] for t in tipos}
        factores = {t["identifier"]: {} for t in tipos}
        for e in eficacias:
            factores[identificador[e["attack_type_id"]]][identificador[e["target_type_id"]]] = e["factor"] / 100
        return {"types": [{"identifier": t["identifier"], "name": t["name"]} for t in tipos], "factors": factores}

    return leer_con_cache("typechart", CACHE_ESPECIES_TTL_S, consultar)


@router.get("/types/chart")
def tabla_tipos(response: Response):
    inicio = time.perf_counter()
    datos, estado, ttl = leer_tabla_tipos()
    poner_cabeceras_cache(response, estado, ttl, inicio)
    return datos
