"""Importación del guardado del juego."""
import csv
import unicodedata
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool

import guardado_anil
from basedatos import VIVO, conectar, existe_run
from cache import invalidar_equipo
from config import GAME_IDS
from rutas.encuentros import especie_oficial, leer_captura, marcar_muerte, reglas_bloqueando
from rutas.equipo import fijar_equipo
from rutas.evolucion import cambiar_especie
from rutas.fichas import ESTADISTICAS, FichaNueva, TextoCorto, guardar_ficha_en, leer_ficha

router = APIRouter()


# Dos pasos: «preview» lee el archivo y propone cambios sin guardar nada; «apply» recibe solo los cambios que el
# usuario ha marcado y los aplica todos en una transacción. El archivo no se guarda: solo vive en memoria.

@lru_cache(maxsize=1)
def identificadores_juego() -> dict[str, dict[str, str]]:
    """Nombres internos del juego (CLEFAIRY, SLACKOFF...) -> id de especie o nombre en español."""
    tablas: dict[str, dict[str, str]] = {"species": {}, "move": {}, "ability": {}, "nature": {}, "item": {}}
    with GAME_IDS.open(encoding="utf-8", newline="") as fichero:
        for fila in csv.DictReader(fichero):
            tablas[fila["kind"]][fila["key"]] = fila["value"]
    return tablas


def sin_acentos(texto: str | None) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto or "") if unicodedata.category(c) != "Mn").casefold().strip()


async def leer_archivo_limitado(request: Request) -> bytes:
    """Lee el cuerpo sin pasar del límite: se corta mientras llega, sin cargar antes un archivo enorme."""
    demasiado = HTTPException(status_code=413, detail="El archivo es demasiado grande para ser un guardado")
    try:
        declarado = int(request.headers.get("content-length") or 0)
    except ValueError:
        declarado = 0
    if declarado > guardado_anil.LIMITE_BYTES:
        raise demasiado
    datos = bytearray()
    async for trozo in request.stream():
        datos += trozo
        if len(datos) > guardado_anil.LIMITE_BYTES:
            raise demasiado
    return bytes(datos)


@router.post("/runs/{run_id}/import/preview")
async def importar_vista_previa(run_id: int, request: Request):
    datos = await leer_archivo_limitado(request)
    # La lectura y la base de datos son síncronas: fuera del bucle de eventos, como el resto de rutas
    return await run_in_threadpool(propuesta_importacion, run_id, datos)


@router.put("/runs/{run_id}/maps")
async def subir_mapas(run_id: int, request: Request):
    datos = await leer_archivo_limitado(request)
    return await run_in_threadpool(guardar_mapas, run_id, datos)


def guardar_mapas(run_id: int, datos: bytes) -> dict:
    """Guarda en la partida los nombres de los mapas del juego: desde entonces, los nuevos llegan con su ruta."""
    try:
        mapas = guardado_anil.leer_mapas(datos)
    except guardado_anil.GuardadoInvalido as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    with conectar() as conn:
        existe_run(conn, run_id)
        conn.execute("UPDATE runs SET map_names = %s WHERE id = %s", (Jsonb({str(k): v for k, v in mapas.items()}), run_id))
    return {"maps": len(mapas)}


@router.delete("/runs/{run_id}/maps", status_code=204)
def quitar_mapas(run_id: int):
    with conectar() as conn:
        existe_run(conn, run_id)
        conn.execute("UPDATE runs SET map_names = NULL WHERE id = %s", (run_id,))


def propuesta_importacion(run_id: int, datos: bytes) -> dict:
    try:
        guardado = guardado_anil.leer(datos)
    except guardado_anil.GuardadoInvalido as error:
        raise HTTPException(status_code=422, detail=str(error)) from None
    ids = identificadores_juego()
    sin_traducir: set[str] = set()

    def traducir(tipo: str, clave: str | None) -> str | None:
        if clave is None:
            return None
        if clave not in ids[tipo]:
            sin_traducir.add(clave)
            return clave
        return ids[tipo][clave]

    with conectar() as conn:
        existe_run(conn, run_id)
        fila_run = conn.execute("SELECT rules, map_names FROM runs WHERE id = %s", (run_id,)).fetchone()
        reglas_run, nombres_mapas = fila_run["rules"], fila_run["map_names"] or {}
        nombres = {f["id"]: f["name"] for f in conn.execute("SELECT id, name FROM species")}
        padres = {f["species_id"]: f["evolves_from"]
                  for f in conn.execute("SELECT species_id, evolves_from FROM species_stats WHERE evolves_from IS NOT NULL")}
        capturas = conn.execute(
            "SELECT c.id AS capture_id, c.route, c.species, c.details->>'nickname' AS nickname, "
            "c.details->>'game_id' AS game_id, " + VIVO + " AS alive, "
            "(SELECT s.id FROM species s WHERE lower(s.name) = lower(c.species)) AS species_id "
            "FROM encounters c WHERE c.run_id = %s AND c.event_type = 'captura' ORDER BY c.id",
            (run_id,),
        ).fetchall()
        for c in capturas:
            ficha = leer_ficha(conn, c["capture_id"])
            c["sheet"] = {k: v for k, v in ficha.items() if k not in ("readings", "forgotten")}
        equipo_actual = [f["capture_id"] for f in conn.execute(
            "SELECT capture_id FROM party WHERE run_id = %s ORDER BY position", (run_id,))]

    def familia(especie: int | None) -> int | None:
        vistos = set()
        while especie in padres and especie not in vistos:
            vistos.add(especie)
            especie = padres[especie]
        return especie

    pokemon = []
    for p in guardado["pokemon"]:
        clave_especie = ids["species"].get(p["species"])
        especie_id = int(clave_especie) if clave_especie else None
        if especie_id is None:
            sin_traducir.add(p["species"])
        pokemon.append({
            **{k: p[k] for k in ("game_id", "place", "nickname", "level", "stats", "fainted", "shiny", "map", "iv", "ev")},
            "species_id": especie_id,
            "species": nombres.get(especie_id, p["species"]),
            "nature": traducir("nature", p["nature"]),
            "ability": traducir("ability", p["ability"]),
            "item": traducir("item", p["item"]),
            "moves": [traducir("move", a) for a in p["moves"]],
            "match": None,
        })

    # Emparejar: por el identificador del juego (importaciones anteriores), por mote y, si solo hay uno, por familia
    libres = {c["capture_id"]: c for c in capturas}

    def emparejar(p: dict, c: dict, por: str) -> None:
        p["match"] = {"capture_id": c["capture_id"], "by": por}
        del libres[c["capture_id"]]

    for p in pokemon:
        c = next((c for c in libres.values() if p["game_id"] is not None and c["game_id"] == str(p["game_id"])), None)
        if c:
            emparejar(p, c, "id")
    for p in pokemon:
        if not p["match"] and p["nickname"]:
            c = next((c for c in libres.values() if c["nickname"] and sin_acentos(c["nickname"]) == sin_acentos(p["nickname"])), None)
            if c:
                emparejar(p, c, "nickname")
    for p in pokemon:
        if not p["match"] and p["species_id"]:
            iguales = [c for c in libres.values() if familia(c["species_id"]) == familia(p["species_id"])]
            if len(iguales) == 1:
                emparejar(p, iguales[0], "species")

    # El juego guarda un número de mapa. Su nombre sale primero de los ya emparejados (como lo escribió el usuario)
    # y, si no, de los nombres de los mapas del juego subidos a la partida (MapInfos.rxdata)
    por_id = {c["capture_id"]: c for c in capturas}
    rutas = {p["map"]: por_id[p["match"]["capture_id"]]["route"] for p in pokemon if p["match"] and p["map"] is not None}
    for p in pokemon:
        p["suggested_route"] = None if p["match"] else rutas.get(p["map"]) or nombres_mapas.get(str(p["map"]))

    return {
        "pokemon": pokemon,
        "tracker": capturas,
        "missing": [c["capture_id"] for c in libres.values()],
        "party": {"current": equipo_actual, "game": [p["game_id"] for p in pokemon if p["place"] == "party"]},
        "bag": [{"item": traducir("item", o["item"]), "count": o["count"]} for o in guardado["bag"]],
        "untranslated": sorted(sin_traducir),
        "discarded": guardado["discarded"],
        "death_rule": "muerte_definitiva" in reglas_run,
    }


class EstadisticasImportadas(BaseModel):
    hp: int = Field(ge=1, le=999)
    attack: int = Field(ge=1, le=999)
    defense: int = Field(ge=1, le=999)
    sp_attack: int = Field(ge=1, le=999)
    sp_defense: int = Field(ge=1, le=999)
    speed: int = Field(ge=1, le=999)


class DatosImportados(BaseModel):
    """Lo que se cambia de un Pokémon. Un campo que no se envía no se toca; `item: null` quita el objeto."""
    model_config = ConfigDict(str_strip_whitespace=True)

    game_id: int | None = Field(default=None, ge=0, le=2**32 - 1)
    species: str | None = Field(default=None, min_length=1, max_length=100)
    nickname: str | None = Field(default=None, max_length=20)
    level: int | None = Field(default=None, ge=1, le=100)
    nature: str | None = Field(default=None, max_length=30)
    ability: str | None = Field(default=None, max_length=50)
    item: str | None = Field(default=None, max_length=50)
    moves: list[TextoCorto] | None = Field(default=None, max_length=4)
    stats: EstadisticasImportadas | None = None
    # En el orden de ESTADISTICAS; se guardan con el nivel para estimar después sin volver a importar
    iv: list[Annotated[int, Field(ge=0, le=31)]] | None = Field(default=None, min_length=6, max_length=6)
    ev: list[Annotated[int, Field(ge=0, le=255)]] | None = Field(default=None, min_length=6, max_length=6)


class CambioImportado(DatosImportados):
    capture_id: int
    dead: bool = False


class NuevoImportado(DatosImportados):
    species: str = Field(min_length=1, max_length=100)
    route: str = Field(min_length=1, max_length=100)
    shiny: bool = False


class Importacion(BaseModel):
    updates: list[CambioImportado] = Field(default_factory=list, max_length=2000)
    new: list[NuevoImportado] = Field(default_factory=list, max_length=2000)
    party: list[int] | None = Field(default=None, max_length=6)  # identificadores del juego, en orden


def importar_ficha(conn, capture_id: int, datos: DatosImportados) -> None:
    """Mezcla lo importado con la ficha actual. Las estadísticas del juego quedan como lecturas reales."""
    marcados = datos.model_fields_set
    actual = leer_ficha(conn, capture_id)
    campos = {k: actual[k] for k in ("level", "nature", "ability", "item", "moves", *ESTADISTICAS)}
    for k in ("level", "nature", "ability", "item", "moves"):
        if k in marcados:
            campos[k] = getattr(datos, k)
    estimadas: list[str] = []
    if datos.stats is not None:
        campos.update(datos.stats.model_dump())
    elif campos["level"] != actual["level"]:
        estimadas = list(ESTADISTICAS)  # sin estadísticas nuevas, las de antes no son lecturas de este nivel
    guardar_ficha_en(conn, capture_id, FichaNueva(**{k: v for k, v in campos.items() if v is not None or k == "item"},
                                                  estimated=estimadas))
    if datos.iv is not None and datos.ev is not None and campos["level"] is not None:
        iv_ev = {"level": campos["level"], "iv": dict(zip(ESTADISTICAS, datos.iv)), "ev": dict(zip(ESTADISTICAS, datos.ev))}
        conn.execute("UPDATE pokemon_ficha SET iv_ev = %s WHERE capture_id = %s", (Jsonb(iv_ev), capture_id))


def anadir_detalles(conn, capture_id: int, detalles: dict) -> None:
    if detalles:
        conn.execute("UPDATE encounters SET details = COALESCE(details, '{}') || %s WHERE id = %s",
                     (Jsonb(detalles), capture_id))


@router.post("/runs/{run_id}/import/apply")
def importar_aplicar(run_id: int, importacion: Importacion):
    """Todo o nada: si un cambio no es válido, no se aplica ninguno y el error dice de qué Pokémon es."""
    with conectar() as conn:
        reglas_run = reglas_bloqueando(conn, run_id)
        for u in importacion.updates:
            quien = u.nickname or f"el Pokémon {u.capture_id}"
            try:
                captura = leer_captura(conn, run_id, u.capture_id, bloquear=True)
                if u.species:
                    nueva = especie_oficial(conn, u.species)
                    if nueva.lower() != captura["species"].lower():
                        # El juego manda: también vale una evolución no oficial (Randomlocke)
                        cambiar_especie(conn, u.capture_id, captura["species"], nueva)
                        conn.execute("UPDATE encounters SET species = %s WHERE capture_id = %s", (nueva, u.capture_id))
                detalles: dict = {}
                if u.game_id is not None:
                    detalles["game_id"] = str(u.game_id)
                if u.nickname:
                    detalles["nickname"] = u.nickname
                anadir_detalles(conn, u.capture_id, detalles)
                if u.model_fields_set & {"level", "nature", "ability", "item", "moves", "stats", "iv", "ev"}:
                    importar_ficha(conn, u.capture_id, u)
                if u.dead and not conn.execute("SELECT 1 FROM encounters WHERE capture_id = %s", (u.capture_id,)).fetchone():
                    marcar_muerte(conn, run_id, captura)
            except HTTPException as error:
                raise HTTPException(status_code=error.status_code, detail=f"{quien}: {error.detail}") from None

        for n in importacion.new:
            quien = n.nickname or n.species
            try:
                especie = especie_oficial(conn, n.species)
                # Las reglas de la partida no se aplican a lo que viene del guardado: si en el juego hay un Pokémon
                # sin mote o dos de la misma zona, por algo será (regalos, huevos, intercambios…)
                detalles = {"nickname": n.nickname} if n.nickname else {}
                if n.shiny:
                    detalles["shiny"] = True
                if n.game_id is not None:
                    detalles["game_id"] = str(n.game_id)
                fila = conn.execute(
                    "INSERT INTO encounters (run_id, event_type, route, species, details) "
                    "VALUES (%s, 'captura', %s, %s, %s) RETURNING id",
                    (run_id, n.route, especie, Jsonb(detalles) if detalles else None),
                ).fetchone()
                importar_ficha(conn, fila["id"], n)
            except HTTPException as error:
                raise HTTPException(status_code=error.status_code, detail=f"{quien}: {error.detail}") from None

        if importacion.party is not None:
            if len(set(importacion.party)) != len(importacion.party):
                raise HTTPException(status_code=409, detail="Un Pokémon no puede estar dos veces en el equipo")
            por_juego = {f["game_id"]: f["id"] for f in conn.execute(
                "SELECT id, details->>'game_id' AS game_id FROM encounters "
                "WHERE run_id = %s AND event_type = 'captura' AND details ? 'game_id'", (run_id,))}
            faltan = [g for g in importacion.party if str(g) not in por_juego]
            if faltan:
                raise HTTPException(status_code=409, detail="El equipo incluye un Pokémon que no se va a importar")
            fijar_equipo(conn, run_id, [por_juego[str(g)] for g in importacion.party])
    invalidar_equipo(run_id)
    return {"updated": len(importacion.updates), "created": len(importacion.new),
            "party": importacion.party is not None}
