"""Configuración de la web: variables de entorno y rutas de los ficheros de datos."""
import os
import socket
from pathlib import Path

DB_HOST = os.environ["DB_HOST"]
DB_USER = os.environ["POSTGRES_USER"]
DB_PASSWORD = os.environ["POSTGRES_PASSWORD"]
DB_NAME = os.environ["POSTGRES_DB"]
CACHE_ENABLED = os.environ.get("CACHE_ENABLED", "false").lower() == "true"
CACHE_HOST = os.environ.get("CACHE_HOST", "cache")
CACHE_PASSWORD = os.environ.get("REDIS_PASSWORD")
ENABLE_DOCS = os.environ.get("ENABLE_DOCS", "false").lower() == "true"
INICIALIZAR_DB = os.environ.get("INICIALIZAR_DB", "true").lower() == "true"
INSTANCIA = os.environ.get("INSTANCIA", socket.gethostname())

DATOS = Path(__file__).parent / "datos"
SCHEMA = Path(__file__).parent / "db" / "schema.sql"
SPECIES = DATOS / "species.csv"
TYPES = DATOS / "types.csv"
SPECIES_TYPES = DATOS / "species_types.csv"
SPECIES_STATS = DATOS / "species_stats.csv"
GAME_IDS = DATOS / "game_ids.csv"
TYPE_EFFICACY = DATOS / "type_efficacy.csv"
NATURES = DATOS / "natures.csv"
MOVES = DATOS / "moves.csv"
SPECIES_MOVES = DATOS / "species_moves.csv"
ABILITIES = DATOS / "abilities.csv"
SPECIES_ABILITIES = DATOS / "species_abilities.csv"
