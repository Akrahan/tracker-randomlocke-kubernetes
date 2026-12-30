"""Pruebas de salud, base de datos y Redis. Con CON_REDIS=false se prueba un entorno sin caché, como dev."""
import json
import os
import urllib.request

import pytest

BASE = os.environ.get("BASE_URL", "http://web:8000")
CON_REDIS = os.environ.get("CON_REDIS", "true") == "true"


def pide(metodo, ruta, datos=None):
    cuerpo = json.dumps(datos).encode() if datos is not None else None
    req = urllib.request.Request(BASE + ruta, data=cuerpo, method=metodo, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        texto = r.read()
        return json.loads(texto) if texto else None, r.headers


@pytest.fixture
def partida():
    run, _ = pide("POST", "/runs", {"name": "ZZ prueba"})
    yield run["id"]
    pide("DELETE", f"/runs/{run['id']}")


def test_livez():
    assert pide("GET", "/livez")[0] == {"estado": "vivo"}


def test_status():
    estado, _ = pide("GET", "/status")
    assert estado["db"] == "ok"
    assert estado["cache"] == ("ok" if CON_REDIS else "no aplica")


def test_db_guarda_y_lee(partida):
    partidas, _ = pide("GET", "/runs")
    assert partida in [p["id"] for p in partidas]


@pytest.mark.skipif(not CON_REDIS, reason="este entorno no usa Redis")
def test_redis_guarda_e_invalida(partida):
    equipo = f"/runs/{partida}/team"
    assert pide("GET", equipo)[1]["X-Cache"] == "MISS"
    assert pide("GET", equipo)[1]["X-Cache"] == "HIT"
    pide("POST", f"/runs/{partida}/events", {"event_type": "captura", "route": "Ruta 1", "species": "Pikachu"})
    datos, cabeceras = pide("GET", equipo)
    assert cabeceras["X-Cache"] == "MISS"
    assert [p["species"] for p in datos] == ["Pikachu"]
