"""Build the static site into dist/: one HTML, Markdown and JSON page per target.

Standard library only. Run scripts/refresh.py first for up-to-date GitHub facts.
"""
import html, json, os, pathlib, shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "dist"
BASE = os.environ.get("SITE_URL", "https://digorpeptra.github.io/rebuild-commons").rstrip("/")
REPO = "https://github.com/" + os.environ.get("SITE_REPO", "digorpeptra/rebuild-commons")
WISH = f"{REPO}/issues/new?template=wish.yml"
ADD = f"{REPO}/issues/new?template=add-project.yml"
CAVEAT = ("Summaries, stages and answers come from each project's own pages. "
          "Rebuild Commons does not verify them, scan downloads or judge legality.")
DATA_LICENSE = "https://creativecommons.org/licenses/by/4.0/"
CREDIT = f"Data under CC BY 4.0 ({DATA_LICENSE}): credit Rebuild Commons ({BASE}/) and say if you changed it."
WORDS = {"yes": "Yes", "partial": "Partial", "no": "No", "info": "", None: "Not stated"}
SYSTEMS = ["Windows", "macOS", "Linux"]  # shown for every project; the others are in its details
e = lambda value: html.escape(str(value), quote=True)


def fail(message):
    raise SystemExit(f"data error: {message}")


def load():
    live = json.loads((ROOT / "data/github.json").read_text("utf-8"))
    targets = []
    for path in sorted((ROOT / "data/targets").glob("*.json")):
        target = json.loads(path.read_text("utf-8"))
        target["slug"] = path.stem
        repos = [p["repo"] for p in target["projects"]]
        if len(set(map(str.lower, repos))) != len(repos):
            fail(f"{path.name}: a repository is listed twice")
        by_repo = {p["repo"]: p for p in target["projects"]}
        for p in target["projects"]:
            parent = p.get("based_on")
            if parent and (parent not in by_repo or by_repo[parent].get("based_on")):
                fail(f"{path.name}: {p['repo']}: based_on must name an original project in this file")
            if set(p["answers"]) - set(target["questions"]):
                fail(f"{path.name}: {p['repo']}: answer to an unknown question")
            for key, raw in p["answers"].items():
                value, text, source = verdict(raw)
                if isinstance(raw, dict) and not (value and value in WORDS and text and source.startswith("https://")):
                    fail(f"{path.name}: {p['repo']}: {key}: needs a known value, a text and an https source")
            if p["repo"] not in live["repos"]:
                fail(f"{p['repo']} has no GitHub facts: run scripts/refresh.py")
            p["github"] = live["repos"][p["repo"]]
        values = {k: {verdict(p["answers"].get(k))[0] for p in target["projects"]} - {None} for k in target["questions"]}
        if any("info" in found and len(found) > 1 for found in values.values()):
            fail(f"{path.name}: a question is either descriptive (info) or answered yes, partial or no")
        target["graded"] = {k: q for k, q in target["questions"].items() if "info" not in values[k]}
        # Alphabetical, each derived project right after the one it is based on.
        name = lambda p: p["name"].lower()
        target["projects"] = [row for p in sorted(target["projects"], key=name) if not p.get("based_on")
                              for row in [p] + sorted((c for c in target["projects"]
                                                       if c.get("based_on") == p["repo"]), key=name)]
        target["names"] = {r: p["name"] for r, p in by_repo.items()}
        target["wishes"] = [w for w in live["wishes"] if w["target"] == target["slug"]]
        targets.append(target)
    return targets, [w for w in live["wishes"] if not w["target"]], live["refreshed"]


def downloadable(p):
    return bool(p["github"] and p["github"]["release"] and p["github"]["release"]["has_files"])


def verdict(raw):
    """Value, text and source of an answer. A boolean is the short form of yes or no; None means not stated."""
    if isinstance(raw, dict):
        return raw.get("value"), raw.get("text", ""), raw.get("source", "")
    return {True: "yes", False: "no", None: None}[raw], "", ""


def systems(p):
    """Systems stated in the documentation, else those named by the release files."""
    return p.get("platforms") or (p["github"]["release"]["platforms"] if downloadable(p) else [])


def count(n, word):
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def tally(t):
    originals = [p for p in t["projects"] if not p.get("based_on")]
    derived = len(t["projects"]) - len(originals)
    text = f"{count(len(originals), 'independent rebuild')}"
    if derived:
        text += f" and {derived} based on another"
    ready = sum(map(downloadable, t["projects"]))
    return text + f". {ready} {'has' if ready == 1 else 'have'} downloads."


def families(t):
    """Each independent rebuild followed by the projects based on it."""
    groups = []
    for p in t["projects"]:
        groups[-1].append(p) if p.get("based_on") else groups.append([p])
    return groups


def page(title, description, body, path, depth, sources, alternates="", data=None):
    up = "../" * depth
    ld = ""
    if data:
        ld = '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#1c1e20">
<script>document.documentElement.dataset.view = new URLSearchParams(location.search).get("view") === "table" ? "table" : "list";
try {{ if (localStorage.rebuildCommonsTheme === "light") {{ document.documentElement.dataset.theme = "light"; document.querySelector("[name=theme-color]").content = "#fafaf8" }} }} catch {{}}</script>
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{BASE}/{path}">
<link rel="stylesheet" href="{up}assets/site.css">
<link rel="icon" href="{up}assets/icon.svg" type="image/svg+xml">
{alternates}{ld}
<script src="{up}assets/site.js" defer blocking="render"></script>
<noscript><style>.js{{display:none!important}}</style></noscript>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top glass"><a class="brand" href="{up or './'}">Rebuild Commons</a>
<nav aria-label="Site"><a href="{e(ADD)}">Add a project</a><button id="theme" type="button" class="js" aria-label="Light theme">Light</button></nav></header>
<main id="main">
{body}
</main>
<p id="say" class="sr" role="status"></p>
<footer><p>{e(CAVEAT)}</p>
<p>{sources}</p></footer>
</body>
</html>
"""


def wanted(heading, wishes, link):
    rows = "".join(f'<li><span>{count(w["votes"], "vote")}</span> <a href="{e(w["url"])}">{e(w["title"])}</a></li>' for w in wishes)
    listed = f'<ul class="wishes" role="list">{rows}</ul><p>Vote with a thumbs-up on GitHub, or ' if wishes else "<p>No request yet: "
    return f'<section id="wanted"><h2>{heading}</h2>{listed}<a href="{e(WISH)}">{link}</a>.</p></section>'


def home(targets, wishes, refreshed):
    rows = ""
    for t in targets:
        groups = families(t)
        marks = "".join(f'<span class="family">{"<i></i>" * len(group)}</span>' for group in groups)
        derived = len(t["projects"]) - len(groups)
        words = " ".join([t["name"], t["vendor"], t["kind"]] + [p["name"] for p in t["projects"]]).lower()
        rows += f"""<li data-words="{e(words)}"><a class="name" href="targets/{t['slug']}/">{e(t['name'])}</a> <span class="kind">{e(t['kind'])}</span>
<span class="marks" aria-hidden="true">{marks}</span> <span>{len(groups)} independent{f', <span class="derived">{derived} derived</span>' if derived else ""}</span></li>
"""
    body = f"""<h1>Open-source rebuilds, grouped by the software they replace</h1>
<div class="find glass js"><input id="q" type="search" aria-label="Software or project name" placeholder="Outlook, Power BI, MailCraft" autocomplete="off"><kbd>/</kbd></div>
<h2 class="sr">Software</h2>
<ul class="targets" role="list">
{rows}</ul>
<p id="none" hidden>Not listed. <a href="{e(ADD)}">Add a project</a> or <a href="{e(WISH)}">suggest the software</a>.</p>
{wanted("Wanted", wishes, "suggest software")}"""
    return page("Rebuild Commons: open-source rebuilds by original software",
                "Find open-source rebuilds of existing software, grouped by the software they replace.",
                body, "", 0,
                f'GitHub facts from {refreshed}. Data under <a href="{DATA_LICENSE}">CC BY 4.0</a>, credit Rebuild Commons: <a href="catalog.json">catalog.json</a>, <a href="llms.txt">llms.txt</a>, <a href="{REPO}">source</a>.',
                '<link rel="alternate" type="application/json" href="catalog.json">\n')


none = lambda text: f'<span class="none">{text}</span>'


def columns(t):
    """The columns after the project: label, classes, whether values differ by nature, and what a project's cell says.

    `in-list` and `in-table` columns are shown in that view only. A cell is its HTML and, when its text does not
    sort well, a sort key where more comes later.
    """
    def answer(key, question):
        def cell(p):
            value, text, source = verdict(p["answers"].get(key))
            if value is None:
                return none("Not stated"), None
            word = "" if value == "info" else f'<span class="{value}">{WORDS[value]}</span> '
            link = f' <a class="source" href="{e(source)}" aria-label="Source: {e(question)}, {e(p["name"])}">source</a>' if source else ""
            return word + (f"<span>{e(text)}</span>" if text else "") + link, ["no", "partial", "yes"].index(value) if word else None
        return cell

    def release(g):
        r = g["release"]
        if not r:
            return none("No release"), ""
        more = f'<span class="more">, {r["published"]}{", pre-release" if r["prerelease"] else ""}</span>'
        return f'<a class="code" href="{e(r["url"])}">{e(r["tag"])}</a>{more}{"" if r["has_files"] else ", no files"}', r["published"]

    def joining(p):
        g, url = p["github"], f"https://github.com/{e(p['repo'])}"
        if not g:
            return none("Unknown"), ""
        links = [f'<a href="{url}/blob/HEAD/CONTRIBUTING.md">Contributor guide</a>'] if g["contributing_guide"] else []
        if g["help_wanted"]:
            links.append(f'<a href="{url}/issues?q=is%3Aopen+label%3A%22good+first+issue%22%2C%22help+wanted%22">'
                         f'{count(g["help_wanted"], "open task")} for newcomers</a>')
        return ", ".join(links) or none("No guide found"), g["help_wanted"]

    others = lambda p: ", ".join(x for x in systems(p) if x not in SYSTEMS)
    github = lambda cell, gone="Unknown": lambda p: cell(p["github"]) if p["github"] else (none(gone), "")
    found = [("What it does", "in-list", True, lambda p: (e(p["summary"]), None)),
             ("License", "license", False, github(lambda g: (e(g["license"]) if g["license"] else none("No license found"), None)))]
    found += [(q, "in-table" if k in t["graded"] else "in-table wide", k not in t["graded"], answer(k, q)) for k, q in t["questions"].items()]
    found += [(x, "system", False, lambda p, x=x: ("<span>Yes</span>" if x in systems(p) else none("Not stated"), None)) for x in SYSTEMS]
    if any(map(others, t["projects"])):
        found.append(("Other systems", "in-table", False, lambda p: (e(others(p)) or none("Not stated"), None)))
    return found + [
        ("Latest release", "release", True, github(release, "No longer on GitHub")),
        ("Last change", "change", True, github(lambda g: (g["last_push"] + (", archived" if g["archived"] else ""), g["last_push"]))),
        ("Joining in", "in-table wide", False, joining),
        ("Stage, by its own account", "in-table wide", False, lambda p: (e(p["stage"]) if p["stage"] else none("Not stated"), None)),
        ("Stars", "in-table", True, github(lambda g: (f"{g['stars']:,}", g["stars"])))]


def project_row(p, t, columns):
    # Explicit roles keep the table a table for screen readers once CSS stacks it on small screens.
    name, parent = e(p["name"]), p.get("based_on")
    title = f'<a class="name" href="https://github.com/{e(p["repo"])}">{name}</a>' if p["github"] else f'<span class="name">{name}</span>'
    if parent:
        title += f' <span class="derived">based on <span data-label="Based on">{e(t["names"][parent])}</span></span>'
    if p.get("note"):
        title += f' <span class="note" data-label="Note">{e(p["note"])}</span>'
    row = (f'<tr role="row"{' class="child"' if parent else ""}><td role="cell" class="pick"><input class="js" type="checkbox" value="{e(p["repo"])}" aria-label="Compare {name}"></td>'
           f'<th role="rowheader" scope="row">{title}</th>')
    for label, classes, _, cell in columns:
        content, key = cell(p)
        row += f'\n<td role="cell" class="{classes}" data-label="{e(label)}"{"" if key is None else f' data-sort="{key}"'}>{content}</td>'
    return row + "</tr>"


def target_page(t, refreshed):
    facts = columns(t)
    heads = '<th role="columnheader" scope="col" class="pick"><span class="js">Compare</span></th><th role="columnheader" scope="col">Project</th>'
    heads += "".join(f'<th role="columnheader" scope="col" class="{classes}"{" data-plain" if plain else ""}>{e(label)}</th>' for label, classes, plain, _ in facts)
    bodies = "\n".join('<tbody role="rowgroup">' + "\n".join(project_row(p, t, facts) for p in family) + "</tbody>" for family in families(t))
    options = lambda found: "".join(f"<option>{e(x)}</option>" for x in sorted(set(found), key=str.lower))
    stated = [x for p in t["projects"] for x in systems(p)]
    licenses = [x for p in t["projects"] if p["github"] and p["github"]["license"] for x in p["github"]["license"].split(" OR ")]
    check = lambda name, value: f'<label><input type="checkbox" name="{name}" value="{e(value)}"> {e(value)}</label>'
    body = f"""<h1>{e(t['name'])}</h1>
<p class="what">{e(t['what'])} Made by {e(t['vendor'])}.</p>
<p id="notice" hidden>Some projects in this link were left out: they are not listed here, or the link names more than 4.</p>
<section id="all"><h2 class="sr" id="rebuilds" tabindex="-1">Rebuilds</h2>
<div class="bar"><p id="count">{count(len(t["projects"]), "project")}</p>
<button id="filter" type="button" class="js" popovertarget="filters">Filter</button>
<form id="filters" class="glass" popover aria-label="Filter">
<label><span>Runs on</span><select name="system"><option value="">Any system</option>{options(stated)}</select></label>
<label><span>License</span><select name="license"><option value="">Any license</option>{options(licenses)}</select></label>
<fieldset><legend>Answers yes to</legend>{"".join(check("yes", q) for q in t["graded"].values())}</fieldset>
<fieldset><legend>Only</legend>{check("downloads", "With downloads")}{check("independent", "Independent")}</fieldset></form>
<div id="active"></div>
<nav class="views js" aria-label="View"><a id="as-list" href="./">List</a><a id="as-table" href="?view=table">Table</a></nav></div>
<div class="scroll"><table id="list" role="table" aria-labelledby="rebuilds"><thead role="rowgroup"><tr role="row">{heads}</tr></thead>
{bodies}</table></div></section>
<section id="comparison" hidden><div class="bar"><h2 id="compared" tabindex="-1">Comparison</h2>
<label><input type="checkbox" id="only"> Differences only</label><a id="back" href="./">All rebuilds</a></div>
<table id="versus" role="table" aria-labelledby="compared"></table></section>
{wanted("Missing features", t["wishes"], "suggest a missing feature")}
<div id="tray" class="tray glass" role="region" aria-label="Projects to compare" hidden><p id="chosen"></p><button id="clear" type="button">Clear</button><a id="compare" href="?">Compare</a></div>"""
    data = {"@context": "https://schema.org", "@type": "ItemList", "name": f"Open-source rebuilds of {t['name']}",
            "itemListElement": [{"@type": "ListItem", "position": i, "item": {
                "@type": "SoftwareSourceCode", "name": p["name"], "description": p["summary"],
                "codeRepository": f"https://github.com/{p['repo']}"}} for i, p in enumerate(t["projects"], 1)]}
    return page(f"Open-source rebuilds of {t['name']}: Rebuild Commons",
                f"{tally(t)} Compare platforms, releases, activity and licenses.", body, f"targets/{t['slug']}/", 2,
                f'GitHub facts from {refreshed}, project pages read on {t["checked"]}. This page under <a href="{DATA_LICENSE}">CC BY 4.0</a>, credit Rebuild Commons: <a href="data.json">data.json</a>, <a href="index.md">index.md</a>.',
                '<link rel="alternate" type="text/markdown" href="index.md">\n<link rel="alternate" type="application/json" href="data.json">\n', data)


def markdown(t, refreshed):
    lines = [f"# Open-source rebuilds of {t['name']}", "", f"{t['what']} Made by {t['vendor']}. {tally(t)}", "",
             f"GitHub facts from {refreshed}; project pages read on {t['checked']}. {CAVEAT}", "", CREDIT, ""]
    for p in t["projects"]:
        g = p["github"]
        lines += [f"## {p['name']}", "", p["summary"], "", f"- Repository: https://github.com/{p['repo']}"]
        if p.get("based_on"):
            lines.append(f"- Based on: {t['names'][p['based_on']]} (https://github.com/{p['based_on']})")
        lines.append(f"- Stage, by its own account: {p['stage'] or 'not stated'}")
        for k, q in t["questions"].items():
            value, text, source = verdict(p["answers"].get(k))
            lines.append(f"- {q}: " + ". ".join(filter(None, [WORDS[value].lower(), text])) + (f" (source: {source})" if source else ""))
        if p.get("note"):
            lines.append(f"- Note: {p['note']}")
        if g is None:
            lines += ["- No longer on GitHub", ""]
            continue
        r = g["release"]
        runs_on = [", ".join(systems(p)), "" if downloadable(p) else "build from source"]
        lines += [f"- Runs on: {'; '.join(filter(None, runs_on)) or 'See release'}",
                  f"- Latest release: {r['tag']}{' (pre-release)' if r['prerelease'] else ''}, {r['published']}, {r['url']}" if r else "- Latest release: none",
                  f"- Last change: {g['last_push']}{' (archived)' if g['archived'] else ''}",
                  f"- License: {g['license'] or 'no license found'}", f"- Stars: {g['stars']}",
                  f"- Open tasks for newcomers: {g['help_wanted']}", ""]
    lines += ["## Most wanted features", ""] + ([f"- {w['title']}: {count(w['votes'], 'vote')}, {w['url']}" for w in t["wishes"]] or ["No request yet."])
    return "\n".join(lines) + "\n"


def write(path, text):
    file = OUT / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, "utf-8", newline="\n")


def main():
    targets, new_wishes, refreshed = load()
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    write("index.html", home(targets, new_wishes, refreshed))
    public = [{k: v for k, v in t.items() if k not in ("names", "graded")} for t in targets]
    dump = lambda data: json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    for t, clean in zip(targets, public):
        folder = f"targets/{t['slug']}/"
        write(folder + "index.html", target_page(t, refreshed))
        write(folder + "index.md", markdown(t, refreshed))
        write(folder + "data.json", dump({"refreshed": refreshed, "caveat": CAVEAT, "data_license": CREDIT, **clean}))
    write("catalog.json", dump({"refreshed": refreshed, "caveat": CAVEAT, "data_license": CREDIT, "targets": public, "wanted_software": new_wishes}))
    write("llms.txt", "\n".join([
        "# Rebuild Commons", "", "> Open-source rebuilds of existing software, grouped by the software they replace.", "",
        CAVEAT, CREDIT, "In JSON, a missing answer or a null value means unknown, not no. `based_on` marks a project derived from another.",
        "An answer is true, false, or an object with `value` (yes, partial, no, or info for a description), `text` and `source`.",
        "`platforms` lists the systems stated in a project's documentation and takes precedence over those of its release files.",
        "`license` is the SPDX expression the project declares; there, null means that no license was found.",
        "Before starting a new rebuild, check the target's page for a project to join.", "", "## Software", ""]
        + [f"- [{t['name']}]({BASE}/targets/{t['slug']}/index.md): {tally(t)}" for t in targets]
        + ["", "## Data", "", f"- [Full catalogue as JSON]({BASE}/catalog.json)", f"- [Suggest a project or a correction]({ADD})", ""]))
    urls = [""] + [f"targets/{t['slug']}/" for t in targets]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          + "".join(f"<url><loc>{BASE}/{u}</loc></url>" for u in urls) + "</urlset>\n")
    print(f"{len(targets)} targets built in {OUT}")


if __name__ == "__main__":
    main()
