# Start here: guide for Todd and Russell

This page gets you from a fresh clone to writing your part of the pipeline. Read it top to bottom once (about 10 minutes).

## 1. Set up (5 minutes)

```
git clone https://github.com/Kminhas21/ds2002-capstone-project.git
cd ds2002-capstone-project
python -m venv .venv
.venv\Scripts\activate            # Mac: source .venv/bin/activate
pip install -r requirements.txt
python -m ipykernel install --user --name ds2002-capstone
```

Open any notebook and pick the `ds2002-capstone` kernel. To check that everything works, run `notebooks/scratch/03_ratings_load.ipynb` with Restart & Run All. It should end with a small decision table and no errors.

## 2. What already exists

| Thing | Where | What it gives you |
|---|---|---|
| The database | `acc.db` | All six tables created. `ratings` is full: 365 teams x one snapshot per day from Nov 1 |
| The table definitions | `sql/schema.sql` | **The contract.** Your loaders write into these exact columns |
| The decisions behind them | `docs/SPEC.md` | Why each table looks the way it does, date rules, API behavior |
| Torvik snapshots | `data/raw/torvik/` | One zip with every day from Nov 1. To get newer days, set `REFRESH_TORVIK = True` in notebook 01, run it once, set it back, then run notebook 03 |
| Working examples | `notebooks/scratch/01-03` | Save-then-reuse downloads (01), build the db (02), load with a rerun proof (03) |

## 3. Who does what

| Person | Owns | Writes these tables |
|---|---|---|
| Todd | Torvik CSV + name crosswalk | `teams`, `team_crosswalk` |
| Russell | ESPN scoreboard + box scores | `games`, `team_games`, `player_games` |
| Kabir | Schema, SQL questions, API | `ratings`, and everything that reads the tables |

`teams` needs the ESPN team ids, so Todd and Russell should agree early on one shared list of ESPN teams (id + `location`) from Russell's scoreboard pulls.

## 4. How to write rows (copy this pattern)

Notebook 03's `load_ratings` is the pattern. Every loader should:

1. Run `sql/schema.sql` first (safe to rerun, never drops data).
2. Insert with `INSERT OR REPLACE INTO <table> (<explicit columns>) VALUES (?, ?, ...)`, never by building values into the SQL string.
3. Prove the rerun: load twice and `assert` the row count did not change.
4. Print the row count of every table you wrote.

Do not rename columns or add tables without telling Kabir. The SQL questions and the API read these names.

## 5. Facts already checked (so you don't have to)

**Torvik (Todd)**
- **`410 Gone` from Torvik?** They stopped serving one file per day. Pull the latest code: it now uses their season zip, saved in the repo. You don't need any download for the crosswalk: `SELECT DISTINCT torvik_name FROM ratings` on `acc.db` lists every Torvik name.
- The 18 ACC names as Torvik spells them: Boston College, California, Clemson, Duke, Florida St., Georgia Tech, Louisville, Miami FL, N.C. State, North Carolina, Notre Dame, Pittsburgh, SMU, Stanford, Syracuse, Virginia, Virginia Tech, Wake Forest.
- `ratings.torvik_name` uses exactly these spellings. `teams.torvik_name` must match them character for character.
- Non-Division I opponents have no Torvik row. Give them a `teams` row with `torvik_name` = NULL.
- Name pairs already found in a one-week practice run (Nov 22-28, 56 teams). The automatic match (exact name, then "State" -> "St.") missed these, so map them by hand:

  | ESPN `location` | Torvik `team` |
  |---|---|
  | NC State | N.C. State |
  | Miami | Miami FL |
  | Florida State | Florida St. |
  | Ole Miss | Mississippi |
  | UAlbany | Albany |
  | UConn | Connecticut |

  Map these exactly, not with "contains": Torvik also has Mississippi St., Mississippi Valley St., Southern Miss and Central Connecticut. The full season has more opponents, so expect more pairs like these. A missed Division I opponent quietly counts as unrated, and `/matchup` would say "no Torvik rating" for it.
- Crosswalk checks the brief requires: all 18 ACC schools matched, and no two ESPN teams point to the same Torvik name. Print the unmatched names before and after your manual fixes.

**ESPN (Russell)**
- `groups=2&dates=YYYYMMDD&limit=200` returns every ACC game that day. This was checked against the full Division I scoreboard on three dates; Nov 14 really had only 3 ACC games.
- Team id is `competitors[i]['team']['id']`; the short name is `['team']['location']` (e.g. "NC State"). Store ids as integers.
- **Points are not in the box score.** Take them from the scoreboard `score` field.
- Turnovers: use `totalTurnovers` (it includes team turnovers), not `turnovers`.
- Shooting arrives as text: `fieldGoalsMade-fieldGoalsAttempted` = "29-63" means fgm 29, fga 63. Same for threes and free throws.
- Start times are UTC (`2026-11-15T00:00Z`). Convert to `America/New_York` before taking the date, or most evening games land on the wrong day.
- Use `competitions[0]['neutralSite']` for `site`, not the home/away label.
- Keep only games where `status.type.completed` is true.
- Player stats are a list in the same order as `keys`. Skip players with `didNotPlay` true. Save missing minutes as NULL (`None`), not an empty string.
- `possessions` = the average of both teams' `FGA - OREB + TO + 0.475 * FTA`, so both rows of a game get the same value.
- Save every raw response under `data/raw/espn/scoreboard/` and `data/raw/espn/summary/`, and read the saved copy when it exists (see `get_bundle` in notebook 01). **Commit that folder:** the TA said Dec 15 that Restart and Run All must work from the repo alone. Save each file gzipped (`gzip.compress(r.content)`, name ending `.json.gz`); a summary shrinks from about 460 KB to 40 KB, so the season is roughly 10 MB.

## 6. Team conventions

- **Scratch notebooks:** Kabir uses 01-09 and 30+, Todd uses 10-19, Russell uses 20-29. Use the name format `notebooks/scratch/NN_short_name.ipynb`.
- **Finished work** moves into the matching section of `acc_reality_check.ipynb` (the graded notebook) in its own commit.
- **Before committing a notebook,** run Restart & Run All so the saved outputs come from one clean run.
- **`acc.db` shows as changed after every notebook run,** even when the data is identical, because SQLite rewrites the file. Commit it only when your load actually changed the data; otherwise run `git restore acc.db`.
- **Commits:** small and plain, e.g. `Add notebook 20: pull ESPN scoreboard Nov 1 to today`.
- **Decision log:** every choice that changes the data, with the number of rows it affected (see the end of notebooks 01 and 03).
- **Check-ins:** fill your own sections of the Nov 18 / Nov 20 check-in notebooks.

## 7. When your tables are done

Kabir runs these checks before writing the questions on top of your tables:
- every game appears exactly twice in `team_games`, once per team;
- every `team_id`, `opponent_id` and `game_id` points to an existing row (orphan check);
- the ACC teams' game counts match what ESPN shows;
- a second load leaves every row count unchanged.

Questions go in the team chat or the Thursday 7:00pm meeting.
