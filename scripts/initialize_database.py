from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Shared_Core.database.initialize_database import initialize
if __name__ == "__main__":
    print(f"Initialized database at: {initialize()}")
