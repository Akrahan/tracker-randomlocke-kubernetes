"""Ficha editable de cada Pokémon: nivel, estadísticas, naturaleza y ataques."""
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

from basedatos import conectar, existe_run
from rutas.encuentros import leer_captura

router = APIRouter()

ESTADISTICAS = ("hp", "attack", "defense", "sp_attack", "sp_defense", "speed")
Estadistica = Annotated[int | None, Field(default=None, ge=1, le=999)]
TextoCorto = Annotated[str, Field(min_length=1, max_length=50)]


class FichaNueva(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    level: int | None = Field(default=None, ge=1, le=100)
    nature: str | None = Field(default=None, max_length=30)
    ability: str | None = Field(default=None, max_length=50)
    item: str | None = Field(default=None, max_length=50)
    moves: list[TextoCorto] = Field(default_factory=list, max_length=4)
    hp: Estadistica = None
    attack: Estadistica = None
    defense: Estadistica = None
    sp_attack: Estadistica = None
    sp_defense: Estadistica = None
    speed: Estadistica = None
    # Las estadísticas que la web ha estimado: conservan su última lectura real en vez de crear una nueva
    estimated: list[Literal["hp", "attack", "defense", "sp_attack", "sp_defense", "speed"]] = Field(default_factory=list)


@router.get("/natures")
def naturalezas():
    with conectar() as conn:
        return conn.execute("SELECT name, increased, decreased FROM natures ORDER BY name").fetchall()


MAX_LECTURAS = 30


def lecturas_completas(ficha: dict) -> dict:
    """Las lecturas de cada estadística, de la más antigua a la más nueva. Admite los formatos anteriores: sin
    lecturas, lo guardado cuenta como leído a ese nivel; y una sola lectura en lugar de una lista."""
    lecturas = {}
    for e in ESTADISTICAS:
        guardadas = ficha["readings"].get(e)
        if isinstance(guardadas, dict):
            lecturas[e] = [guardadas]
        elif guardadas:
            lecturas[e] = guardadas
        elif ficha[e] is not None and ficha["level"] is not None:
            lecturas[e] = [{"level": ficha["level"], "value": ficha[e]}]
    return lecturas


def lecturas_nuevas(ficha: FichaNueva, anteriores: dict) -> dict:
    """Lo escrito es una lectura real a este nivel y sustituye a la que hubiera en él; lo estimado no añade nada."""
    lecturas = {}
    for e in ESTADISTICAS:
        valor = getattr(ficha, e)
        if valor is None:
            continue  # una estadística vaciada empieza de cero
        previas = anteriores.get(e, [])
        # Una lectura de antes de evolucionar (con `shift`) no es el valor de la especie actual a ese nivel
        hay_en_este_nivel = any(x["level"] == ficha.level and not x.get("shift") for x in previas)
        if ficha.level is None or (e in ficha.estimated and previas and not hay_en_este_nivel):
            if previas:
                lecturas[e] = previas
            continue
        otras = [x for x in previas if x["level"] != ficha.level]
        lecturas[e] = [*otras, {"level": ficha.level, "value": valor}][-MAX_LECTURAS:]
    return lecturas


def leer_ficha(conn, capture_id: int):
    fila = conn.execute(
        "SELECT f.level, n.name AS nature, f.ability, f.item, f.moves, f.forgotten, f.readings, f.iv_ev, "
        "f.hp, f.attack, f.defense, f.sp_attack, f.sp_defense, f.speed "
        "FROM pokemon_ficha f LEFT JOIN natures n ON n.id = f.nature_id "
        "WHERE f.capture_id = %s",
        (capture_id,),
    ).fetchone()
    # Un Pokémon sin ficha guardada todavía devuelve todo vacío
    if fila is None:
        return {"level": None, "nature": None, "ability": None, "item": None, "moves": [], "forgotten": [],
                "readings": {}, "iv_ev": None, **{e: None for e in ESTADISTICAS}}
    return {**fila, "readings": lecturas_completas(fila)}


MAX_OLVIDADOS = 20


def calcular_olvidados(olvidados: list[str], antes: list[str], ahora: list[str]) -> list[str]:
    """Los ataques que salen de los 4 huecos pasan a «Olvidados»; los que vuelven a un hueco salen de la lista.

    Se compara sin distinguir mayúsculas y se guardan los más recientes al final."""
    actuales = {m.lower() for m in ahora}
    resultado, vistos = [], set()
    for ataque in [*olvidados, *antes]:
        clave = ataque.lower()
        if clave in actuales or clave in vistos:
            continue
        vistos.add(clave)
        resultado.append(ataque)
    return resultado[-MAX_OLVIDADOS:]


@router.get("/runs/{run_id}/captures/{capture_id}/sheet")
def ver_ficha(run_id: int, capture_id: int):
    with conectar() as conn:
        existe_run(conn, run_id)
        leer_captura(conn, run_id, capture_id)
        return leer_ficha(conn, capture_id)


@router.put("/runs/{run_id}/captures/{capture_id}/sheet")
def guardar_ficha(run_id: int, capture_id: int, ficha: FichaNueva):
    with conectar() as conn:
        existe_run(conn, run_id)
        leer_captura(conn, run_id, capture_id)
        return guardar_ficha_en(conn, capture_id, ficha)


def guardar_ficha_en(conn, capture_id: int, ficha: FichaNueva):
    nature_id = None
    if ficha.nature:
        fila = conn.execute("SELECT id FROM natures WHERE lower(name) = lower(%s)", (ficha.nature,)).fetchone()
        if fila is None:
            raise HTTPException(status_code=422, detail=f"«{ficha.nature}» no es una naturaleza")
        nature_id = fila["id"]
    # FOR UPDATE: si llegan dos guardados a la vez, el segundo espera y calcula sobre el primero
    anterior = conn.execute(
        "SELECT moves, forgotten, readings, level, hp, attack, defense, sp_attack, sp_defense, speed "
        "FROM pokemon_ficha WHERE capture_id = %s FOR UPDATE",
        (capture_id,),
    ).fetchone()
    lecturas_antes = lecturas_completas(anterior) if anterior else {}
    anterior = anterior or {"moves": [], "forgotten": []}
    valores = (
        ficha.level, nature_id, ficha.ability or None, ficha.item or None, ficha.moves,
        calcular_olvidados(anterior["forgotten"], anterior["moves"], ficha.moves),
        Jsonb(lecturas_nuevas(ficha, lecturas_antes)),
        *(getattr(ficha, e) for e in ESTADISTICAS),
    )
    conn.execute(
        "INSERT INTO pokemon_ficha (capture_id, level, nature_id, ability, item, moves, forgotten, readings, "
        "hp, attack, defense, sp_attack, sp_defense, speed) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
        "ON CONFLICT (capture_id) DO UPDATE SET level = EXCLUDED.level, "
        "nature_id = EXCLUDED.nature_id, ability = EXCLUDED.ability, item = EXCLUDED.item, "
        "moves = EXCLUDED.moves, forgotten = EXCLUDED.forgotten, readings = EXCLUDED.readings, "
        "hp = EXCLUDED.hp, attack = EXCLUDED.attack, "
        "defense = EXCLUDED.defense, sp_attack = EXCLUDED.sp_attack, "
        "sp_defense = EXCLUDED.sp_defense, speed = EXCLUDED.speed, updated_at = now()",
        (capture_id, *valores),
    )
    return leer_ficha(conn, capture_id)
