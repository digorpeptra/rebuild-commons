# Rebuild Commons: agent instructions

Read `MEMORY.md`, then `docs/existing-sites.md` before proposing scope or architecture.
Open work is in `ROADMAP.md` and `docs/gaps.md`.

- The unit of the catalogue is the **original software** (the target); projects attach to it.
- Reuse and credit existing open data before collecting it again. Check each source's license.
- "Clean-room", parity and AI involvement are claims by project authors. Record them as
  claims with a source link; never present them as verified, and give no legal guarantee.
- Never host or link original binaries, leaked code or proprietary assets.
- Maintainers who list their own project disclose it.
- Publishing, posting or contacting other maintainers needs the owner's explicit approval.
- Before changing the interface, read `docs/design.md`. Before changing what is scanned, read the top of `scripts/scan.py`.

## Project sheet

The fields come from the owner's common method (personal skill `project-method`); contributors do not need it.

| Field | Content |
|---|---|
| Level | public |
| Check | `python scripts/build.py`: offline, free, about 20 seconds. It checks the entries in `data/targets/` against `data/github.json`, checks the form of `data/features/`, and rebuilds the git-ignored `dist/`. It does not cover `refresh.py`, `scan.py`, `features.py`, whether entries are true, links, or how pages look (list in `docs/design.md`). |
| Repositories | One, public, and the source: `digorpeptra/rebuild-commons`. No private copy. Every commit is public for good; commit as `digorpeptra`. |
| Plan | [ROADMAP.md](ROADMAP.md) and [docs/gaps.md](docs/gaps.md). The state of issue triage goes in `.issues/state.md`, ignored by Git and created when first needed. |
| Approvals | The owner's OK before any commit, push, merge, post or contact with other maintainers. A push to `main` deploys the site. Standing OK: none recorded. The daily workflow deploys by itself. |
| Agents | One writing agent at a time (owner, 2026-12-23). `scan.py` and `features.py` run only on the owner's PC: they cost money and need `.scan/`, which is not in Git and must not be shared or deleted. Two agents must not build in the same checkout (`dist/` is emptied) nor use up the same GitHub hourly limit. |

Tools: `git`, `gh` and the scripts are enough here; no MCP server is needed.
