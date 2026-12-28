from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parents[2]
DB_DIR = ROOT / "Shared_Core" / "data"
DB_PATH = DB_DIR / "org_agent.db"
SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def initialize() -> Path:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    schema = SCHEMA_PATH.read_text(encoding="utf-8")
    with sqlite3.connect(DB_PATH) as conn:
        conn.executescript(schema)
        conn.commit()
    return DB_PATH


if __name__ == "__main__":
    path = initialize()
    print(f"Database initialized: {path}")
