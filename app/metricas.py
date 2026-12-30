"""Métricas HTTP de la web en formato de Prometheus."""
import time

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

PETICIONES = Counter("http_peticiones", "Peticiones HTTP atendidas", ["metodo", "ruta", "codigo"])
DURACION = Histogram("http_duracion_segundos", "Tiempo de respuesta de las peticiones HTTP", ["metodo", "ruta"])
RUTAS_SIN_MEDIR = {"/livez", "/status", "/metrics"}


async def medir_peticiones(request: Request, call_next):
    if request.url.path in RUTAS_SIN_MEDIR:
        return await call_next(request)
    inicio = time.perf_counter()
    codigo = 500
    try:
        respuesta = await call_next(request)
        codigo = respuesta.status_code
        return respuesta
    finally:
        ruta = getattr(request.scope.get("route"), "path", "estaticos")
        PETICIONES.labels(request.method, ruta, codigo).inc()
        DURACION.labels(request.method, ruta).observe(time.perf_counter() - inicio)


async def ver_metricas():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


def activar(app: FastAPI) -> None:
    app.middleware("http")(medir_peticiones)
    app.add_api_route("/metrics", ver_metricas, include_in_schema=False)
