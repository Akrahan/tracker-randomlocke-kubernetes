"""Crea las tablas y carga los catálogos (especies, tipos, ataques...) desde los CSV."""
import csv
import time

import psycopg
from psycopg.rows import DictRow

from basedatos import conectar
from config import (
    ABILITIES,
    MOVES,
    NATURES,
    SCHEMA,
    SPECIES,
    SPECIES_ABILITIES,
    SPECIES_MOVES,
    SPECIES_STATS,
    SPECIES_TYPES,
    TYPES,
    TYPE_EFFICACY,
)


def inicializar_db(intentos: int = 10, espera: int = 2) -> None:
    esquema = SCHEMA.read_bytes()
    for intento in range(1, intentos + 1):
        try:
            with conectar() as conn:
                conn.execute(esquema)
                cargar_especies(conn)
                cargar_estadisticas_base(conn)
                cargar_tipos(conn)
                cargar_naturalezas(conn)
                cargar_ataques_y_habilidades(conn)
            return
        except psycopg.Error:
            if intento == intentos:
                raise
            time.sleep(espera)


def cargar_especies(conn: psycopg.Connection[DictRow]) -> None:
    with SPECIES.open(encoding="utf-8", newline="") as fichero:
        filas = [(int(fila["id"]), fila["name"]) for fila in csv.DictReader(fichero)]
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO species (id, name) VALUES (%s, %s) "
            "ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name",
            filas,
        )


def cargar_estadisticas_base(conn: psycopg.Connection[DictRow]) -> None:
    with SPECIES_STATS.open(encoding="utf-8", newline="") as fichero:
        filas = [
            (int(f["species_id"]), int(f["hp"]), int(f["attack"]), int(f["defense"]), int(f["sp_attack"]),
             int(f["sp_defense"]), int(f["speed"]), numero_o_nulo(f["evolves_from"]),
             numero_o_nulo(f["evolution_level"]), f["evolution_auto"] == "true")
            for f in csv.DictReader(fichero)
        ]
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO species_stats (species_id, hp, attack, defense, sp_attack, sp_defense, speed, evolves_from, "
            "evolution_level, evolution_auto) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (species_id) DO UPDATE SET hp = EXCLUDED.hp, "
            "attack = EXCLUDED.attack, defense = EXCLUDED.defense, sp_attack = EXCLUDED.sp_attack, "
            "sp_defense = EXCLUDED.sp_defense, speed = EXCLUDED.speed, evolves_from = EXCLUDED.evolves_from, "
            "evolution_level = EXCLUDED.evolution_level, evolution_auto = EXCLUDED.evolution_auto",
            filas,
        )


def cargar_tipos(conn: psycopg.Connection[DictRow]) -> None:
    with TYPES.open(encoding="utf-8", newline="") as fichero:
        tipos = [(int(f["id"]), f["identifier"], f["name"]) for f in csv.DictReader(fichero)]
    with SPECIES_TYPES.open(encoding="utf-8", newline="") as fichero:
        relaciones = [(int(f["species_id"]), int(f["type_id"]), int(f["slot"])) for f in csv.DictReader(fichero)]
    with TYPE_EFFICACY.open(encoding="utf-8", newline="") as fichero:
        eficacias = [(int(f["attack_type_id"]), int(f["target_type_id"]), int(f["factor"])) for f in csv.DictReader(fichero)]
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO types (id, identifier, name) VALUES (%s, %s, %s) "
            "ON CONFLICT (id) DO UPDATE SET identifier = EXCLUDED.identifier, name = EXCLUDED.name",
            tipos,
        )
        cur.executemany(
            "INSERT INTO species_types (species_id, type_id, slot) VALUES (%s, %s, %s) "
            "ON CONFLICT (species_id, slot) DO UPDATE SET type_id = EXCLUDED.type_id",
            relaciones,
        )
        cur.executemany(
            "INSERT INTO type_efficacy (attack_type_id, target_type_id, factor) VALUES (%s, %s, %s) "
            "ON CONFLICT (attack_type_id, target_type_id) DO UPDATE SET factor = EXCLUDED.factor",
            eficacias,
        )


def cargar_naturalezas(conn: psycopg.Connection[DictRow]) -> None:
    with NATURES.open(encoding="utf-8", newline="") as fichero:
        filas = [
            (int(f["id"]), f["name"], f["increased"] or None, f["decreased"] or None)
            for f in csv.DictReader(fichero)
        ]
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO natures (id, name, increased, decreased) VALUES (%s, %s, %s, %s) "
            "ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, "
            "increased = EXCLUDED.increased, decreased = EXCLUDED.decreased",
            filas,
        )


def numero_o_nulo(texto: str) -> int | None:
    return int(texto) if texto else None


def cargar_ataques_y_habilidades(conn: psycopg.Connection[DictRow]) -> None:
    with MOVES.open(encoding="utf-8", newline="") as fichero:
        ataques = [
            (int(f["id"]), f["name"], numero_o_nulo(f["type_id"]), f["category"] or None, numero_o_nulo(f["power"]),
             numero_o_nulo(f["accuracy"]), numero_o_nulo(f["pp"]), f["description"] or None)
            for f in csv.DictReader(fichero)
        ]
    with ABILITIES.open(encoding="utf-8", newline="") as fichero:
        habilidades = [(int(f["id"]), f["name"], f["description"] or None) for f in csv.DictReader(fichero)]
    with SPECIES_ABILITIES.open(encoding="utf-8", newline="") as fichero:
        relaciones = [
            (int(f["species_id"]), int(f["ability_id"]), int(f["slot"]), f["hidden"] == "true")
            for f in csv.DictReader(fichero)
        ]
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO moves (id, name, type_id, category, power, accuracy, pp, description) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, "
            "type_id = EXCLUDED.type_id, category = EXCLUDED.category, power = EXCLUDED.power, "
            "accuracy = EXCLUDED.accuracy, pp = EXCLUDED.pp, description = EXCLUDED.description",
            ataques,
        )
        cur.executemany(
            "INSERT INTO abilities (id, name, description) VALUES (%s, %s, %s) "
            "ON CONFLICT (id) DO UPDATE SET name = EXCLUDED.name, description = EXCLUDED.description",
            habilidades,
        )
        cur.executemany(
            "INSERT INTO species_abilities (species_id, ability_id, slot, hidden) VALUES (%s, %s, %s, %s) "
            "ON CONFLICT (species_id, slot) DO UPDATE SET ability_id = EXCLUDED.ability_id, hidden = EXCLUDED.hidden",
            relaciones,
        )
        # ~55 000 filas: un upsert fila a fila tardaría segundos en cada arranque. Como nada apunta a
        # esta tabla, se vacía y se vuelve a llenar con COPY (carga masiva) en la misma transacción.
        # TRUNCATE bloquea la tabla hasta el COMMIT: si arrancan dos procesos a la vez, el segundo espera.
        cur.execute("TRUNCATE species_moves")
        with SPECIES_MOVES.open(encoding="utf-8", newline="") as fichero, cur.copy(
            "COPY species_moves (species_id, move_id, method, level) FROM STDIN"
        ) as copia:
            for f in csv.DictReader(fichero):
                copia.write_row((int(f["species_id"]), int(f["move_id"]), f["method"], f["level"] or None))
