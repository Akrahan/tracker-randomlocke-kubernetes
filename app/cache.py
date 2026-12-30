"""Caché en Redis. Si Redis no está o se cae, la web sigue funcionando y lee de PostgreSQL."""
import json
import threading
import time

import redis
from fastapi import Response
from redis.backoff import NoBackoff
from redis.retry import Retry

from config import CACHE_ENABLED, CACHE_HOST, CACHE_PASSWORD

cache = (
    redis.Redis(
        host=CACHE_HOST,
        password=CACHE_PASSWORD,
        socket_connect_timeout=1,
        socket_timeout=1,
        retry=Retry(NoBackoff(), 0),
        decode_responses=True,
    )
    if CACHE_ENABLED
    else None
)

CACHE_VIGILANCIA_S = 3
CACHE_EQUIPO_TTL_S = 30
CACHE_ESPECIES_TTL_S = 3600
cache_estado = "ok" if CACHE_ENABLED else "no aplica"


def vigilar_cache() -> None:
    global cache_estado
    if cache is None:
        return
    while True:
        try:
            cache.ping()
            cache_estado = "ok"
        except redis.RedisError:
            cache_estado = "caida"
        time.sleep(CACHE_VIGILANCIA_S)


def iniciar_vigilancia() -> None:
    if cache is not None:
        threading.Thread(target=vigilar_cache, daemon=True).start()


def marcar_cache_caida() -> None:
    global cache_estado
    cache_estado = "caida"


def comprobar_cache() -> str:
    return cache_estado


def leer_con_cache(clave: str, ttl_s: int, consultar):
    estado = "OFF"

    if cache is not None:
        if cache_estado != "ok":
            estado = "DEGRADED"
        else:
            try:
                crudo = cache.get(clave)
                if crudo is not None:
                    return json.loads(crudo), "HIT", cache.ttl(clave)
                estado = "MISS"
            except redis.RedisError:
                marcar_cache_caida()
                estado = "DEGRADED"

    datos = consultar()

    ttl = None
    if estado == "MISS" and cache is not None:
        try:
            cache.set(clave, json.dumps(datos), ex=ttl_s)
            ttl = ttl_s
        except redis.RedisError:
            marcar_cache_caida()
            estado = "DEGRADED"

    return datos, estado, ttl


def poner_cabeceras_cache(response: Response, estado: str, ttl, inicio: float) -> None:
    response.headers["X-Cache"] = estado
    if ttl is not None and ttl >= 0:
        response.headers["X-Cache-TTL"] = str(ttl)
    response.headers["X-Latency-Ms"] = f"{(time.perf_counter() - inicio) * 1000:.1f}"


def invalidar_equipo(run_id: int) -> None:
    # Con la caché marcada como caída no se intenta borrar: cada intento esperaba ~1,7 s (búsqueda DNS del
    # contenedor parado). Redis no guarda nada en disco, así que al volver está vacío y no hay nada viejo que borrar.
    if cache is None or cache_estado != "ok":
        return
    try:
        cache.delete(f"team:{run_id}")
    except redis.RedisError:
        marcar_cache_caida()
