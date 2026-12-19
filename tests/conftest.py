import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
# Tests must never use a configured development or production database.
os.environ["DATABASE_URL"] = "sqlite://"
