# ACC Reality Check

DS2002 capstone (Fall 2026). Which ACC men's basketball teams are as good as their records, and which built their records on easy opponents?

### Collaborators: Todd Balwinski, Russell Fullerton, Kabir Minhas

## Where things are

| Path | What it is |
|---|---|
| `acc_reality_check.ipynb` | **The deliverable:** extract, transform, load, Q1-Q6, decision log, API chart, reflection |
| `acc.db` | SQLite database the answers and the API come from (built by the notebook) |
| `sql/schema.sql` | The six table definitions the notebook and the API tests build from |
| `api/` | FastAPI app deployed to PythonAnywhere: `main.py`, `test_main.py` (36 tests), `requirements.txt` |
| `data/espn_teams.csv` | Every ESPN team id and name seen in our games (input to the name crosswalk) |
| `data/raw/torvik/` | Saved Torvik files: the season zip (one snapshot per day from Nov 1), dated copies of the live CSV, and the Nov 1-29 daily files saved before Torvik retired that endpoint |
| `data/raw/espn/` | Saved ESPN JSON, gzipped: one scoreboard per date and one summary (box score) per finished game |
| `requirements.txt` | Packages for running the notebook |
| `DS2002 Capstone — ACC Reality Check.pdf` | Course-supplied project brief |

## Sources

- Torvik ratings: `https://barttorvik.com/2027_team_results.csv` (pulled Nov 29, Nov 30, Dec 16 and Dec 18)
- Torvik daily archive: `https://barttorvik.com/timemachine/bundles/2027_team_results_daily.zip` (pulled Dec 18; one snapshot per day, Nov 1 to Dec 17)
- ESPN scoreboard and summary: `https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/` (pulled through: Dec 17)

## How to run

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m ipykernel install --user --name ds2002-capstone
```

Open `acc_reality_check.ipynb`, pick the `ds2002-capstone` kernel, and run Restart Kernel and Run All. Torvik and ESPN data are read from the files saved in this repo, so the whole notebook runs with no network. To pull newer data, set `REFRESH_TORVIK = True` (setup cell) and `REFRESH_ESPN = True` (ESPN scoreboard cell).

## Database tables

| Table | Only one of each row for | Primary key | # of Rows | What it holds |
|---|---|---|---|---|
| `teams` | team | `team_id` (ESPN id) | 171 | Every team in our games ESPN name, Torvik name, and is_acc flag |
| `team_crosswalk` | source spelling | `(source, source_name)` | 340 | Which ESPN or Torvik spelling belongs to which team_id |
| `ratings` | team per snapshot date | `(torvik_name, snapshot_date)` | 17,155 | Torvik values for every D1 team, one snapshot per day with conf, record, adjoe, adjde, barthag, barthag_rank, adjt, sos, wab |
| `games` | game | `game_id` (ESPN event id) | 215 | Finished games with an ACC team holding Eastern game date, UTC start time, home and away teams and scores, neutral site flag, and a conference game flag |
| `team_games` | team per game | `(game_id, team_id)` | 430 | Each game from both sides with opponent, site, points for and against, margin, win flag, box score totals (FGM/FGA, 3PM/3PA, FTM/FTA, rebounds, assists, steals, blocks, turnovers) and estimated possessions |
| `player_games` | player per game | `(game_id, player_id)` | 4,665 | Player box scores with name, team, starter flag, minutes, points, rebounds, assists, steals, blocks, turnovers |

Row counts as of the Dec 18 build: ratings for 47 days (Nov 1 to Dec 17), games through Dec 17. `team_games` has exactly two rows per game. Possessions use FGA − OREB + TO + 0.475 × FTA, averaged over both teams.

## API

Live at **https://kminhas21.pythonanywhere.com** (interactive docs at [/docs](https://kminhas21.pythonanywhere.com/docs)).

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

Also at the end of the notebook.

### Question 1
The crosswalk. Which names failed to match, how did you fix them, and what would have happened to your answers if one ACC school had gone unmatched?

The names that failed to match were Miami -> Miami FL, Ole Miss -> Mississippi, UConn -> Connecticut, American University -> American, Long Island University -> LIU, Loyola Maryland -> Loyola MD, SE Louisiana -> Southeastern Louisiana, Texas A&M-Corpus Christi -> Texas A&M Corpus Chris, and UAlbany -> Albany.
We made a manual list of these matches in order to apply it to our database. Since we match schools to the ACC from the match, an unmatched Miami would have been dropped from the ACC entirely making all of our later data invalid and our question answers wrong. They also would have been treated as the worst team in the country and all their wins would have been counted as upsets for question 6.
    
### Question 2
A pipeline decision. Choose one decision, such as how you handled unrated opponents, how you estimated possessions, or how you assigned game dates. What else could you have done, and how might your results have changed?
    
We chose to handle unrated opponents by matching them to the worst possible D1 team rating. We did this because typically a lower division team will be worse than D1 teams so making them appear as the worst made sense. There are outliers to this of course and a particuarly bad D1 team may be worse than some really good lower division teams. Some other ways we could have handled this was looking into the specific unrated teams and assigning them subjective rankings based on our analysis, making them rated 0, or dropping the game entirely. We didint do this because we wanted a simple solution that showed that the game in question was against a bad team. If we had dropped the game entirely it could have raised strenght of opponents for the affected teams, but it also would have taken away a win. The other solutions simply move the rating of the game around based and would have affected the strength of win and record either going higher or lower.
    
### Question 3
Trust. If your pipeline ran automatically every morning for the rest of the season, what would break first, and how would you find out?

The first thing to break would be the Torvik pull, and we know this because it already happened to us. Partway through the project Torvik stopped serving the daily time machine files we were using, and every request started coming back as 410 Gone. We only found out because the notebook crashed on the download, so if this were running automatically every morning it would have just failed with nobody noticing until the answers stopped updating. We fixed it by switching to Torvik's season zip file, which has every day in one file, and we checked it against the daily files we had already saved to make sure the numbers matched. To catch this earlier next time we would check the status of every download and make sure the newest snapshot date is yesterday, and if either check fails the run would stop and send us an alert instead of loading old or missing data.

### Question 4
Your numbers and Torvik's. Describe a place where your own calculation and Torvik's rating told different stories. Which did you believe, and why?

Syracuse and Louisville were where our numbers and Torvik's told the most different stories. Using our own box score numbers, Syracuse looks like one of the best teams in the ACC with an average margin of +18.8 points a game, scoring 120.7 and allowing 93.2 per 100 possessions. Louisville looks average with a +8.3 margin and an 8-4 record. Torvik flips them, with Louisville 4th in the ACC in adjusted efficiency (25th nationally) and Syracuse only 60th nationally. The difference is the schedule. Syracuse's opponents had the lowest average Barthag in the ACC (0.396) and 7 of their 11 opponents rank outside the top 200, while Louisville played the toughest schedule (0.688) with 7 games against top 50 teams, and all 4 of their losses came against Memphis, Texas, Michigan, and Kentucky. We believe Torvik here because it adjusts for opponent strength and home court and our numbers are raw, so a team that beats up on weak teams will always look better in our numbers than it really is.

### Question 5
Teamwork. How did your team divide the work, and what would you change with another week?

Kabir set up the project repo, torvik extraction, and API. Todd ran the ESPN extractions, transformed the data, and answered the first two questions. Russell answered questions 3 through 6 and did our final checks and run throughs. With another week we think it could have been very helpful to read everyone in more about what they are doing and how they are doing it just to minimize the time we took trying to understand things that other people had done to do our parts. We also would have liked to made more tests throughout the notebook to ensure everything is running smoothly and to help with debugging, as our Torvik site stopped supporitng the endpoint we used partway through the project and we had to find that error, so planning ahead and making those tests for the future would be very nice.

## Presentation

[Presentation Video](https://drive.google.com/file/d/1oHExZVVIEHsdTRRcOThN0Orn6vwJ545_/view?usp=sharing)
