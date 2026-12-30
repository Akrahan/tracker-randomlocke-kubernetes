"""Punto de entrada de la web: crea la aplicación y une las piezas. Cada grupo de rutas está en `rutas/`."""
import mimetypes
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

import cache
import metricas
from carga_inicial import inicializar_db
from config import ENABLE_DOCS, INICIALIZAR_DB, INSTANCIA
from rutas import ataques, catalogos, encuentros, equipo, evolucion, fichas, importacion, partidas, salud

# La imagen slim no conoce .woff2: sin esto, las tipografías se servirían como application/octet-stream.
mimetypes.add_type("font/woff2", ".woff2")


@asynccontextmanager
async def lifespan(app: FastAPI):
    if INICIALIZAR_DB:
        inicializar_db()
    cache.iniciar_vigilancia()
    yield


app = FastAPI(
    title="Tracker Randomlocke",
    lifespan=lifespan,
    docs_url="/docs" if ENABLE_DOCS else None,
    redoc_url="/redoc" if ENABLE_DOCS else None,
    openapi_url="/openapi.json" if ENABLE_DOCS else None,
)
metricas.activar(app)


@app.middleware("http")
async def no_cachear_interfaz(request, call_next):
    # El HTML, el JS y el CSS cambian con cada versión: el navegador debe comprobar siempre si hay uno nuevo
    # (si no ha cambiado, el servidor responde 304 y no se descarga de nuevo). Sin esto, el navegador podía
    # mezclar un index.html nuevo con un app.js antiguo guardado en caché y la página dejaba de funcionar.
    respuesta = await call_next(request)
    ruta = request.url.path
    if ruta == "/" or ruta.endswith((".html", ".js", ".css")):
        respuesta.headers["Cache-Control"] = "no-cache"
    respuesta.headers["X-Instancia"] = INSTANCIA
    return respuesta


for modulo in (salud, partidas, encuentros, equipo, fichas, evolucion, ataques, catalogos, importacion):
    app.include_router(modulo.router)

# Al final: «/» recoge todo lo que no sea una ruta de la API
app.mount("/", StaticFiles(directory=Path(__file__).with_name("static"), html=True), name="static")
