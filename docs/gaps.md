# Open gaps

Observed shortfalls of this project. What other sites lack is in [existing-sites.md](existing-sites.md); what comes next is in
[ROADMAP.md](../ROADMAP.md).

**P0** blocks a common workflow. **P1** hurts a common one or blocks a less common one. **P2** hurts a less common one, or is a
risk not seen yet. **P3** is nice to have. Ids are never reused. A closed gap moves to
[history/gaps-done.md](history/gaps-done.md), with its date and commit.

| Id | What is missing | Priority | Evidence | Next step |
|---|---|---|---|---|
| G1 | Some entries sorted by AI are wrong, and some alternatives have a weak link to the software: a mail server under Yahoo Mail, a local AI chat under Kimi. | P1 | Measured on samples, 2026-12-22 (command not recorded): 2 wrong of 80 (2.5%), plus 3 doubtful; 14 of 70 (20%) before the rework. Random sample of 150 links, 2026-12-23: 3.3% wrong, 10% weak; the wrong links and duplicate pages found were corrected, the weak ones stay. | Have `famous` ask whether a project is a fork of the original's code, the main cause |
| G2 | Not tested: Safari, screen reader, real phone; Firefox only on the pages with a feature table. | P2 | Firefox without a window, 2026-12-23: no script error, no sideways overflow, text contrast at least 4.6 | Test them |
| G3 | On a `github.io/<repo>` address, `llms.txt` and `robots.txt` are not at the domain root. | P2 | The site's address; `build.py` writes no `robots.txt` there | A custom domain would fix it |
| G4 | Downloads can be inflated by bots. | P2 | Risk, no case recorded | Not planned |
| G5 | A day missed by the daily workflow means no 7-day figures a week later, for one day. | P2 | `trends` in `build.py` needs the exact day | Not planned |
| G7 | A `target:<slug>` issue label is created by hand when a first request for that software is accepted. | P3 | How `refresh.py` reads accepted requests | Not planned |
| G8 | The scan misses a project under 300 stars that names no software. | P2 | The corrected full run of 2026-12-23 added 2,159 projects; `guess` starts at 300 stars (`FAMOUS_STARS`). | Not planned |
| G9 | The daily run reads 1,284 projects one by one, over GitHub's 1,000 an hour, so it waits for the next hour. That wait never ran on GitHub. | P2 | `refresh.py`, 2026-12-23 | Check the first nightly run |
