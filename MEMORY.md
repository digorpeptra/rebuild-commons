# Handoff index

What is left and the next step: [ROADMAP.md](ROADMAP.md). Known limits and what is not tested: [docs/gaps.md](docs/gaps.md).

## Decisions (owner, 2026-12-22)

- Independent site: one page per original software, competing rebuilds side by side. It reuses the
  open data of existing lists and sends additions back. Survey: [docs/existing-sites.md](docs/existing-sites.md).
- Scope: rebuilt software and tools in any language, with a Rust filter later (delivered: the language filter of the home page); games excluded at first.
- Votes go to software to rebuild and missing features, never to the "best" project.
- Voting uses GitHub sign-in: thumbs-up on issues, no server.
- Publishing account: `digorpeptra`. The site discloses that its owner also writes BIcraft.
- The site must be easy for AI agents to read.
- UI work runs at xhigh effort (owner request).
- Name `rebuild-commons`, public repository `digorpeptra/rebuild-commons`, hosted on GitHub Pages at
  https://digorpeptra.github.io/rebuild-commons/. Code under MIT OR Apache-2.0, data under CC BY 4.0
  (owner chose attribution over CC0).
- Links go to each project's GitHub release page; no binary is hosted.
- Commits here use the `digorpeptra` identity with its GitHub noreply address (repository Git config).

## State (2026-12-23)

- 2,515 software, 5,262 projects, 2,821 of them alternatives (419 unofficial clients): 21 curated (Outlook, Power BI), the others sorted by AI (`auto`).
  Error rate on samples: gap G1.
- Daily, `.github/workflows/site.yml`: `refresh.py` (stars, downloads, releases, votes), build, deploy, save the history. No AI.
- Weekly, on the owner's PC: `scan.py`, `refresh.py`, `build.py`. The owner validates before any commit or push.
- `scan.py` is incremental: only new repositories cost model calls, at most 80 a run (`SCAN_CALLS`).
- `.scan/` holds the paid answers and `rejected.json`, and is not in Git. Do not delete it: reading everything
  again costs about $25.
- History of stars and downloads: `history.csv` on the `history` branch, one line per project and day when a number changed,
  written by the daily workflow since 2026-12-22. `data/history.csv` is a git-ignored copy. A missed day: gap G5.
  First 7-day figures: 2026-12-29.
- Two kinds (owner, 2026-12-22): rebuilds, and alternatives with their own design (`"alternative": true`), always told apart on
  the site. An alternative must name what it replaces and have 5 stars; tools like T3 Code were placed by hand on `codex-app`
  because they do not name it.
- Search from well-known software (owner, 2026-12-22): `scan.py famous` starts from about 970 products and makes the link
  itself. `placed` names the software that the project does not name; its page then says "Does not say that it replaces X." A second,
  strict reading removes weak links. Some are left: gap G1.
- Since 2026-12-23 `guess` goes the other way: it reads the known projects (300 stars) set aside because they name no software, and
  `famous` checks its links. Both are part of the weekly run. Well-known open-source applications (VirtualBox) can be replaced too.
- Unofficial clients (owner, 2026-12-23): an application with its own interface that people use instead of the official one is an
  alternative, with `"client": true` and a note that it still needs the original service. Libraries, bots and web wrappers stay out.
- A project that says it replaces several software is under each: its entry is in one file and `also` names the others. A file with
  no project of its own is a page made only of such entries. Totals count a project once.
- Feature tables (owner, 2026-12-23): on the 137 pages with about 10 projects or more, in `data/features/`, written by `scripts/features.py`. The criteria are what the projects of the page announce, taken
  together; an AI model reads up to 15 projects a page, and each answer keeps the project's own words and their source. "Partial" and "no"
  passed a second reading. 66% of the cells are "Not stated". The 127 pages added last cost $78. Of 146 of their answers reread by hand,
  none was plainly false. Paid steps are kept in `.scan/features/`; no routine refreshes the tables yet.
- A fork that keeps the original's code (Valkey, KeyDB, ClassicPress, HyFetch) is not a rebuild or an alternative to it, and is not listed.
- A rebuild of a shell command with no star is left out (2026-12-23): 105 were exercises, such as 17 copies of `wc`.
- `claude-code` holds alternatives with their own code, checked by hand (README only). Copies stay out: its source leaked.
- `openai-skydive` (owner's OK, 2026-12-31): made by hand because the scan's model did not know the product. 38 projects of 100 stars or
  more, READMEs read by an AI model, so marked `auto`. Left out: a copy of another project (to add to
  `.scan/rejected.json` on the owner's PC before the next scan), projects that only compare themselves with Skydive, plugins and lists. In `scan.py write`, a page made by hand now
  counts as a known product, so later projects reach it.
- Never listed: leaked or decompiled code, original artwork, no source code.
  Claude Code rebuilds are only added by hand, because its source leaked.
- Some projects name their target only in AGENTS.md or ROADMAP.md, so the scan reads both.
- GitLab allows few anonymous reads and Codeberg refuses automated search: respect both, never work around.
- `keywords` (English and French) feed the home search through `data-keywords`; they are never page text.
- `refresh.py` groups projects with up to 30 releases in one query, and reads the others one by one: 1,284 single reads for 5,273
  projects. GitHub Actions allows 1,000 an hour for the repository. A push therefore reuses the numbers that the daily run read the
  same day (`read_today`). Past the limit, `in_turns` waits for
  the next hour and goes on, so a run can last over an hour.

## Interface and search engines

- Design rules: [docs/design.md](docs/design.md).
- Home order (owner): most downloads first. Never presented as a quality ranking.
- All facts are in the HTML; `site.js` only filters, sorts and draws the charts. Home page: 277 KB gzipped;
  the words of the descriptions are in `search.json`, loaded when a search starts.
- Google Search Console: registered, according to the owner, 2026-12-23; not checked in the console.
- Pages with one unreviewed project are `noindex` and left out of the sitemap (`indexed` in `build.py`).
- `build.py` stops when a GitHub project has no facts: run `refresh.py` after `scan.py`.

## Method (2026-12-23)

- The owner wants the same working method in every project. Added: the project sheet in `AGENTS.md`, `ROADMAP.md` and `docs/gaps.md`;
  the backlog, limits and next step moved there from this file. The site, data and workflow did not change.
- Owner's OK the same day: one writing agent at a time, issue triage state in `.issues/state.md`, the fix of G6, and GitHub's private
  vulnerability reporting turned on.
- Check run on Windows, in this checkout and in a fresh clone without `.scan/`: 1,711 software built, about 20 seconds.
