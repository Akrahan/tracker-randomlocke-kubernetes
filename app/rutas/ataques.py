"""Ataques añadidos a mano en una partida."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from basedatos import conectar, existe_run
from rutas.fichas import TextoCorto

router = APIRouter()


class AtaqueManual(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: TextoCorto
    type: str | None = Field(default=None, max_length=20)
    category: Literal["physical", "special", "status"] | None = None
    power: int | None = Field(default=None, ge=1, le=999)
    accuracy: int | None = Field(default=None, ge=1, le=100)
    pp: int | None = Field(default=None, ge=1, le=99)
    description: str | None = Field(default=None, max_length=500)


CONSULTA_ATAQUES_PARTIDA = (
    "SELECT m.name, t.identifier AS type, t.name AS type_name, m.category, m.power, m.accuracy, m.pp, m.description "
    "FROM run_moves m LEFT JOIN types t ON t.id = m.type_id WHERE m.run_id = %s "
)


@router.get("/runs/{run_id}/moves")
def ataques_de_partida(run_id: int):
    with conectar() as conn:
        existe_run(conn, run_id)
        return conn.execute(CONSULTA_ATAQUES_PARTIDA + "ORDER BY m.name", (run_id,)).fetchall()


@router.put("/runs/{run_id}/moves")
def guardar_ataque_de_partida(run_id: int, ataque: AtaqueManual):
    with conectar() as conn:
        existe_run(conn, run_id)
        if conn.execute("SELECT 1 FROM moves WHERE lower(name) = lower(%s)", (ataque.name,)).fetchone():
            raise HTTPException(status_code=409, detail=f"«{ataque.name}» ya está en la lista oficial")
        type_id = None
        if ataque.type:
            fila = conn.execute("SELECT id FROM types WHERE identifier = %s", (ataque.type,)).fetchone()
            if fila is None:
                raise HTTPException(status_code=422, detail=f"«{ataque.type}» no es un tipo")
            type_id = fila["id"]
        conn.execute(
            "INSERT INTO run_moves (run_id, name, type_id, category, power, accuracy, pp, description) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (run_id, lower(name)) DO UPDATE SET "
            "name = EXCLUDED.name, type_id = EXCLUDED.type_id, category = EXCLUDED.category, power = EXCLUDED.power, "
            "accuracy = EXCLUDED.accuracy, pp = EXCLUDED.pp, description = EXCLUDED.description",
            (run_id, ataque.name, type_id, ataque.category, ataque.power, ataque.accuracy, ataque.pp, ataque.description or None),
        )
        return conn.execute(CONSULTA_ATAQUES_PARTIDA + "AND lower(m.name) = lower(%s)", (run_id, ataque.name)).fetchone()
