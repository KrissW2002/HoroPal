"""Connection settings. Each value is read from, in order:
  1. an environment variable with the same name
  2. .streamlit/secrets.toml in this folder
  3. the default below

  DUCKDB_PATH        path to the DuckDB file, or "md:<name>" for MotherDuck   (default bazi.duckdb)
  MOTHERDUCK_TOKEN   only needed for an "md:" DUCKDB_PATH
  MONGO_URI          MongoDB Atlas connection string (mongodb+srv://...)
  MONGO_DB           database name in MongoDB                                 (default bazi)
  LINE_CHANNEL_ACCESS_TOKEN   long-lived token of the LINE bot (daily fortune)
  LINE_ADD_FRIEND_URL         link to add the bot as a friend, e.g. https://lin.ee/xxxx
  MAKE_WEBHOOK_URL            Make.com webhook that returns the AI reading
"""
import os
from pathlib import Path

try:
    import tomllib                    # Python 3.11+
except ImportError:                   # Python 3.10: pip install tomli
    try:
        import tomli as tomllib
    except ImportError:
        tomllib = None

HERE = Path(__file__).parent
_SECRETS = HERE / ".streamlit" / "secrets.toml"
_file = tomllib.loads(_SECRETS.read_text(encoding="utf-8")) if (tomllib and _SECRETS.exists()) else {}

DEFAULTS = {
    "DUCKDB_PATH": "bazi.duckdb",
    "MOTHERDUCK_TOKEN": "",
    "MONGO_URI": "mongodb://localhost:27017",
    "MONGO_DB": "bazi",
    "LINE_CHANNEL_ACCESS_TOKEN": "",
    "LINE_ADD_FRIEND_URL": "",
    "MAKE_WEBHOOK_URL": "",
}


def get(key):
    return os.environ.get(key) or str(_file.get(key, "")) or DEFAULTS.get(key, "")


def local_path(value):
    """Relative file paths are taken from this folder, so the app works from any working directory."""
    p = Path(value)
    return p if p.is_absolute() else HERE / p
