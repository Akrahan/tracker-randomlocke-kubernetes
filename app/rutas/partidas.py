"""Partidas: crear, listar, renombrar y eliminar."""
from fastapi import APIRouter, HTTPException
from psycopg.types.json import Jsonb
from pydantic import BaseModel, ConfigDict, Field

import reglas
from basedatos import VIVO, conectar, existe_run
from cache import invalidar_equipo

router = APIRouter()


class RunNueva(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    # Sin modo, «normal» (sin reglas): así quien la creaba solo con el nombre sigue funcionando igual
    mode: reglas.Modo = "normal"


class RunEditada(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)


@router.patch("/runs/{run_id}")
def renombrar_run(run_id: int, run: RunEditada):
    with conectar() as conn:
        fila = conn.execute(
            "UPDATE runs SET name = %s WHERE id = %s RETURNING id, name, created_at, mode, rules",
            (run.name, run_id),
        ).fetchone()
    if fila is None:
        raise HTTPException(status_code=404, detail="La partida no existe")
    return fila


@router.delete("/runs/{run_id}", status_code=204)
def eliminar_run(run_id: int):
    with conectar() as conn:
        existe_run(conn, run_id)
        # Todo en una transacción y en este orden: lo que apunta a una captura se borra antes que la captura
        conn.execute(
            "DELETE FROM pokemon_ficha WHERE capture_id IN (SELECT id FROM encounters WHERE run_id = %s)", (run_id,)
        )
        conn.execute("DELETE FROM party WHERE run_id = %s", (run_id,))
        conn.execute("DELETE FROM run_moves WHERE run_id = %s", (run_id,))
        conn.execute("DELETE FROM encounters WHERE run_id = %s", (run_id,))
        conn.execute("DELETE FROM runs WHERE id = %s", (run_id,))
    invalidar_equipo(run_id)


@router.get("/rules")
def catalogo_reglas():
    return reglas.catalogo_publico()


@router.post("/runs", status_code=201)
def crear_run(run: RunNueva):
    reglas_run = reglas.PLANTILLAS[run.mode]  # copia de la plantilla: si cambia, esta partida no
    with conectar() as conn:
        return conn.execute(
            "INSERT INTO runs (name, mode, rules) VALUES (%s, %s, %s) "
            "RETURNING id, name, created_at, mode, rules",
            (run.name, run.mode, Jsonb(reglas_run)),
        ).fetchone()


@router.get("/runs")
def listar_runs():
    # Una sola consulta con todo lo que necesita la portada: contadores y el equipo de cada partida.
    with conectar() as conn:
        return conn.execute(
            "SELECT r.id, r.name, r.created_at, r.mode, r.rules, "
            "(SELECT count(*) FROM jsonb_object_keys(COALESCE(r.map_names, '{}'))) AS maps, "
            "(SELECT count(*) FROM encounters c WHERE c.run_id = r.id "
            "AND c.event_type = 'captura' AND " + VIVO + ") AS alive, "
            "(SELECT count(*) FROM encounters c WHERE c.run_id = r.id AND c.event_type = 'muerte') AS dead, "
            "COALESCE((SELECT json_agg(json_build_object("
            "'species_id', (SELECT s.id FROM species s WHERE lower(s.name) = lower(c.species)), "
            "'species', c.species, 'alive', " + VIVO + ", "
            "'shiny', (c.details->>'shiny') IS NOT NULL) ORDER BY p.position) "
            "FROM party p JOIN encounters c ON c.id = p.capture_id "
            "WHERE p.run_id = r.id), '[]'::json) AS party "
            "FROM runs r ORDER BY r.id DESC"
        ).fetchall()
