"""ACC Reality Check API. Reads only acc.db; never calls Torvik or ESPN."""
import sqlite3
from pathlib import Path

from fastapi import FastAPI

HERE = Path(__file__).resolve().parent
# PythonAnywhere: acc.db uploaded next to main.py. Repo: acc.db at the repo root.
DB_PATH = HERE / "acc.db" if (HERE / "acc.db").exists() else HERE.parent / "acc.db"

app = FastAPI(title="ACC Reality Check")


def query(sql, params=()):
    """Run one read-only query; every value from a request goes in params, never in sql."""
    con = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)  # read-only: a missing db errors instead of being created
    con.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in con.execute(sql, params)]
    finally:
        con.close()


@app.get("/games")
def games(date: str):
    """Every game on one Eastern date (YYYY-MM-DD), with both teams and both scores."""
    rows = query(
        """SELECT g.game_id, g.game_date, h.espn_name AS home_team, g.home_score,
                  a.espn_name AS away_team, g.away_score, g.neutral
           FROM games g
           JOIN teams h ON h.team_id = g.home_id
           JOIN teams a ON a.team_id = g.away_id
           WHERE g.game_date = ?
           ORDER BY g.start_utc""",
        (date,),
    )
    return [{**r, "neutral": bool(r["neutral"])} for r in rows]
