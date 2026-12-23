# Open gaps

Observed shortfalls of this project. What other sites lack is in [existing-sites.md](existing-sites.md); what comes next is in
[ROADMAP.md](../ROADMAP.md).

**P0** blocks a common workflow. **P1** hurts a common one or blocks a less common one. **P2** hurts a less common one, or is a
risk not seen yet. **P3** is nice to have. Ids are never reused. A closed gap moves to
[history/gaps-done.md](history/gaps-done.md), with its date and commit.

| Id | What is missing | Priority | Evidence | Next step |
|---|---|---|---|---|
| G1 | Some entries sorted by AI are wrong, and some alternatives have a weak link to the software: a mail server under Yahoo Mail, a local AI chat under Kimi. | P1 | Measured on samples, 2026-12-22 (command not recorded): 2 wrong of 80 (2.5%), plus 3 doubtful; 14 of 70 (20%) before the rework. | Not planned |
| G2 | Not tested: Safari, Firefox, screen reader, real phone. | P2 | No test recorded, 2026-12-22 | Test them |
| G3 | On a `github.io/<repo>` address, `llms.txt` and `robots.txt` are not at the domain root. | P2 | The site's address; `build.py` writes no `robots.txt` there | A custom domain would fix it |
| G4 | Downloads can be inflated by bots. | P2 | Risk, no case recorded | Not planned |
| G5 | A day missed by the daily workflow means no 7-day figures a week later, for one day. | P2 | `trends` in `build.py` needs the exact day | Not planned |
| G7 | A `target:<slug>` issue label is created by hand when a first request for that software is accepted. | P3 | How `refresh.py` reads accepted requests | Not planned |
| G8 | The scan misses known projects that do not say what they replace, are too new for the model used by `famous`, or belong to a page never searched by name. | P1 | 2026-12-23: 5 found by hand. 1,072 of 1,711 pages were never searched by `compete`, as `famous` and `also` made them later. 1,462 projects with 1,000 stars or more were refused on their description alone; how many wrongly is not measured. | Search the pages left; read large refused projects; ask the model which software an unnamed application replaces |
