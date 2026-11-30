# 01: Torvik ratings backfill

**What to build:** One saved Torvik time-machine snapshot per day from Nov 1 to the latest published day, read from disk on reruns, plus the live CSV saved and cross-checked against the matching snapshot.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Each published date is saved raw once; a rerun makes no network calls for saved dates
- [ ] Unpublished dates (HTML body) are skipped, logged, and nothing is saved
- [ ] Gzipped and plain bodies both decode; columns are named from the live CSV header
- [ ] Live CSV saved with its download date and compared with the same-day snapshot
