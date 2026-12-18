# ACC Reality Check

DS2002 capstone (Fall 2026). Which ACC men's basketball teams are as good as their records, and which built their records on easy opponents?

### Collaborators: Todd Balwinski, Russell Fullerton, Kabir Minhas

## Where things are

| Path | What it is |
|---|---|
| `acc_reality_check.ipynb` | **The deliverable:** extract, transform, load, Q1-Q6, decision log, API chart, reflection |
| `acc.db` | SQLite database the answers and the API come from |
| `sql/schema.sql` | The six table definitions every notebook and the API build from |
| `docs/TEAMMATES.md` | **Start here if you are new to the repo:** setup, who owns what, how to load your tables |
| `docs/SPEC.md` | Team contract: table columns, keys, date rules, API behavior |
| `api/` | FastAPI app (`main.py`, `requirements.txt`) deployed to PythonAnywhere |
| `notebooks/scratch/` | Working notebooks, in the order the work was done |
| `data/raw/torvik/` | Saved Torvik files: the season zip (one snapshot per day from Nov 1) and dated copies of the live CSV |
| `data/raw/espn/` | Saved ESPN scoreboard and summary JSON, gzipped |
| `2026-11-*.ipynb`, `DESCRIPTION.md`, PDF | Course-supplied brief and check-in notebooks |

## Sources

- Torvik ratings: `https://barttorvik.com/2027_team_results.csv` (pulled Nov 29, Nov 30 and Dec 16)
- Torvik daily archive: `https://barttorvik.com/timemachine/bundles/2027_team_results_daily.zip` (pulled Dec 16; one snapshot per day, Nov 1 to Dec 15)
- ESPN scoreboard and summary: `https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/` (pulled through: TODO)

## How to run

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m ipykernel install --user --name ds2002-capstone
```

Open `acc_reality_check.ipynb`, pick the `ds2002-capstone` kernel, and run Restart Kernel and Run All. Torvik data is read from the files saved in this repo, so it needs no download; set `REFRESH_TORVIK = True` in the setup cell to pull newer ratings.

## Database tables

## Database tables

| Table | Only one of each row for | Primary key | # of Rows | What it holds |
|---|---|---|---|---|
| `teams` | team | `team_id` (ESPN id) | 170 | Every team in our games ESPN name, Torvik name, and is_acc flag |
| `team_crosswalk` | source spelling | `(source, source_name)` | 339 | Which ESPN or Torvik spelling belongs to which team_id |
| `ratings` | team per snapshot date | `(torvik_name, snapshot_date)` | 16,425 | Torvik values for every D1 team, one snapshot per day with conf, record, adjoe, adjde, barthag, barthag_rank, adjt, sos, wab |
| `games` | game | `game_id` (ESPN event id) | 214 | Finished games with an ACC team holding Eastern game date, UTC start time, home and away teams and scores, neutral site flag, and a conference game flag |
| `team_games` | team per game | `(game_id, team_id)` | 428 | Each game from both sides with opponent, site, points for and against, margin, win flag, box score totals (FGM/FGA, 3PM/3PA, FTM/FTA, rebounds, assists, steals, blocks, turnovers) and estimated possessions |
| `player_games` | player per game | `(game_id, player_id)` | 4,644 | Player box scores with name, team, starter flag, minutes, points, rebounds, assists, steals, blocks, turnovers |

`team_games` has exactly two rows per game. Possessions use FGA − OREB + TO + 0.475 × FTA, averaged over both teams.

## API

Live at **https://kminhas21.pythonanywhere.com** (interactive docs at [/docs](https://kminhas21.pythonanywhere.com/docs)). It reads only `acc.db` and never calls Torvik or ESPN. **Status:** until the ESPN games and the name crosswalk are loaded, `acc.db` holds ratings only, so `/teams`, `/games` and `/leaders` return empty lists and team lookups return 404.

| Route | Returns |
|---|---|
| `/teams` | All 18 ACC teams: record, win %, efficiency margin (newest snapshot), average opponent Barthag, and a label: *proven*, *battle-tested*, *record flatters* or *unbeaten, soft schedule* |
| `/teams/{team}` | One team (ESPN name in any case, or ESPN id): record, current rating, last five games. Unknown team: 404 |
| `/games?date=YYYY-MM-DD` | Every game on that Eastern date with both teams and scores. Bad date: 400 |
| `/matchup?a=...&b=...` | Both teams' current ratings, the favorite (higher Barthag) and the efficiency-margin gap. Unknown or unrated team: 404 |
| `/leaders?stat=...` | Top 10 ACC players per game (3+ games) in points, rebounds, assists, steals or blocks. Any other stat: 400 |

Every query uses `?` placeholders. Tests: `.venv\Scripts\python -m pytest api` (fixture database built from `sql/schema.sql`).

To redeploy after `acc.db` changes: upload it to `~/my_fastapi/` and run `pa website reload --domain kminhas21.pythonanywhere.com`.

## Reflection

At the end of the notebook

## Presentation

TODO video link
