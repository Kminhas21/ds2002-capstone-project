"""ACC Reality Check API. Reads only acc.db; never calls Torvik or ESPN."""
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException

HERE = Path(__file__).resolve().parent
# PythonAnywhere: acc.db uploaded next to main.py. Repo: acc.db at the repo root.
DB_PATH = HERE / "acc.db" if (HERE / "acc.db").exists() else HERE.parent / "acc.db"

app = FastAPI(title="ACC Reality Check")


def query(sql, params=()):
    """Run one read-only query; every value from a request goes in params, never in sql."""
    try:
        con = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)  # read-only: a missing db errors instead of being created
    except sqlite3.OperationalError:  # acc.db not uploaded next to main.py
        raise HTTPException(status_code=503, detail="database unavailable")
    con.row_factory = sqlite3.Row
    try:
        return [dict(row) for row in con.execute(sql, params)]
    finally:
        con.close()


@app.get("/games")
def games(date: str):
    """Every game on one Eastern date (YYYY-MM-DD), with both teams and both scores."""
    # exact pattern first (strptime alone accepts 2026-1-5), then a real calendar date (rejects 2026-02-30)
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            raise ValueError
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail="date must be a real date written YYYY-MM-DD")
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


NEWEST = "(SELECT MAX(snapshot_date) FROM ratings)"  # "current rating" = newest snapshot (docs/SPEC.md)


def find_team(team):
    """A team row by ESPN name (any case) or ESPN id, or 404."""
    rows = query(
        "SELECT team_id, espn_name, torvik_name, is_acc FROM teams "
        "WHERE lower(espn_name) = lower(?) OR CAST(team_id AS TEXT) = ? "
        "ORDER BY is_acc DESC, team_id",  # a shared name resolves the same way every time
        (team, team),
    )
    if not rows:
        raise HTTPException(status_code=404, detail=f"unknown team: {team}")
    return rows[0]


@app.get("/teams/{team}")
def team_summary(team: str):
    """One team's record, current rating and last five games."""
    t = find_team(team)
    summary = query(
        f"""SELECT COALESCE(SUM(tg.won), 0) AS wins, COUNT(tg.game_id) - COALESCE(SUM(tg.won), 0) AS losses,
                   r.snapshot_date, ROUND(r.adjoe - r.adjde, 2) AS adj_em, ROUND(r.barthag, 3) AS barthag
            FROM teams t
            LEFT JOIN team_games tg ON tg.team_id = t.team_id
            LEFT JOIN ratings r ON r.torvik_name = t.torvik_name AND r.snapshot_date = {NEWEST}
            WHERE t.team_id = ?""",
        (t["team_id"],),
    )[0]
    last_five = query(
        """SELECT g.game_date, o.espn_name AS opponent, tg.site, tg.pts_for, tg.pts_against, tg.margin
           FROM team_games tg
           JOIN games g ON g.game_id = tg.game_id
           JOIN teams o ON o.team_id = tg.opponent_id
           WHERE tg.team_id = ?
           ORDER BY g.game_date DESC, g.start_utc DESC
           LIMIT 5""",
        (t["team_id"],),
    )
    return {"team": t["espn_name"], "team_id": t["team_id"], "is_acc": bool(t["is_acc"]), **summary,
            "last_five": last_five}


def current_rating(team):
    """A team's newest Torvik ratings, or 404 if the team is unknown or unrated."""
    t = find_team(team)
    rows = query(
        f"SELECT snapshot_date, ROUND(adjoe, 2) AS adjoe, ROUND(adjde, 2) AS adjde, ROUND(adjoe - adjde, 2) AS adj_em, "
        f"ROUND(barthag, 3) AS barthag, barthag AS raw_barthag "
        f"FROM ratings WHERE torvik_name = ? AND snapshot_date = {NEWEST}",
        (t["torvik_name"],),
    )
    if not rows:
        raise HTTPException(status_code=404, detail=f"no Torvik rating for {t['espn_name']}")
    return {"team": t["espn_name"], **rows[0]}


@app.get("/matchup")
def matchup(a: str, b: str):
    """Both teams' current ratings, the favorite (higher Barthag) and the efficiency-margin gap."""
    ra, rb = current_rating(a), current_rating(b)
    snapshot_date = ra.pop("snapshot_date")
    rb.pop("snapshot_date")
    ba, bb = ra.pop("raw_barthag"), rb.pop("raw_barthag")  # pick the favorite on unrounded values
    favorite = ra["team"] if ba > bb else rb["team"] if bb > ba else None
    return {"snapshot_date": snapshot_date, "a": ra, "b": rb, "favorite": favorite,
            "adj_em_gap": round(abs(ra["adj_em"] - rb["adj_em"]), 2)}


@app.get("/teams")
def teams():
    """All ACC teams: record, current efficiency margin, average opponent Barthag and a label."""
    rows = query(
        f"""SELECT t.espn_name AS team, t.team_id,
                   COALESCE(SUM(tg.won), 0) AS wins, COUNT(tg.game_id) - COALESCE(SUM(tg.won), 0) AS losses,
                   ROUND(r.adjoe - r.adjde, 2) AS adj_em,
                   ROUND(AVG(opp.barthag), 3) AS avg_opp_barthag,  -- AVG skips unrated opponents
                   AVG(opp.barthag) AS schedule  -- unrounded, so ranking ties only on truly equal schedules
            FROM teams t
            LEFT JOIN ratings r ON r.torvik_name = t.torvik_name AND r.snapshot_date = {NEWEST}
            LEFT JOIN team_games tg ON tg.team_id = t.team_id
            LEFT JOIN teams o ON o.team_id = tg.opponent_id
            LEFT JOIN ratings opp ON opp.torvik_name = o.torvik_name AND opp.snapshot_date = {NEWEST}
            WHERE t.is_acc = 1
            GROUP BY t.team_id
            ORDER BY t.espn_name"""
    )
    # schedule rank among the ACC teams, hardest first; a team with no rated opponents ranks last
    by_schedule = sorted(rows, key=lambda r: (r["schedule"] is None, -(r["schedule"] or 0)))
    n = len(rows)
    for rank, r in enumerate(by_schedule, start=1):
        games = r["wins"] + r["losses"]
        r["win_pct"] = round(r["wins"] / games, 3) if games else None
        top, bottom = rank <= n / 3, rank > 2 * n / 3  # thirds: top 6 and bottom 6 of 18
        winning = r["win_pct"] is not None and r["win_pct"] >= 0.7
        if games and r["losses"] == 0 and bottom:
            r["label"] = "unbeaten, soft schedule"
        elif winning and top:
            r["label"] = "proven"
        elif winning and bottom:
            r["label"] = "record flatters"
        else:
            r["label"] = "battle-tested"
        del r["schedule"]
    return rows


STATS = {"points": "pts", "rebounds": "reb", "assists": "ast", "steals": "stl", "blocks": "blk"}


@app.get("/leaders")
def leaders(stat: str):
    """Top 10 ACC players per game in one stat, among players with at least 3 games."""
    if stat not in STATS:
        raise HTTPException(status_code=400, detail=f"stat must be one of: {', '.join(STATS)}")
    column = STATS[stat]  # from the fixed dict above, never from the request
    return query(
        f"""SELECT pg.player_name AS player, t.espn_name AS team, COUNT(pg.{column}) AS games,  -- games with the stat recorded
                   ROUND(AVG(pg.{column}), 2) AS per_game
            FROM player_games pg
            JOIN teams t ON t.team_id = pg.team_id
            WHERE t.is_acc = 1
            GROUP BY pg.player_id, pg.team_id
            HAVING COUNT(pg.{column}) >= 3
            ORDER BY AVG(pg.{column}) DESC, player, pg.player_id
            LIMIT 10"""
    )
