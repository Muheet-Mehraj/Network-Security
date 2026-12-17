"""Repository resources and runtime configuration."""

import os
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DATA = PROJECT / "data"
DEMO = PROJECT / "demo"
ROOT = Path(os.getenv("STATE", "state")).resolve()
WINDOW = int(os.getenv("WINDOW", "200"))
THRESHOLD = float(os.getenv("DRIFT", "0.4"))
