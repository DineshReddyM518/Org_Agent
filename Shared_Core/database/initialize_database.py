from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
DB_DIR = ROOT / "Shared_Core" / "data"
DB_PATH = DB_DIR / "org_agent.db"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from Shared_Core.database.repository import Repository  # noqa: E402


def initialize() -> Path:
    DB_DIR.mkdir(parents=True, exist_ok=True)
    with Repository(DB_PATH) as repository:
        repository.seed_role_registry()
    return DB_PATH


if __name__ == "__main__":
    path = initialize()
    print(f"Database initialized and role registry seeded: {path}")
