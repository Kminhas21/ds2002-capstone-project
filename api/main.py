"""ACC Reality Check API. Reads only acc.db; never calls Torvik or ESPN."""
from pathlib import Path

from fastapi import FastAPI

HERE = Path(__file__).resolve().parent
# PythonAnywhere: acc.db uploaded next to main.py. Repo: acc.db at the repo root.
DB_PATH = HERE / "acc.db" if (HERE / "acc.db").exists() else HERE.parent / "acc.db"

app = FastAPI(title="ACC Reality Check")
