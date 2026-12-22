# Handoff index

## Decisions (owner, 2026-12-22)

- Independent site: one page per original software, competing rebuilds side by side. It reuses the
  open data of existing lists and sends additions back. Survey: [docs/existing-sites.md](docs/existing-sites.md).
- Scope: rebuilt software and tools in any language, with a Rust filter later; games excluded at first.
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

## State

- `data/targets/*.json`: curated entries read from project pages on 2026-12-22. Power BI: 9 projects,
  the owner's 7 criteria, sourced answers `{value: yes|partial|no|info, text, source}` with sources
  pinned to commits. Outlook: 12 projects, 2 boolean criteria. `platforms` lists the systems a project
  names. A missing answer shows "Not stated".
- `scripts/refresh.py`: GitHub facts and accepted votes into `data/github.json`, through `gh`. The
  license comes from `Cargo.toml` first, because GitHub reports only one license of a dual license.
- `scripts/build.py` (Python 3.12, pinned in the workflow): `dist/` with HTML, Markdown and JSON per
  target, `llms.txt`, `catalog.json`. Bad data stops the build.
- UI (`assets/`): dark by default, light on request; glass on what floats (header, search, filters,
  compare bar); list and table views, filters, comparison of 2 to 4 projects through the URL. The only
  colour marks projects derived from another one.
- `.github/`: issue forms and a daily build-and-deploy workflow.
- A vote appears on the site only after a maintainer adds `target:<slug>` or `new-target`.

## Checks (2026-12-22, headless Edge)

- 107 behaviour checks at 1440 and 390 px pass; no page overflow from 320 to 2560 px on 5 views; no
  third-party request. The test scripts are temporary and not in this repository.
- Text on glass measured at 6.4:1 or better in both themes, scrolling over a stress page. `--glass`
  sets this: measure again after changing its opacity.
- Not tested: Safari, Firefox, screen reader, real phone.

## Known limits

- On a `github.io/<repo>` address, `llms.txt` is not at the domain root, where some agents look.
  Pages link to it; a custom domain would fix it.
- Each new target needs its `target:<slug>` issue label, created by hand.

## Next step

Add more targets, and offer additions back to the existing lists (owner approval needed to contact them).
