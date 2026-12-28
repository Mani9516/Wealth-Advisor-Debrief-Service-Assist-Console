import os, sqlite3
from contextlib import contextmanager
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DB = os.getenv("M2C_DB", str(ROOT / "data" / "m2c.db"))

@contextmanager
def connect():
    con = sqlite3.connect(DB, timeout=10)
    con.row_factory = sqlite3.Row
    try:
        with con:
            yield con
    finally:
        con.close()

def init():
    with connect() as c:
        c.executescript((ROOT / "sql" / "schema.sql").read_text())
