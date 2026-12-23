# Roadmap

Goal: one page per original software, with its open-source rebuilds and alternatives side by side, so that people
join a project before starting another. Decisions and their dates: [MEMORY.md](MEMORY.md). Shortfalls: [docs/gaps.md](docs/gaps.md).

## What works

- The site is online, with 2,515 software and 5,262 projects (measured 2026-12-23: `python scripts/build.py`, then
  `dist/catalog.json`, each project counted once).
- Facts are refreshed and the site is deployed every day by `.github/workflows/site.yml`.
- The home page filters by category, main language (Rust included) and last update.
- Ten pages compare the features that the projects announce, with their words and sources.
- New projects are found by `scripts/scan.py`, run weekly by the owner.

## Left

- Extend the feature tables to the pages with 10 projects or more (owner, 2026-12-23), and show them to the owner before publishing.
- Check by hand the 12 Claude Code projects that `scan.py write` reports.
- Finish the 113 name searches that GitHub's limit stopped; the weekly run does them. Projects for products the model does not
  know yet (Grok Bot, OpenAI Skydive) wait.

## Next step

Owner: register the site in Bing Webmaster Tools. Offer additions back to the source
lists (owner approval needed to contact them).
