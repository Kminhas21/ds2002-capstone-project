# 03: Load ratings and prove the rerun is safe

**What to build:** Every saved snapshot loaded into the ratings table; a second load leaves the row count unchanged.

**Blocked by:** 01, 02.

**Status:** ready-for-agent

- [ ] Ratings for all ~365 teams per snapshot date
- [ ] Rerun leaves every row count unchanged
- [ ] Every snapshot has exactly 18 ACC rows
- [ ] Decision log entries for the backfill and skipped dates, with row counts
