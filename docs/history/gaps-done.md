# Closed gaps

Open ones are in [gaps.md](../gaps.md).

| Id | What was missing | Closed | Commit | Evidence |
|---|---|---|---|---|
| G6 | For a mistake in a `data/targets/` file, `build.py` stopped with `NameError: name 'path' is not defined` instead of naming the file (five messages in `load`). | 2026-12-23 | `3e6128e` | Each of the five mistakes, made in a temporary copy, now stops with the file's name. The 5,141 generated files are identical before and after. |
