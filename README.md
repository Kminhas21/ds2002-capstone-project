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
| `data/raw/torvik/` | Saved Torvik ratings snapshots, one file per date |
| `data/raw/espn/` | Saved ESPN scoreboard and summary JSON (not committed; rebuilt by the notebook) |
| `2026-11-*.ipynb`, `DESCRIPTION.md`, PDF | Course-supplied brief and check-in notebooks |

## Sources

- Torvik ratings: `https://barttorvik.com/2027_team_results.csv` (dated snapshots: TODO)
- ESPN scoreboard and summary: `https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/` (pulled through: TODO)

## How to run

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m ipykernel install --user --name ds2002-capstone
```

Open `acc_reality_check.ipynb`, pick the `ds2002-capstone` kernel, and run Restart Kernel and Run All.

## Database tables

TODO

## API

Live at https://kminhas21.pythonanywhere.com (routes: TODO)

## Reflection

TODO (at the end of the notebook)

## Presentation

TODO video link
