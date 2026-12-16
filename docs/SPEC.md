# Spec: database, ratings, API and SQL (Kabir's slice)

Owner: Kabir Minhas. Teammates: Todd Balwinski (Torvik CSV + crosswalk), Russell Fullerton (ESPN pulls + box scores). Meeting: Thursdays 7:00pm.

## Problem Statement

The team has to answer six questions with SQL against `acc.db` and publish the results as a live API. Todd and Russell's pipeline code and Kabir's SQL/API code only fit together if everyone agrees on the tables first. Q6 also needs ratings snapshots from every day since early November, which the team did not save as the brief expected.

## Solution

1. One shared schema file defines all six tables. Teammates load into it and Kabir queries it.
2. The `ratings` table is backfilled with one snapshot per day from Torvik's time-machine archive, starting Nov 1.
3. A FastAPI app with five routes reads only `acc.db` and replaces the demo app at https://kminhas21.pythonanywhere.com.
4. Q1-Q6 are answered with SQL in the final notebook once the game tables are loaded.

## User Stories

1. As a teammate, I want one schema file with exact column names, so that my loader writes the tables Kabir's queries expect.
2. As a teammate, I want the schema to state the primary key of every table, so that `INSERT OR REPLACE` can never create duplicates.
3. As Kabir, I want daily Torvik snapshots from Nov 1 onward, so that Q6 can use the rating from before each game.
4. As Kabir, I want every downloaded snapshot saved to disk and reused on later runs, so that reruns don't call Torvik again.
5. As Kabir, I want a download that comes back as an error page to fail before it replaces the saved file, so that a bad response can't corrupt the table.
6. As a grader, I want the live Torvik CSV pulled and compared with the matching time-machine file, so that I can see the backfill matches the official source.
7. As a grader, I want to see that loading twice leaves every row count unchanged, so that I know the load is safe to rerun.
8. As a grader, I want a check that finds rows pointing at teams or games that don't exist, so that I know the joins are complete.
9. As an API user, I want `/teams` to list all 18 ACC teams with record, efficiency margin, average opponent Barthag and a label, so that I can compare them at a glance.
10. As an API user, I want `/teams/{team}` to accept a name in any capitalization or an ESPN id, so that I don't need the exact spelling.
11. As an API user, I want an unknown team to return 404, so that I know the name is wrong rather than that the team has no games.
12. As an API user, I want `/games?date=YYYY-MM-DD` to list that Eastern date's games, so that dates match what fans saw.
13. As an API user, I want a malformed date to return 400 and an empty day to return an empty list, so that a mistake looks different from a day off.
14. As an API user, I want `/matchup?a=&b=` to show both teams' current ratings, the favorite and the margin gap, so that I can preview a game.
15. As an API user, I want `/leaders?stat=` to rank ACC players per game for points, rebounds, assists, steals or blocks, and return 400 for anything else, so that bad input is rejected clearly.
16. As a grader, I want every API query to use `?` placeholders, so that request input can never become SQL.
17. As a grader, I want `/docs` to list all five routes and work in a browser.
18. As a teammate making chart 4, I want stable JSON shapes, so that my `requests` code doesn't break when the API is redeployed.
19. As a grader, I want each question answered by SQL with the numbers and game counts in full sentences.
20. As a grader, I want Q3 to use a window function and at least one question to join the ESPN and Torvik data.
21. As a grader, I want Q6 never to use a snapshot dated after the game.
22. As Kabir, I want each piece built in its own scratch notebook and committed in small steps, so that the history shows steady progress.

## Implementation Decisions

**Identity.** Teams are keyed by ESPN team id everywhere except `ratings`, which is keyed by Torvik name. `teams.torvik_name` links the two. Non-Division I opponents have a `teams` row with `torvik_name` NULL.

**Schema contract** (shared file, read by the notebooks, the API tests and the practice database):

```sql
CREATE TABLE IF NOT EXISTS teams (
  team_id INTEGER PRIMARY KEY,          -- ESPN id
  espn_name TEXT NOT NULL,              -- ESPN 'location', e.g. 'NC State'
  torvik_name TEXT,                     -- NULL when unrated (non-D1)
  is_acc INTEGER NOT NULL               -- 0/1
);
CREATE TABLE IF NOT EXISTS team_crosswalk (
  source TEXT NOT NULL,                 -- 'espn' | 'torvik'
  source_name TEXT NOT NULL,
  team_id INTEGER NOT NULL REFERENCES teams(team_id),
  PRIMARY KEY (source, source_name)
);
CREATE TABLE IF NOT EXISTS ratings (
  torvik_name TEXT NOT NULL,
  snapshot_date TEXT NOT NULL,          -- YYYY-MM-DD; ratings before that day's games
  conf TEXT, record TEXT,
  adjoe REAL, adjde REAL, barthag REAL,
  barthag_rank INTEGER,                 -- CSV column rank.1
  adjt REAL, sos REAL, wab REAL,
  PRIMARY KEY (torvik_name, snapshot_date)
);
CREATE TABLE IF NOT EXISTS games (
  game_id INTEGER PRIMARY KEY,          -- ESPN event id; finished games only
  game_date TEXT NOT NULL,              -- Eastern date YYYY-MM-DD
  start_utc TEXT NOT NULL,              -- raw ESPN string
  home_id INTEGER NOT NULL REFERENCES teams(team_id),
  away_id INTEGER NOT NULL REFERENCES teams(team_id),
  home_score INTEGER NOT NULL, away_score INTEGER NOT NULL,
  neutral INTEGER NOT NULL,             -- 0/1
  conference_game INTEGER NOT NULL      -- 0/1
);
CREATE TABLE IF NOT EXISTS team_games (
  game_id INTEGER NOT NULL REFERENCES games(game_id),
  team_id INTEGER NOT NULL REFERENCES teams(team_id),
  opponent_id INTEGER NOT NULL REFERENCES teams(team_id),
  site TEXT NOT NULL,                   -- 'home' | 'away' | 'neutral' (from neutral flag)
  pts_for INTEGER, pts_against INTEGER, margin INTEGER, won INTEGER,
  fgm INTEGER, fga INTEGER, tpm INTEGER, tpa INTEGER, ftm INTEGER, fta INTEGER,
  oreb INTEGER, dreb INTEGER, reb INTEGER, ast INTEGER, stl INTEGER, blk INTEGER,
  tov INTEGER,                          -- ESPN totalTurnovers
  possessions REAL,                     -- avg of both teams' FGA-OREB+TO+0.475*FTA
  PRIMARY KEY (game_id, team_id)
);
CREATE TABLE IF NOT EXISTS player_games (
  game_id INTEGER NOT NULL REFERENCES games(game_id),
  player_id INTEGER NOT NULL,
  team_id INTEGER NOT NULL REFERENCES teams(team_id),
  player_name TEXT NOT NULL,
  starter INTEGER, minutes INTEGER,
  pts INTEGER, reb INTEGER, ast INTEGER, stl INTEGER, blk INTEGER, tov INTEGER,
  PRIMARY KEY (game_id, player_id)      -- DNP players not stored
);
```

**Loading.** Tables are created with `CREATE TABLE IF NOT EXISTS` and filled with `INSERT OR REPLACE` using explicit column lists, never `DROP`. Foreign keys are declared but not enforced; an orphan-check query replaces enforcement. Points come from the ESPN scoreboard score, because the team box score has no points field.

**Ratings backfill.**
- One time-machine file per date from Nov 1 to the latest file available. The JSON has no header, so columns are named from the live CSV header (they were checked to line up).
- Each raw file is saved per date and reused when it exists. The code decompresses only when the first bytes are the gzip signature, and skips any body that isn't JSON (an unpublished day returns HTML with status 200).
- Only time-machine data goes into `ratings`. The live CSV is saved raw and used as a cross-check only.
- The backfill goes in the decision log.

**Date rule.** A snapshot dated D holds the ratings before D's games. "Rating before a game" means the latest snapshot dated on or before the game's Eastern date. "Current rating" means the newest snapshot.

**Unrated opponents.** These games stay in `games` and `team_games`. Q2 leaves them out of the average and reports the count. Q6 skips any game with an unrated team.

**API** (reads only `acc.db`, which sits next to the app on PythonAnywhere and at the repo root locally; Python 3.10 compatible):

- `/teams`: the 18 ACC teams, each with record, win %, `adjoe - adjde` from the newest snapshot, average opponent Barthag, and a label. Labels use win % and the team's rank among the 18 on average opponent Barthag:
  - "unbeaten, soft schedule": no losses and bottom 6
  - "proven": win % ≥ .700 and top 6
  - "record flatters": win % ≥ .700 and bottom 6
  - "battle-tested": everything else
- `/teams/{team}`: matches the ESPN name ignoring case, or the ESPN id. Returns a summary plus the last 5 games with opponent and margin. Unknown teams return 404.
- `/games?date=`: Eastern date. A malformed or impossible date returns 400. A valid date with no games returns 200 and `[]`.
- `/matchup?a=&b=`: both teams' newest ratings, the favorite (higher Barthag) and the `adjoe - adjde` gap. Unknown teams return 404.
- `/leaders?stat=`: `stat` must be one of points, rebounds, assists, steals or blocks, otherwise 400. Per-game averages for ACC players with at least 3 games, top 10.
- Every request value goes through `?` placeholders. The stat name maps to a fixed column through a whitelist, never through string formatting.
- Errors use FastAPI's default `{"detail": ...}` body.
- Deployment replaces the demo app in the existing PythonAnywhere venv and folder.

**Questions** (SQL in the final notebook):
- **Q1:** win % rank vs `adjoe - adjde` rank (newest snapshot). A gap of 4 or more places counts as "record flatters" or "underrated". Each team's game count is compared with Torvik's `record`, and differences are expected where Torvik leaves out non-Division I games.
- **Q2:** average of opponents' newest Barthag, plus the number of unrated opponents. Rank compared with Torvik `sos`, where a gap of 4 or more counts as disagreement.
- **Q3:** close game = absolute margin of 5 or less. Rolling 5-game margin uses `AVG() OVER (PARTITION BY team ORDER BY game_date ROWS 4 PRECEDING)`. A team is trending up or down when its latest rolling value is above or below its season average margin. Teams with fewer than 5 games are flagged.
- **Q4:** pace = `AVG(possessions)`, compared with `adjt`. Offense and defense per 100 = `100*SUM(pts)/SUM(possessions)`, compared with `adjoe`/`adjde`.
- **Q5:** top scorer by season points and their share of team points. Points only.
- **Q6:** each game with at least one ACC team counted once, both teams rated, dated after Nov 1. Favorite = higher Barthag in the latest snapshot on or before the game date. Ties are skipped and home court is ignored. Report the share of games the favorite won and the number of games tested.

**Workflow.** Numbered scratch notebooks, committed in small steps, then a separate commit moves the polished code into the final notebook. Commits are under Kabir's name only. The check-in sections that belong to teammates are left for them.

## Testing Decisions

- **Test behavior, not internals.** Tests call routes over HTTP and check status codes and JSON. They never call the app's helper functions directly.
- **API test fixture.** One API test module builds a temporary database from the schema file and fills it with a tiny hand-written fixture (about 4 teams, a few games and players). It covers:
  - every route's success case
  - unknown team returns 404
  - bad stat returns 400
  - bad date returns 400
  - empty day returns `[]`
  - a SQL-injection-style team name returns 404 and leaves the data intact
- **Notebook checks** are assert cells:
  - the rerun leaves row counts unchanged
  - no orphan rows
  - every ACC team has ratings in the newest snapshot
  - in Q6, no snapshot is dated after its game
  - the number of saved snapshots matches the number of rows per date
- **Prior art:** the midterm repo used assert cells for its decision-log checks. No pytest existed before.

## Out of Scope

- The ESPN extract, the crosswalk, and the `games`, `team_games` and `player_games` loaders. Todd and Russell own these; this spec only defines the tables they load into.
- Chart 4. A teammate makes it from the live API.
- Optional Q5 extensions (rebounds, steals, blocks), home-court adjustment in Q6, and any automated or scheduled pipeline runs.
- Authentication, caching or pagination in the API.

## Further Notes

- The scoreboard with `groups=2` was checked against the full Division I scoreboard on Nov 10, 14 and 25: it returned every ACC game each day (Nov 14 really had only 3).
- Torvik stopped serving one time-machine file per day (`410 Gone`, found Dec 16). The backfill now reads its season zip, which matches our 29 saved daily files to 4 decimals.
- Course staff (Dec 15): Restart and Run All must work from the repo alone, so raw Torvik and ESPN files are committed and notebooks read the saved copies.
