-- ACC Reality Check: the six tables in acc.db (contract in docs/SPEC.md).
-- Safe to run more than once. Load with INSERT OR REPLACE so reruns replace rows.
-- Dates are TEXT 'YYYY-MM-DD'; flags are INTEGER 0/1.
-- Foreign keys are declared for documentation; an orphan-check query enforces them.

CREATE TABLE IF NOT EXISTS teams (
  team_id     INTEGER PRIMARY KEY,   -- ESPN team id
  espn_name   TEXT NOT NULL,         -- ESPN 'location', e.g. 'NC State'
  torvik_name TEXT,                  -- NULL for unrated (non-D1) teams
  is_acc      INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS team_crosswalk (
  source      TEXT NOT NULL,         -- 'espn' or 'torvik'
  source_name TEXT NOT NULL,
  team_id     INTEGER NOT NULL REFERENCES teams(team_id),
  PRIMARY KEY (source, source_name)
);

CREATE TABLE IF NOT EXISTS ratings (
  torvik_name   TEXT NOT NULL,
  snapshot_date TEXT NOT NULL,       -- ratings before that day's games
  conf TEXT, record TEXT,
  adjoe REAL, adjde REAL, barthag REAL,
  barthag_rank INTEGER,              -- CSV column rank.1
  adjt REAL, sos REAL, wab REAL,
  PRIMARY KEY (torvik_name, snapshot_date)
);

CREATE TABLE IF NOT EXISTS games (
  game_id         INTEGER PRIMARY KEY,   -- ESPN event id; finished games only
  game_date       TEXT NOT NULL,         -- Eastern date
  start_utc       TEXT NOT NULL,         -- raw ESPN string
  home_id         INTEGER NOT NULL REFERENCES teams(team_id),
  away_id         INTEGER NOT NULL REFERENCES teams(team_id),
  home_score      INTEGER NOT NULL,
  away_score      INTEGER NOT NULL,
  neutral         INTEGER NOT NULL,
  conference_game INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS team_games (
  game_id     INTEGER NOT NULL REFERENCES games(game_id),
  team_id     INTEGER NOT NULL REFERENCES teams(team_id),
  opponent_id INTEGER NOT NULL REFERENCES teams(team_id),
  site        TEXT NOT NULL,          -- 'home', 'away' or 'neutral' (from the neutral flag)
  pts_for INTEGER, pts_against INTEGER, margin INTEGER, won INTEGER,
  fgm INTEGER, fga INTEGER, tpm INTEGER, tpa INTEGER, ftm INTEGER, fta INTEGER,
  oreb INTEGER, dreb INTEGER, reb INTEGER, ast INTEGER, stl INTEGER, blk INTEGER,
  tov INTEGER,                        -- ESPN totalTurnovers
  possessions REAL,                   -- average of both teams' FGA - OREB + TO + 0.475*FTA
  PRIMARY KEY (game_id, team_id)
);

CREATE TABLE IF NOT EXISTS player_games (
  game_id     INTEGER NOT NULL REFERENCES games(game_id),
  player_id   INTEGER NOT NULL,
  team_id     INTEGER NOT NULL REFERENCES teams(team_id),
  player_name TEXT NOT NULL,
  starter INTEGER, minutes INTEGER,
  pts INTEGER, reb INTEGER, ast INTEGER, stl INTEGER, blk INTEGER, tov INTEGER,
  PRIMARY KEY (game_id, player_id)    -- players who did not play are not stored
);
