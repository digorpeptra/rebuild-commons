# Roadmap

Goal: one page per original software, with its open-source rebuilds and alternatives side by side, so that people
join a project before starting another. Decisions and their dates: [MEMORY.md](MEMORY.md). Shortfalls: [docs/gaps.md](docs/gaps.md).

## What works

- The site is online, with 1,711 software and 3,109 projects (measured 2026-12-23: `python scripts/build.py`, then
  `dist/catalog.json`, each project counted once).
- Facts are refreshed and the site is deployed every day by `.github/workflows/site.yml`.
- The home page filters by category, main language (Rust included) and last update.
- New projects are found by `scripts/scan.py`, run weekly by the owner.

## Left

- Read the scan backlog: about 104 review calls, two weekly runs (estimated 2026-12-22, at 80 calls a
  run at most). Projects for products the model does not know yet (Grok Bot, OpenAI Skydive) wait.

## Next step

Owner: register the site in Google Search Console and Bing Webmaster Tools. Offer additions back to the source
lists (owner approval needed to contact them).
