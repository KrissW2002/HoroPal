"""DuckDB connection for the app. The file (or MotherDuck database) is set by DUCKDB_PATH in config.py."""
from pathlib import Path

import duckdb

import config

BACKEND = "duckdb"


def target():
    """Where the data lives: a file path, or an md: name for MotherDuck."""
    path = config.get("DUCKDB_PATH")
    return path if path.startswith("md:") else str(config.local_path(path))


def exists():
    t = target()
    return True if t.startswith("md:") else Path(t).exists()


def connect(write=False):
    t = target()
    if t.startswith("md:"):
        token = config.get("MOTHERDUCK_TOKEN")
        return duckdb.connect(t, config={"motherduck_token": token} if token else {})
    return duckdb.connect(t, read_only=not write)      # the app only reads; read-only avoids file locks


def run_script(con, sql):
    """Run several statements separated by ';'."""
    con.execute(sql)


def hhmm(column):
    """SQL that shows a fraction-of-a-day column (how Excel stores times) as hh:mm."""
    return f"strftime(TIMESTAMP '2000-01-01' + to_seconds(CAST(round({column} * 86400) AS BIGINT)), '%H:%M')"


def describe():
    return f"DuckDB · {target()}"
