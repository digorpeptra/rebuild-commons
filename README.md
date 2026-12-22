# Rebuild Commons

A community-run map of open-source rebuilds of existing software and alternatives to it, grouped by the software they replace.

**Site: https://digorpeptra.github.io/rebuild-commons/**

- **Who is already rebuilding X?** Competing projects sit side by side, so you can join one before starting another.
- **How do they differ?** License, platforms, releases and features, in a list, a table or a direct comparison.
- **What is missing?** People vote on software to rebuild and on missing features, never on the "best" project.

Most entries were found, sorted and described by AI models, and no person has reviewed them; each one says so.
Answers come from each project's own pages, with a source link where one was recorded. They are claims
by the authors: Rebuild Commons does not verify them, scan downloads or judge legality. It is run by
the author of BIcraft, one of the listed projects.

## Contribute

- [Add a project, suggest software or a missing feature](https://github.com/digorpeptra/rebuild-commons/issues/new/choose).
- Vote with a 👍 on an [open request](https://github.com/digorpeptra/rebuild-commons/issues?q=is%3Aissue+is%3Aopen+label%3Awish).
  A request appears on the site once a maintainer has accepted it.
- Fix an entry: edit its file in `data/targets/` and open a pull request.

## For AI agents and scripts

Start from [llms.txt](https://digorpeptra.github.io/rebuild-commons/llms.txt) or
[catalog.json](https://digorpeptra.github.io/rebuild-commons/catalog.json). Each software page also
exists as `index.md` and `data.json`.

## Build

Python 3.12 or later, no dependency. `python scripts/build.py` writes the site to `dist/`.
`python scripts/refresh.py` updates the GitHub facts first; it needs a signed-in `gh`.

## License

Code: [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE), at your option. Data in `data/`: [CC BY 4.0](data/LICENSE), credit
"Rebuild Commons" with a link to the site.
