"""Conexión con PostgreSQL y piezas de SQL que comparten varias rutas."""
import psycopg
from fastapi import HTTPException
from psycopg.rows import DictRow, dict_row

from config import DB_HOST, DB_NAME, DB_PASSWORD, DB_USER


def conectar() -> psycopg.Connection[DictRow]:
    return psycopg.Connection[DictRow].connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        dbname=DB_NAME,
        connect_timeout=2,
        row_factory=dict_row,
    )


def comprobar_db() -> bool:
    try:
        with conectar() as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False


# Columnas de especie para una captura "c": su número de Pokédex (para el dibujo) y sus tipos.
# La especie se escribe como texto en la captura, así que se busca por nombre (sin distinguir mayúsculas);
# si el nombre no está en la lista (forma rara de un randomizer), species_id y types salen null.
COLUMNAS_ESPECIE = (
    "(c.details->>'shiny') IS NOT NULL AS shiny, "
    "(SELECT s.id FROM species s WHERE lower(s.name) = lower(c.species)) AS species_id, "
    "(SELECT json_agg(json_build_object('identifier', t.identifier, 'name', t.name) ORDER BY st.slot) "
    "FROM species s JOIN species_types st ON st.species_id = s.id JOIN types t ON t.id = st.type_id "
    "WHERE lower(s.name) = lower(c.species)) AS types"
)


def escapar_like(texto: str) -> str:
    return texto.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def existe_run(conn, run_id: int) -> None:
    if conn.execute("SELECT 1 FROM runs WHERE id = %s", (run_id,)).fetchone() is None:
        raise HTTPException(status_code=404, detail="La partida no existe")


VIVO = "NOT EXISTS (SELECT 1 FROM encounters m WHERE m.capture_id = c.id)"
