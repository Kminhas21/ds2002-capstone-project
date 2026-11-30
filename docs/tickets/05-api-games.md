# 05: API test setup and /games

**What to build:** A test setup that builds a tiny fixture database from the schema, and the /games route working end to end against it.

**Blocked by:** 02.

**Status:** ready-for-agent

- [ ] /games?date= returns that Eastern date's games with both teams and scores
- [ ] Malformed or impossible date returns 400; empty day returns 200 and []
