"""Endpoints de salud: /livez (el proceso vive) y /status (puede atender peticiones)."""
from fastapi import APIRouter, Response

from basedatos import comprobar_db
from cache import comprobar_cache
from config import INSTANCIA

router = APIRouter()


@router.get("/livez")
async def livez():
    return {"estado": "vivo"}


@router.get("/status")
def status(response: Response):
    db_ok = comprobar_db()
    cache_estado = comprobar_cache()
    if not db_ok:
        response.status_code = 503
        estado = "down"
    elif cache_estado == "caida":
        estado = "degraded"
    else:
        estado = "ok"
    return {"estado": estado, "db": "ok" if db_ok else "down", "cache": cache_estado, "instancia": INSTANCIA}
