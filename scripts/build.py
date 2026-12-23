"""Build the static site into dist/: one HTML, Markdown and JSON page per target.

Standard library only. Run scripts/refresh.py first for up-to-date GitHub facts.
"""
import csv, datetime, hashlib, html, json, os, pathlib, shutil, urllib.parse
from scan import INDEX, LISTS, MIN_STARS

ROOT = pathlib.Path(__file__).resolve().parent.parent
# In the address of the style and the script: a browser keeps files for ten minutes, and would show a new page with the old ones.
VERSION = hashlib.sha256(b"".join((ROOT / "assets" / name).read_bytes().replace(b"\r\n", b"\n") for name in ("site.css", "site.js"))).hexdigest()[:8]
OUT = ROOT / "dist"
BASE = os.environ.get("SITE_URL", "https://digorpeptra.github.io/rebuild-commons").rstrip("/")
REPO = "https://github.com/" + os.environ.get("SITE_REPO", "digorpeptra/rebuild-commons")
WISH = f"{REPO}/issues/new?template=wish.yml"
ADD = f"{REPO}/issues/new?template=add-project.yml"
CAVEAT = ("Summaries, stages and answers come from each project's own pages. "
          "Rebuild Commons does not verify them, scan downloads or judge legality.")
ORIGINS = "Stars, downloads, releases and dates come from GitHub, GitLab and Codeberg."
DATA_LICENSE = "https://creativecommons.org/licenses/by/4.0/"
CREDIT = f"Data under CC BY 4.0 ({DATA_LICENSE}): credit Rebuild Commons ({BASE}/) and say if you changed it."
AUTO = "Entries marked “Sorted automatically” were read and grouped by an AI model, and no person has reviewed them."
MEANING = "A rebuild does the job the way the original does; an alternative has a design of its own."
AUTO_FIELD = "`auto` is the date an AI model sorted the entry from its README; no person has reviewed it."
CLAIMS = "These answers are what the projects say about themselves, read in their own pages by an AI model and not verified."
SILENCE = "“Not stated” means that the pages read do not say, not that the feature is missing."
FEATURES = 12  # rows of the feature table before "Show all"
WORDS = {"yes": "Yes", "partial": "Partial", "no": "No", "info": "", None: "Not stated"}
# The colors GitHub gives to the most common languages here (github-linguist, languages.yml). The others get a gray dot.
COLORS = {"Rust": "#dea584", "Python": "#3572a5", "Go": "#00add8", "C++": "#f34b7d", "JavaScript": "#f1e05a", "TypeScript": "#3178c6", "C": "#555555",
          "C#": "#7355dd", "Swift": "#f05138", "Java": "#b07219", "Kotlin": "#a97bff", "HTML": "#e34c26", "Haskell": "#5e5086", "PHP": "#4f5d95",
          "Shell": "#89e051", "Objective-C": "#438eff", "Ruby": "#701516"}
e = lambda value: html.escape(str(value), quote=True)


def fail(message):
    raise SystemExit(f"data error: {message}")


def trends(live):
    """Add to each project what it gained in 7 days, and say whether the history has that day.

    `stars_7d` and `downloads_7d` are missing for a project followed for less than 7 days, and null when they cannot
    be told: the total went down, because files or accounts were removed, or it was not read today.
    """
    path, today = ROOT / "data/history.csv", live["refreshed"]
    start = (datetime.date.fromisoformat(today) - datetime.timedelta(days=7)).isoformat()
    if not path.exists():
        return False
    with path.open(encoding="utf-8", newline="") as lines:
        rows = list(csv.DictReader(lines))
    if start not in {row["date"] for row in rows}:  # a day without any line was not read
        return False
    then = {row["repo"]: row for row in rows if row["date"] <= start}  # only changes are written: the last line holds
    for repo, facts in live["repos"].items():
        if facts and repo in then:
            for key in ("stars", "downloads"):
                gain = None if facts[key] is None or facts.get("read", today) != today else facts[key] - int(then[repo][key] or 0)
                facts[key + "_7d"] = gain if gain is not None and gain >= 0 else None
    return True


def share(targets):
    """Put a project under each software it says it replaces: `also` names the others, and its entry is kept in one file."""
    pages, extra = {t["name"]: t for t in targets}, []
    for t in pages.values():
        for p in t["projects"]:
            for name in p.get("also", []):
                if name in pages:  # answers and parents belong to the page of the entry
                    others = [n for n in [t["name"], *p["also"]] if n != name]
                    extra.append((pages[name], {**{k: v for k, v in p.items() if k != "based_on"}, "answers": {}, "alternative": True, "also": others}))
    for t, p in extra:
        if p["repo"].lower() not in {x["repo"].lower() for x in t["projects"]}:
            t["projects"].append(p)


def distinct(targets):
    """Each project once, whatever the number of pages that show it."""
    return list({p["repo"]: p for t in targets for p in t["projects"]}.values())


def announced(stem, repos):
    """The features that the projects of a page state, as displayed, or None. A project missing from `answers` was not read."""
    path = ROOT / f"data/features/{stem}.json"
    if not path.exists():
        return None
    found = json.loads(path.read_text("utf-8"))
    answers = {}
    for repo in repos:
        if repo in found["answers"]:
            answers[repo] = {}
            for key, a in found["answers"][repo].items():
                if a["value"] not in ("yes", "partial", "no") or not a["quote"] or not a["source"].startswith("https://"):
                    fail(f"features/{stem}.json: {repo}: {key}: needs yes, partial or no, a quote and an https source")
                if a["value"] == "yes" or a.get("second_check") is True:  # partial and no need a second reading
                    answers[repo][key] = {x: a[x] for x in ("value", "quote", "source")}
    criteria = [c for c in found["criteria"] if any(c["id"] in cells for cells in answers.values())]
    groups = list(dict.fromkeys(c["group"] for c in criteria))
    criteria.sort(key=lambda c: groups.index(c["group"]))
    return {"checked": found["checked"], "about": f"{CLAIMS} {SILENCE} A project missing from `answers` was not read.",
            "criteria": criteria, "answers": answers} if criteria else None


def load():
    live = json.loads((ROOT / "data/github.json").read_text("utf-8"))
    followed = trends(live)
    files = {path.stem: json.loads(path.read_text("utf-8")) for path in sorted((ROOT / "data/targets").glob("*.json"))}
    share(files.values())
    targets = []
    for stem, target in files.items():
        target["slug"] = stem
        target["followed"] = followed
        # Projects outside GitHub wait here until scripts/refresh.py has read them.
        target["projects"] = [p for p in target["projects"] if p["repo"].count("/") == 1 or p["repo"] in live["repos"]]
        if not target["projects"]:
            continue
        repos = [p["repo"] for p in target["projects"]]
        if len(set(map(str.lower, repos))) != len(repos):
            fail(f"{stem}.json: a repository is listed twice")
        by_repo = {p["repo"]: p for p in target["projects"]}
        for p in target["projects"]:
            parent = p.get("based_on")
            if parent and (parent not in by_repo or by_repo[parent].get("based_on")):
                fail(f"{stem}.json: {p['repo']}: based_on must name an original project in this file")
            if set(p["answers"]) - set(target["questions"]):
                fail(f"{stem}.json: {p['repo']}: answer to an unknown question")
            for key, raw in p["answers"].items():
                value, text, source = verdict(raw)
                if isinstance(raw, dict) and not (value and value in WORDS and text and source.startswith("https://")):
                    fail(f"{stem}.json: {p['repo']}: {key}: needs a known value, a text and an https source")
            if target["name"] in p.get("placed", []):  # the link is ours, not the project's
                p["note"] = " ".join(filter(None, [f"Does not say that it replaces {target['name']}.", p.get("note")]))
            if p.get("client"):
                p["note"] = " ".join(filter(None, [p.get("note"), "Unofficial application: it still needs the original service."]))
            if p["repo"] not in live["repos"]:
                fail(f"{p['repo']} has no GitHub facts: run scripts/refresh.py")
            p["github"] = live["repos"][p["repo"]]
        values = {k: {verdict(p["answers"].get(k))[0] for p in target["projects"]} - {None} for k in target["questions"]}
        if any("info" in found and len(found) > 1 for found in values.values()):
            fail(f"{stem}.json: a question is either descriptive (info) or answered yes, partial or no")
        target["graded"] = {k: q for k, q in target["questions"].items() if "info" not in values[k]}
        # Alphabetical, each derived project right after the one it is based on.
        name = lambda p: p["name"].lower()
        target["projects"] = [row for p in sorted(target["projects"], key=name) if not p.get("based_on")
                              for row in [p] + sorted((c for c in target["projects"]
                                                       if c.get("based_on") == p["repo"]), key=name)]
        target["names"] = {r: p["name"] for r, p in by_repo.items()}
        target["wishes"] = [w for w in live["wishes"] if w["target"] == target["slug"]]
        target["features"] = announced(stem, [p["repo"] for p in target["projects"]])
        targets.append(target)
    return targets, [w for w in live["wishes"] if not w["target"]], live["refreshed"]


def address(repo):
    """`owner/name` is on GitHub; other projects start with their host."""
    return "https://" + ("" if repo.count("/") > 1 else "github.com/") + repo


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


def when(day, today):
    """How long ago, next to the exact day. `today` is the day the facts were read, not the day of the visit."""
    n = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(day)).days
    text = ("Today" if n < 1 else "Yesterday" if n < 2 else f"{n} days ago" if n < 14 else f"{n // 7} weeks ago" if n < 60
            else f"{n // 30} months ago" if n < 730 else f"{n // 365} years ago")
    return f'<time{' class="new"' if n <= 30 else ""} datetime="{day}" title="{long_date(day)}">{text}</time>'


def long_date(day):
    day = datetime.date.fromisoformat(day)
    return f"{day:%B} {day.day}, {day.year}"


def short(n):
    """1,234 as 1.2k. The exact number stays in the page of the software."""
    for size, unit in (1e6, "M"), (1e3, "k"):
        if n >= size:
            return f"{n / size:.{0 if n >= 10 * size else 1}f}{unit}"
    return str(n)


def kinds(t):
    """How many projects rebuild the software, and how many replace it with a design of their own."""
    others = sum(bool(p.get("alternative")) for p in t["projects"])
    rebuilds = len(t["projects"]) - others
    return " and ".join(filter(None, [rebuilds and count(rebuilds, "rebuild"), others and count(others, "alternative")]))


def mixed(t):
    return len({bool(p.get("alternative")) for p in t["projects"]}) > 1


def tally(t):
    derived = sum(bool(p.get("based_on")) for p in t["projects"])
    text = kinds(t) + (f", {derived} of them based on another" if derived else "")
    ready = sum(map(downloadable, t["projects"]))
    return text + f". {ready} {'has' if ready == 1 else 'have'} downloads."


def families(t):
    """Each independent project followed by the projects based on it."""
    groups = []
    for p in t["projects"]:
        groups[-1].append(p) if p.get("based_on") else groups.append([p])
    return groups


def indexed(t):
    """A page with a single project that no person has reviewed adds little to the project's own page: search engines are asked to skip it."""
    return len(t["projects"]) > 1 or not t["projects"][0].get("auto")


def modified(t):
    """The day the entries last changed: when they were read, or a later release."""
    releases = [p["github"]["release"]["published"] for p in t["projects"] if p["github"] and p["github"]["release"]]
    return max([t["checked"]] + [p["auto"] for p in t["projects"] if p.get("auto")] + releases)


def unreviewed(t):
    n = sum(bool(p.get("auto")) for p in t["projects"])
    return f"{n} of {count(len(t['projects']), 'project')} sorted automatically by an AI model and not reviewed by a person." if n else ""


def is_open(p):
    return bool(p["github"] and p["github"]["license"] and not p["github"]["license"].startswith("LicenseRef-"))


def phrase(t):
    """What the page is about. "Open-source" needs a known license: without one, the source is only visible."""
    word = "Open-source alternative" if any(map(is_open, t["projects"])) else "Alternative"
    return f"{word}{'' if len(t['projects']) == 1 else 's'} to {t['name']}"


def headline(t):
    n = len(t["projects"])
    return f"{phrase(t)}: {t['projects'][0]['name']}" if n == 1 else f"{phrase(t)}: {n} projects compared"


def some(names):
    """Up to four names, or the first three and how many more."""
    shown = names if len(names) <= 4 else names[:3] + [f"{len(names) - 3} more"]
    return f"{', '.join(shown[:-1])} and {shown[-1]}" if len(shown) > 1 else shown[0]


def outline(t):
    """Page description: the project's own summary, or the names of the projects."""
    names = [p["name"] for p in t["projects"]]
    if len(names) == 1:
        return f"{names[0]}, {'an alternative to' if t['projects'][0].get('alternative') else 'a rebuild of'} {t['name']}. {t['projects'][0]['summary']}"
    return f"{some(names)}: compare {len(names)} replacements for {t['name']} by platform, license, latest release and activity."


SITE = {"@type": "WebSite", "@id": f"{BASE}/#site", "name": "Rebuild Commons", "url": f"{BASE}/", "inLanguage": "en",
        "publisher": {"@type": "Organization", "@id": f"{BASE}/#publisher", "name": "Rebuild Commons", "url": f"{BASE}/", "sameAs": REPO}}


def catalogue_data(targets):
    return [SITE, {
        "@type": "Dataset", "@id": f"{BASE}/#catalogue", "name": "Rebuild Commons catalogue of software rebuilds and alternatives", "url": f"{BASE}/",
        "description": f"{count(len(distinct(targets)), 'project')} that rebuild or replace {len(targets):,} existing programs and services, with license, "
                       f"platforms, releases and activity. {CAVEAT} {AUTO}",
        "license": DATA_LICENSE, "isAccessibleForFree": True, "creator": {"@id": f"{BASE}/#publisher"},
        "dateModified": max(map(modified, targets)),
        "distribution": {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{BASE}/catalog.json"}}]


def target_data(t):
    url = f"{BASE}/targets/{t['slug']}/"

    def project(p):
        found = {"@type": "SoftwareSourceCode", "name": p["name"], "description": p["summary"], "codeRepository": address(p["repo"])}
        if p.get("based_on"):
            found["isBasedOn"] = address(p["based_on"])
        return found
    return [SITE, {
        "@type": "CollectionPage", "@id": url, "url": url, "name": headline(t), "description": " ".join(filter(None, [outline(t), CAVEAT, unreviewed(t)])),
        "isPartOf": {"@id": SITE["@id"]}, "license": DATA_LICENSE, "dateModified": modified(t),
        "about": {"@type": "SoftwareApplication", "name": t["name"], "description": t["what"]},
        "mainEntity": {"@type": "ItemList", "name": f"Replacements for {t['name']}", "numberOfItems": len(t["projects"]),
                       "itemListElement": [{"@type": "ListItem", "position": i, "item": project(p)} for i, p in enumerate(t["projects"], 1)]}}, {
        "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Rebuild Commons", "item": f"{BASE}/"},
            {"@type": "ListItem", "position": 2, "name": t["name"], "item": url}]}]


GITHUB_MARK = '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0a8 8 0 0 0-2.53 15.59c.4.07.55-.17.55-.38v-1.33c-2.23.48-2.7-1.07-2.7-1.07-.36-.93-.89-1.17-.89-1.17-.73-.5.05-.49.05-.49.8.06 1.23.83 1.23.83.72 1.22 1.88.87 2.34.66.07-.52.28-.87.5-1.07-1.77-.2-3.64-.89-3.64-3.95 0-.88.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82a7.6 7.6 0 0 1 4 0c1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48v2.2c0 .21.15.46.55.38A8 8 0 0 0 8 0Z"/></svg>'


def page(title, description, body, path, depth, sources, alternates, data, index=True):
    up = "../" * depth
    home, about = up or "./", f"{up}about/"
    ld = '<script type="application/ld+json">' + json.dumps({"@context": "https://schema.org", "@graph": data}, ensure_ascii=False).replace("<", "\\u003c") + "</script>"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#000000">
<script>document.documentElement.dataset.view = new URLSearchParams(location.search).get("view") === "table" ? "table" : "list";
try {{ if (localStorage.rebuildCommonsTheme === "light") {{ document.documentElement.dataset.theme = "light"; document.querySelector("[name=theme-color]").content = "#f5f5f7" }} }} catch {{}}</script>
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
{"" if index else '<meta name="robots" content="noindex, follow">' + chr(10)}<link rel="canonical" href="{BASE}/{path}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Rebuild Commons">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{BASE}/{path}">
<meta property="og:image" content="{BASE}/assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Rebuild Commons: who is already rebuilding it?">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="{up}assets/site.css?v={VERSION}">
<link rel="icon" href="{up}assets/icon.svg" type="image/svg+xml">
{alternates}{ld}
<script src="{up}assets/site.js?v={VERSION}" defer blocking="render"></script>
<noscript><style>.js,.pick{{display:none!important}}.pick+th{{left:0!important;padding-left:1.5rem!important}}</style></noscript>
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="top glass"><a class="brand" href="{home}"><img src="{up}assets/icon.svg" alt="" width="24" height="24">Rebuild Commons</a>
<button id="theme" type="button" class="js" aria-label="Light theme"><svg viewBox="0 0 16 16" aria-hidden="true"><path fill-rule="evenodd" d="M8 1a7 7 0 1 0 0 14A7 7 0 0 0 8 1Zm0 1.5v11a5.5 5.5 0 0 1 0-11Z"/></svg></button>
<button type="button" class="menu" popovertarget="menu">Menu</button>
<nav id="menu" popover aria-label="Site"><a href="{home}#software">Software</a><a href="{home}#wanted">Wanted</a><a href="{about}"{' aria-current="page"' if path == "about/" else ""}>About</a><a href="{e(ADD)}">Add a project</a><a href="{REPO}">{GITHUB_MARK}GitHub</a></nav></header>
<main id="main">
{body}
</main>
<p id="say" class="sr" role="status"></p>
<footer><div class="links">
<section><h2>Catalogue</h2><a href="{home}#software">All software</a><a href="{home}#wanted">Wanted software</a></section>
<section><h2>Contribute</h2><a href="{e(ADD)}">Add a project</a><a href="{about}#correct">Correct or remove an entry</a><a href="{e(WISH)}">Suggest software</a></section>
<section><h2>Open data</h2><a href="{up}catalog.json">Catalogue as JSON</a><a href="{up}catalog.md">Catalogue as text</a><a href="{up}llms.txt">For AI agents</a><a href="{DATA_LICENSE}">CC BY 4.0 license</a></section>
<section><h2>About</h2><a href="{about}#entries">How entries are made</a><a href="{about}#who">Who runs this site</a><a href="{about}#privacy">Privacy</a><a href="{REPO}">Source on GitHub</a></section></div>
<p>Product names belong to their owners. Rebuild Commons is independent and is not affiliated with or endorsed by them.</p>
<p>{e(CAVEAT)}</p>
<p>{sources}</p></footer>
</body>
</html>
"""


def updated(refreshed):
    return f'Updated <time datetime="{refreshed}">{long_date(refreshed)}</time>'


def wanted(heading, invitation, wishes, link):
    rows = "".join(f'<li><a href="{e(w["url"])}">{e(w["title"])}</a> <span>{count(w["votes"], "vote")}</span></li>' for w in wishes)
    return (f'<section id="wanted"><h2>{heading}</h2><p>{invitation} Others vote for it on GitHub with a thumbs-up.</p>'
            f'{f"""<ul class="panel rows" role="list">{rows}</ul>""" if rows else ""}<a class="pill" href="{e(WISH)}">{link}</a></section>')


def age(day, today):
    n = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(day)).days
    return "Last 7 days" if n <= 7 else "8 to 30 days" if n <= 30 else "1 to 12 months" if n <= 365 else "Over a year"


def home(targets, wishes, refreshed):
    # Every software is in the HTML; the script counts these rows to draw the charts, and shows some of them at a time.
    def row(t, last):
        found = [p["github"] for p in t["projects"] if p["github"]]
        stars, files = sum(g["stars"] for g in found), [g["downloads"] for g in found if g["downloads"] is not None]
        gains = [g["downloads_7d"] for g in found if g.get("downloads_7d") is not None]
        languages = "|".join(sorted({g["language"] for g in found if g["language"]}))

        def cell(n, word, span=""):
            return f'<td role="cell" data-sort="{n}">{"+" if span and n else ""}{short(n)}<span class="unit"> {word}{"" if n == 1 else "s"}{span}</span></td>'
        # A release can have files whose downloads nobody counts.
        uncounted = "Unknown" if not found or any(map(downloadable, t["projects"])) else "None"
        return (f'<tr role="row" data-category="{e(t["kind"])}" data-language="{e(languages)}" data-updated="{age(last, refreshed) if last else ""}" data-projects="{" ".join(str(number[p["repo"]]) for p in t["projects"])}" data-keywords="{e(", ".join(t.get("keywords", [])))}">'
                f'<th role="rowheader" scope="row"><a class="name" href="targets/{t["slug"]}/">{e(t["name"])}</a>\n<small>{e(", ".join(p["name"] for p in t["projects"]))}</small></th>'
                + cell(len(t["projects"]), "project") + (cell(stars, "star") if found else f'<td role="cell">{none("Unknown")}</td>')
                + (cell(sum(files), "download") if files else f'<td role="cell">{none(uncounted)}</td>')
                + ((cell(sum(gains), "download", " in 7 days") if gains else f'<td role="cell">{none("Unknown" if files else uncounted)}</td>') if t["followed"] else "")
                + (f'<td role="cell" data-sort="{last}">{when(last, refreshed)}</td>' if last else f'<td role="cell">{none("Unknown")}</td>') + "</tr>")
    last = {t["slug"]: max([p["github"]["last_push"] for p in t["projects"] if p["github"]], default="") for t in targets}
    # Most downloads first, unknown counts last, then most projects, then latest update. site.js starts from the same order.
    downloads = lambda t: sum(p["github"]["downloads"] or 0 for p in t["projects"] if p["github"])
    counted = lambda t: any(p["github"] and p["github"]["downloads"] is not None for p in t["projects"])
    ordered = sorted(sorted(targets, key=lambda t: t["name"].lower()), key=lambda t: last[t["slug"]], reverse=True)
    ordered.sort(key=lambda t: (not counted(t), -downloads(t), -len(t["projects"])))
    projects = distinct(targets)
    number = {p["repo"]: i for i, p in enumerate(projects)}
    unread = sum(bool(p.get("auto")) for p in projects)
    chart = lambda name, title, more="": f'<div class="panel chart" role="group" aria-labelledby="by-{name}"><h2 id="by-{name}">{title}</h2><div id="{name}" class="facets"></div>{more}</div>'
    followed = targets[0]["followed"]
    columns = {"software": "Software", "projects": "Projects", "stars": "Stars", "downloads": "Downloads", **({"recent": "Last 7 days"} if followed else {}), "updated": "Last update"}
    heads = "".join(f'<th role="columnheader" scope="col" data-key="{key}"{' aria-sort="descending"' if key == "downloads" else ""}>{x}</th>' for key, x in columns.items())
    body = f"""<div class="hero"><h1>Who is already rebuilding it?</h1>
<p>Open-source rebuilds and alternatives, side by side.</p>
<search class="js"><input id="q" type="search" aria-label="Search software or projects" placeholder="Search software or projects" aria-keyshortcuts="/" autocomplete="off" spellcheck="false"></search></div>
<div id="charts" class="charts js">
{chart("category", "Category")}
{chart("language", "Language")}
{chart("updated", "Last update", "<p>Bars count software. Select a bar to filter the list, and one in each chart to combine them. Software rebuilt in several languages counts once in each.</p>")}
</div>
<section id="software"><div class="controls"><div class="heading"><h2 id="total" tabindex="-1">{len(targets):,} software, {count(len(projects), "project")}</h2><p class="fine">{updated(refreshed)}</p></div>
<div id="chips" class="chips"></div><button id="filter" type="button" class="pill js" aria-controls="charts" hidden>Filter</button></div>
<table id="index" class="panel{" followed" if followed else ""}" role="table" aria-labelledby="total"><thead role="rowgroup"><tr role="row">{heads}</tr></thead>
<tbody role="rowgroup">
{chr(10).join(row(t, last[t["slug"]]) for t in ordered)}
</tbody></table>
<p id="none" class="panel" hidden>Try another word or remove a filter. If it is not listed, <a href="{e(ADD)}">add a project</a> or <a href="{e(WISH)}">suggest the software</a>.</p>
<button id="more" type="button" class="pill js" hidden>Show more</button>
{f'<p class="fine">{unread:,} of {count(len(projects), "project")} were sorted automatically by an AI model and not reviewed by a person. <a href="about/#entries">How entries are made</a></p>' if unread else ""}</section>
{wanted("Wanted", "Is the software you want rebuilt missing here? Suggest it.", wishes, "Suggest software")}"""
    return page("Open-source alternatives by original software: Rebuild Commons",
                f"Find open-source rebuilds of and alternatives to {len(targets):,} existing programs and services, grouped by the software they replace. Compare platforms, licenses and releases.",
                body, "", 0, ORIGINS,
                '<link rel="alternate" type="application/json" href="catalog.json">\n<link rel="alternate" type="text/markdown" href="catalog.md">\n',
                catalogue_data(targets))


none = lambda text, classes="none": f'<span class="{classes}">{text}</span>'
source_link = lambda p: f'<a class="get code" href="{e(address(p["repo"]))}" aria-label="Source code of {e(p["name"])}">Source code</a>'


def release_link(p):
    r = p["github"]["release"]
    return f'<a class="get{"" if r["has_files"] else " plain"}" href="{e(r["url"])}" title="{e(r["tag"])}" aria-label="{e(r["tag"])}, latest release of {e(p["name"])}">{e(r["tag"])}</a>'


def columns(t, refreshed):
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

    def release(p):
        r = p["github"]["release"]
        if not r:
            return source_link(p) + '<small class="none">No release</small>', ""
        notes = ["Pre-release"] * r["prerelease"] + ["No files"] * (not r["has_files"])
        return release_link(p) + f'<small class="day">{long_date(r["published"])}</small>' + "".join(f"<small>{x}</small>" for x in notes), r["published"]

    def joining(p):
        g, url = p["github"], e(address(p["repo"]))
        links = [f'<a href="{url}/blob/HEAD/CONTRIBUTING.md">Contributor guide</a>'] if g["contributing_guide"] else []
        if g["help_wanted"]:
            links.append(f'<a href="{url}/issues?q=is%3Aopen+label%3A%22good+first+issue%22%2C%22help+wanted%22">'
                         f'{count(g["help_wanted"], "open task")} for newcomers</a>')
        return ", ".join(links) or none("No guide found"), g["help_wanted"]

    def number(key, word):
        def cell(p):
            n = p["github"][key]
            if n is None:
                return none("Unknown" if downloadable(p) else "No files", "none blank"), ""
            gain = p["github"].get(key + "_7d", "new")
            trend = "" if not t["followed"] or not gain else "Followed for under 7 days" if gain == "new" else f"+{gain:,} in 7 days"
            return f'{n:,}<span class="unit"> {word}{"" if n == 1 else "s"}</span>' + (f' <small class="trend{" in-table" if gain == "new" else ""}">{trend}</small>' if trend else ""), n
        return cell

    def language(p):
        name = p["github"]["language"]
        return f'<i style="background:{COLORS.get(name, "var(--dim)")}"></i>{e(name)}' if name else none("Not detected", "none blank"), None

    # `blank` marks what the list leaves out because its row already says it.
    hosted = lambda cell, gone=none("Unknown", "none blank"): lambda p: cell(p) if p["github"] else (gone, "")
    return [("What it does", "in-list", True, lambda p: (e(p["summary"]), None)),
            ("Systems", "fact", False, lambda p: (e(", ".join(systems(p))) or none('<span class="unit">Systems </span>not stated'), None)),
            ("License", "fact", False, hosted(lambda p: (e(p["github"]["license"] or "").replace(" OR ", " or ") or none("No license found"), None))),
            ("Language", "fact", False, hosted(language))] + [
            (q, "in-table" if k in t["graded"] else "in-table wide", k not in t["graded"], answer(k, q)) for k, q in t["questions"].items()] + [
            ("Latest release", "release", True, hosted(release, none("No longer online"))),
            ("Last update", "change fact", True, hosted(lambda p: (when(p["github"]["last_push"], refreshed) + (", archived" if p["github"]["archived"] else ""), p["github"]["last_push"]))),
            ("Stars", "fact", True, hosted(number("stars", "star"))),
            ("Downloads", "fact", True, hosted(number("downloads", "download"))),
            ("Joining in", "in-table wide", False, hosted(joining)),
            ("Stage, by its own account", "in-table wide", False, lambda p: (e(p["stage"]) if p["stage"] else none("Not stated"), None))]


def project_row(p, t, facts, most):
    # Explicit roles keep the table a table for screen readers once CSS stacks it.
    name, parent = e(p["name"]), p.get("based_on")
    title = project_name(p)
    if p.get("alternative"):
        title += ' <small data-label="Kind" class="kind">Alternative</small>'
    if parent:
        title += f' <small>Based on <span data-label="Based on">{e(t["names"][parent])}</span></small>'
    if p.get("auto") and not all(x.get("auto") for x in t["projects"]):
        title += ' <small data-label="Entry">Sorted automatically</small>'
    if p.get("note"):
        title += f' <small class="note" data-label="Note">{e(p["note"])}</small>'
    row = (f'<tr role="row"{' class="child"' if parent else ""}{" data-files" if downloadable(p) else ""}><td role="cell" class="pick"><label class="js"><input type="checkbox" value="{e(p["repo"])}" aria-label="Compare {name}"><span>Compare</span></label></td>'
           f'<th role="rowheader" scope="row">{title}</th>')
    for label, classes, _, cell in facts:
        content, key = cell(p)
        bar = f' style="--share:{100 * key / most[label]:.1f}%"' if key and label in most else ""
        row += f'\n<td role="cell"{bar}{f' class="{classes}"' if classes else ""} data-label="{e(label)}"{"" if key is None else f' data-sort="{key}"'}>{content}</td>'
    return row + "</tr>"


def project_name(p):
    return f'<a class="name" href="{e(address(p["repo"]))}">{e(p["name"])}</a>' if p["github"] else f'<span class="name">{e(p["name"])}</span>'


def one_project(p, facts):
    """A page with a single project has nothing to filter, sort or compare: all its facts are shown at once."""
    buttons = (release_link(p) if p["github"]["release"] else "") + source_link(p) if p["github"] else ""
    note = f'<p class="note">{e(p["note"])}</p>' if p.get("note") else ""
    rows = "".join(f"<div><dt>{e(label)}</dt><dd{f' class="fact" data-label="{e(label)}"' if "fact" in classes else ""}>{cell(p)[0]}</dd></div>"
                   for label, classes, _, cell in facts if label != "What it does")
    return f"""<article class="panel one"><div><h2>{project_name(p)}{' <small class="kind">Alternative</small>' if p.get("alternative") else ""}</h2><p>{e(p["summary"])}</p>{note}</div>
<div class="buttons">{buttons}</div>
<dl>{rows}</dl></article>"""


def all_projects(t, facts):
    heads = '<th role="columnheader" scope="col" class="pick"><span class="js">Compare</span></th><th role="columnheader" scope="col">Project</th>'
    heads += "".join(f'<th role="columnheader" scope="col"{f' class="{classes}"' if classes else ""}{" data-plain" if plain else ""} data-label="{e(label)}">{e(label)}</th>' for label, classes, plain, _ in facts)
    # The bars of the table: each count against the largest one on the page.
    most = {label: max([cell(p)[1] or 0 for p in t["projects"]]) for label, _, _, cell in facts if label in ("Stars", "Downloads")}
    bodies = "\n".join('<tbody role="rowgroup">' + "\n".join(project_row(p, t, facts, most) for p in family) + "</tbody>" for family in families(t))
    options = lambda found: "".join(f"<option>{e(x)}</option>" for x in sorted(set(found), key=str.lower))
    stated = [x for p in t["projects"] for x in systems(p)]
    licenses = [x for p in t["projects"] if p["github"] and p["github"]["license"] for x in p["github"]["license"].split(" OR ")]
    check = lambda name, value: f'<label><input type="checkbox" name="{name}" value="{e(value)}"> {e(value)}</label>'
    others = sum(bool(p.get("alternative")) for p in t["projects"])
    kind = lambda value, text, n, on="false": f'<button type="button" value="{value}" aria-pressed="{on}">{text} <small>{n}</small></button>'
    choice = ('<div id="kind" class="views js" role="group" aria-label="Kind">' + kind("", "All", len(t["projects"]), "true")
              + kind("Rebuild", "Rebuilds", len(t["projects"]) - others) + kind("Alternative", "Alternatives", others) + "</div>\n") if mixed(t) else ""
    return f"""<p id="notice" hidden>Some projects in this link were left out: they are not listed here, or the link names more than 4.</p>
<section id="all"><div class="controls"><h2 id="rebuilds" tabindex="-1">{count(len(t["projects"]), "project")}</h2>
<div id="chips" class="chips"></div>
{choice}<button id="filter" type="button" class="pill js" popovertarget="filters">Filter</button>
<form id="filters" class="glass" popover aria-label="Filter">
<label><span>Sort by</span><select name="sort"></select></label>
<label><span>Runs on</span><select name="system"><option value="">Any system</option>{options(stated)}</select></label>
<label><span>License</span><select name="license"><option value="">Any license</option>{options(licenses)}</select></label>
{f'<fieldset><legend>Answers yes to</legend>{"".join(check("yes", q) for q in t["graded"].values())}</fieldset>' if t["graded"] else ""}
<fieldset><legend>Only</legend>{check("downloads", "With downloads")}{check("independent", "Independent")}</fieldset></form>
<nav class="views js" aria-label="View"><a id="as-list" href="./">List</a><a id="as-table" href="?view=table">Table</a></nav></div>
<div class="panel scroll"><table id="list" role="table" aria-labelledby="rebuilds"><thead role="rowgroup"><tr role="row">{heads}</tr></thead>
{bodies}</table></div></section>
<section id="comparison" hidden><div class="controls"><h2 id="compared" tabindex="-1">Comparison</h2>
<label><input type="checkbox" id="only"> Differences only</label><a id="back" class="pill" href="./">All projects</a></div>
<div class="panel"><table id="versus" role="table" aria-labelledby="compared"></table></div></section>
<div id="tray" class="tray glass" role="region" aria-label="Projects to compare" hidden><p id="chosen"></p><button id="clear" type="button">Clear</button><a id="compare" class="get" href="?">Compare</a></div>"""


def feature_table(t):
    """One row per feature, one column per project that was read. site.js first shows the rows that most projects state."""
    if not t["features"]:
        return ""
    criteria, answers = t["features"]["criteria"], t["features"]["answers"]
    read, unread = [p for p in t["projects"] if p["repo"] in answers], [p for p in t["projects"] if p["repo"] not in answers]
    stated = {c["id"]: sum(c["id"] in cells for cells in answers.values()) for c in criteria}
    first = [k for k in sorted(stated, key=stated.get, reverse=True) if stated[k] > 1][:FEATURES]

    def cell(row, column, c, p):
        a = answers[p["repo"]].get(c["id"])
        if not a:
            return f'<td>{none("Not stated")}</td>'
        # A native popover: it opens by mouse, touch and keyboard, also without JavaScript.
        return (f'<td><button type="button" class="open" popovertarget="f{row}-{column}"><span class="{a["value"]}">{WORDS[a["value"]]}</span></button>'
                f'<div id="f{row}-{column}" class="full" popover><q>{e(a["quote"])}</q> <a class="source" href="{e(a["source"])}" aria-label="Source: {e(c["name"])}, {e(p["name"])}">Source</a></div></td>')
    bodies, group = "", None
    for row, c in enumerate(criteria):
        if c["group"] != group:
            group = c["group"]
            bodies += f'{"</tbody>" if bodies else ""}\n<tbody><tr class="group"><th scope="rowgroup" colspan="{len(read) + 1}"><span>{e(group)}</span></th></tr>'
        bodies += (f'\n<tr{"" if c["id"] in first else ' class="rest"'}><th scope="row">{e(c["name"])}</th>'
                   + "".join(cell(row, column, c, p) for column, p in enumerate(read)) + "</tr>")
    kind = lambda p: ' <small class="kind">Alternative</small>' if p.get("alternative") else ""
    heads = "".join(f'<th scope="col" data-repo="{e(p["repo"])}">{project_name(p)}{kind(p)}</th>' for p in read)
    names = "".join(f'<li data-repo="{e(p["repo"])}">{e(p["name"])}</li>' for p in unread)
    more = f'<button id="rest" type="button" class="pill js" aria-controls="grid">Show all {len(criteria)} features</button>' if 0 < len(first) < len(criteria) else ""
    return f"""
<section id="features"><div class="heading"><h2 id="stated">Features</h2><p id="columns" class="fine">{count(len(read), "project")} read{f", {len(unread)} not read" if unread else ""}</p></div>
<p class="fine">{CLAIMS} {SILENCE} Select an answer to see the project’s own words.</p>
<div class="panel box"><table id="grid" aria-labelledby="stated"><thead><tr><td></td>{heads}</tr></thead>{bodies}</tbody></table></div>
{more}
{f'<details id="unread"{" open" if len(unread) < 5 else ""}><summary>{count(len(unread), "project")} not read: features unknown</summary><ul>{names}</ul></details>' if unread else ""}</section>"""


def disclosure(t):
    """Said once per page; entries carry their own mark only when a page mixes both kinds."""
    n, ways = len(t["projects"]), {bool(p.get("auto")) for p in t["projects"]}
    if True not in ways:
        return ""
    text = AUTO if len(ways) > 1 else f"{'This entry was' if n == 1 else 'These entries were'} sorted automatically by an AI model and not reviewed by a person."
    return f'{text} <a href="{e(ADD)}">Correct {"this" if n == 1 else "an"} entry</a>'


def related(t, targets):
    """Software of the same category: the indexed pages first, then the next ones in the alphabet, so that every page is linked from others."""
    same = sorted((x for x in targets if x["kind"] == t["kind"]), key=lambda x: x["name"].lower())
    place = [x["slug"] for x in same].index(t["slug"])
    others = sorted(same[place + 1:] + same[:place], key=lambda x: not indexed(x))[:8]
    links = "".join(f'<li><a href="../{x["slug"]}/">{e(x["name"])}</a> <span>{count(len(x["projects"]), "project")}</span></li>' for x in others)
    return f"""<section><h2>More in {e(t["kind"])}</h2><ul class="panel rows two" role="list">{links}</ul>
<a class="pill" href="{e(category(t))}">All {len(same)} in {e(t["kind"])}</a></section>""" if others else ""


def category(t):
    return "../../?" + urllib.parse.urlencode({"category": t["kind"]})


def target_page(t, targets, refreshed):
    facts, names = columns(t, refreshed), [p["name"] for p in t["projects"]]
    single = len(names) == 1
    body = f"""<nav class="path" aria-label="Breadcrumb"><ol role="list"><li><a href="../../">Software</a></li><li><a href="{e(category(t))}">{e(t["kind"])}</a></li><li aria-current="page">{e(t["name"])}</li></ol></nav>
<h1>{e(phrase(t))}</h1>
<p class="lead">{e(t['what'])} Made by {e(t['vendor'])}.</p>
<p class="fine">{kinds(t)}: {e(some(names))}. {MEANING if any(p.get("alternative") for p in t["projects"]) else ""} {disclosure(t)}</p>
{one_project(t["projects"][0], facts) if single else all_projects(t, facts)}{feature_table(t)}
{wanted("Wanted features", f"Is a feature you need missing in {'this project' if single else 'these projects'}? Suggest it.", t["wishes"], "Suggest a feature")}
{related(t, targets)}"""
    return page(headline(t), outline(t), body, f"targets/{t['slug']}/", 2,
                f'{updated(refreshed)}. {ORIGINS} Project pages read on {long_date(t["checked"])}. This page as <a href="data.json">JSON</a> and <a href="index.md">text</a>.',
                '<link rel="alternate" type="text/markdown" href="index.md">\n<link rel="alternate" type="application/json" href="data.json">\n',
                target_data(t), indexed(t))


def about_page(targets, refreshed):
    projects = distinct(targets)
    lists = dict.fromkeys("/".join(url.split("/")[3:5]) for url in [INDEX, *LISTS])
    credit = "".join(f'<li><a href="https://github.com/{x}">{x}</a></li>' for x in lists)
    body = f"""<article class="prose"><h1>About Rebuild Commons</h1>
<p class="lead">A catalogue of open-source projects that rebuild existing software or offer an alternative to it, grouped by the software they replace.</p>
<p>Many people rebuild the same program without knowing about each other. Here you can see who is already on it, use or join a project before starting another one, and say what is still missing. The catalogue holds {len(targets):,} programs and services, and {count(len(projects), "project")}. It covers applications, command-line tools, services and systems. Games, hardware and code libraries are left out.</p>
<h2 id="kinds">Rebuilds and alternatives</h2>
<p>A rebuild is new code that does the job of one named program, the way that program does it: a rewrite, a clone or a compatible replacement. An alternative can be used instead of that program but has a design of its own. Alternatives carry that word next to their name, and each page can show one kind only. One that says it replaces several programs is on the page of each, and counts once in the totals. {sum(bool(p.get("alternative")) for p in projects):,} projects are alternatives.</p>
<p>An alternative is listed when it names the software it replaces. Many well-known projects never say what they replace: when one does the same job as a widely used program, we make the link ourselves, and its entry says so.</p>
<p>An unofficial application that people use instead of the official one, such as a native client for Microsoft Teams, is listed as an alternative. It still needs the original service, often with an account there, and its entry says so. The service may not allow it: read its terms.</p>
<h2 id="entries">How entries are made</h2>
<p>A script reads the lists credited below and searches GitHub and GitLab for words such as “clean-room”, “reimplementation of”, “drop-in replacement for” and “alternative to”. A project found only by a search needs at least {MIN_STARS} stars. An AI model sets aside what is neither a rebuild nor an alternative. Another one reads the README of each project kept, then writes its name, its one-sentence description and its stage, and names the software it replaces, with its maker and category.</p>
<p>No person reviews these automatic entries, and mistakes happen. Today they are {sum(bool(p.get("auto")) for p in projects):,} of {count(len(projects), "project")}, and every page that shows one says so.</p>
<p>Descriptions, stages and answers about features are what the projects say about themselves. Rebuild Commons does not verify them, scan downloads or judge legality. This includes claims such as “clean-room”.</p>
<p>Stars, downloads, licenses, releases and dates come from GitHub, GitLab and Codeberg. Downloads add up the files of a project’s 100 latest releases on GitHub; the other hosts are not counted. “In 7 days” compares today’s total with the total of 7 days ago, read once a day; it is left out when a total went down. In the list of software, stars and downloads are the totals of the projects. The list starts with the most downloads. These numbers tell how known a project is, not how good it is: nothing here ranks projects by quality.</p>
<h2 id="sources">Lists this catalogue builds on</h2>
<p>These public lists did the first part of the work. Thank you to the people who keep them.</p>
<ul>{credit}</ul>
<h2 id="who">Who runs this site</h2>
<p>The GitHub account <a href="https://github.com/digorpeptra">digorpeptra</a>, which is also the author of <a href="https://github.com/digorpeptra/BIcraft">BIcraft</a>, one of the projects listed here. The site is independent: it is not affiliated with or endorsed by the makers of the software or by the projects it lists.</p>
<h2 id="correct">Correct or remove an entry</h2>
<p>Use the form <a href="{e(ADD)}">Add or correct a project</a> on GitHub. Say what is wrong and link the page that shows it. If the project is yours and you want it removed, say so in the same form.</p>
<p>You can also edit the file of the software in <a href="{REPO}/tree/main/data/targets">data/targets</a> and open a pull request. Both ways need a GitHub account.</p>
<h2 id="privacy">Privacy</h2>
<p>This site is a set of static pages. It sets no cookies, uses no analytics and loads nothing from other sites. If you change the theme, that choice is stored in your browser and is not sent anywhere.</p>
<p>The pages are hosted by GitHub Pages, and GitHub <a href="https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages#data-collection">logs the IP address of visitors</a> for security purposes.</p></article>"""
    title, description = "About Rebuild Commons", "What Rebuild Commons is, how its entries are made, who runs it, how to correct or remove an entry, and privacy."
    url = f"{BASE}/about/"
    return page(title, description, body, "about/", 1, f"{updated(refreshed)}. {ORIGINS}", "",
                [SITE, {"@type": "AboutPage", "@id": url, "url": url, "name": title, "description": description, "isPartOf": {"@id": SITE["@id"]}}])


def feature_lines(t, p):
    """The feature table for one project, as text."""
    if not t["features"]:
        return []
    answers = t["features"]["answers"].get(p["repo"])
    if answers is None:
        return ["- Features: not read, so unknown"]
    criteria = t["features"]["criteria"]
    silent = [c["name"] for c in criteria if c["id"] not in answers]
    return (["- Features, by its own account:"]
            + [f"  - {c['name']}: {a['value']}, “{a['quote']}” (source: {a['source']})" for c in criteria if (a := answers.get(c["id"]))]
            + ([f"  - Not stated: {', '.join(silent)}"] if silent else []))


def markdown(t, refreshed):
    lines = [f"# {headline(t)}", "", f"{t['what']} Made by {t['vendor']}. {tally(t)}", "",
             f"Page to cite: {BASE}/targets/{t['slug']}/", "",
             f"GitHub facts from {refreshed}; project pages read on {t['checked']}. {' '.join(filter(None, [CAVEAT, unreviewed(t)]))}", "", CREDIT, ""]
    if t["features"]:
        lines += [f"Features read on {t['features']['checked']}. {CLAIMS} {SILENCE}", ""]
    for p in t["projects"]:
        g = p["github"]
        lines += [f"## {p['name']}", "", p["summary"], "", f"- Repository: {address(p['repo'])}"]
        lines.append(f"- Kind: {'alternative' if p.get('alternative') else 'rebuild'}")
        if p.get("based_on"):
            lines.append(f"- Based on: {t['names'][p['based_on']]} ({address(p['based_on'])})")
        lines.append(f"- Stage, by its own account: {p['stage'] or 'not stated'}")
        for k, q in t["questions"].items():
            value, text, source = verdict(p["answers"].get(k))
            lines.append(f"- {q}: " + ". ".join(filter(None, [WORDS[value].lower(), text])) + (f" (source: {source})" if source else ""))
        lines += feature_lines(t, p)
        if p.get("auto"):
            lines.append(f"- Entry: sorted automatically on {p['auto']}, not reviewed by a person")
        if p.get("note"):
            lines.append(f"- Note: {p['note']}")
        if g is None:
            lines += ["- No longer online", ""]
            continue
        r = g["release"]
        runs_on = [", ".join(systems(p)), "" if downloadable(p) else "build from source"]
        lines += [f"- Runs on: {'; '.join(filter(None, runs_on)) or 'See release'}",
                  f"- Latest release: {r['tag']}{' (pre-release)' if r['prerelease'] else ''}, {r['published']}, {r['url']}" if r else "- Latest release: none",
                  f"- Last change: {g['last_push']}{' (archived)' if g['archived'] else ''}",
                  f"- Main language, detected by GitHub: {g['language'] or 'unknown'}", f"- License: {g['license'] or 'no license found'}", f"- Stars: {g['stars']}",
                  f"- Open tasks for newcomers: {g['help_wanted']}", ""]
    lines += ["## Most wanted features", ""] + ([f"- {w['title']}: {count(w['votes'], 'vote')}, {w['url']}" for w in t["wishes"]] or ["No request yet."])
    return "\n".join(lines) + "\n"


def index_line(t):
    names = [p["name"] for p in t["projects"]]
    more = f" and {len(names) - 5} more" if len(names) > 5 else ""
    return f"- [{t['name']}]({BASE}/targets/{t['slug']}/index.md): {t['what']} {kinds(t)}: {', '.join(names[:5])}{more}.{' Sorted automatically.' if unreviewed(t) else ''}"


def catalogue_markdown(targets, refreshed):
    """Every software by category, for agents: llms.txt only lists the pages worth reading first."""
    lines = ["# Rebuild Commons: all software by category", "", f"GitHub facts from {refreshed}. {CAVEAT} {AUTO}", "", CREDIT, ""]
    for kind in sorted({t["kind"] for t in targets}):
        lines += [f"## {kind}", ""] + [index_line(t) for t in targets if t["kind"] == kind] + [""]
    return "\n".join(lines)


def search_words(t):
    """The words of the descriptions, each once: the home page only looks whether a word is there."""
    text = " ".join([t["vendor"], t["what"]] + [p["summary"] for p in t["projects"]]).lower()
    return " ".join(sorted({word.strip(".,;:()") for word in text.split()} - {""}))


def write(path, text):
    file = OUT / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, "utf-8", newline="\n")


def main():
    targets, new_wishes, refreshed = load()
    shutil.rmtree(OUT, ignore_errors=True)
    shutil.copytree(ROOT / "assets", OUT / "assets")
    write("index.html", home(targets, new_wishes, refreshed))
    write("search.json", json.dumps({t["slug"]: search_words(t) for t in targets}, ensure_ascii=False))
    write("about/index.html", about_page(targets, refreshed))
    public = [{"url": f"{BASE}/targets/{t['slug']}/", **{k: v for k, v in t.items() if k not in ("names", "graded", "followed", "features")}} for t in targets]
    about = {"refreshed": refreshed, "caveat": CAVEAT, "auto": AUTO_FIELD, "data_license": CREDIT}
    dump = lambda data: json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    for t, clean in zip(targets, public):
        folder = f"targets/{t['slug']}/"
        write(folder + "index.html", target_page(t, targets, refreshed))
        write(folder + "index.md", markdown(t, refreshed))
        write(folder + "data.json", dump({**about, **clean, **({"features": t["features"]} if t["features"] else {})}))
    write("catalog.json", dump({**about, "targets": public, "wanted_software": new_wishes}))
    write("llms.txt", "\n".join([
        "# Rebuild Commons", "", "> Open-source rebuilds of existing software and alternatives to it, grouped by the software they replace.", "",
        CAVEAT, CREDIT, "In JSON, a missing answer or a null value means unknown, not no. `based_on` marks a project derived from another.",
        MEANING + " In JSON, `alternative` is true for the second kind and missing for a rebuild.",
        "A project that replaces several software is on the page of each; `also` names the others, and `placed` those that the project does not name itself. `client` marks an unofficial application that needs the original service.",
        "An answer is true, false, or an object with `value` (yes, partial, no, or info for a description), `text` and `source`.",
        "Where the features of the projects were read, `features` in the page's data.json has the answers: a missing answer is not stated, and a project missing from `answers` was not read.",
        "`platforms` lists the systems stated in a project's documentation and takes precedence over those of its release files.",
        "`stars_7d` and `downloads_7d` are what was gained in 7 days: missing under 7 days of history, null when unknown.",
        "`license` is the SPDX expression the project declares; there, null means that no license was found.",
        AUTO_FIELD, AUTO,
        "Before starting a new rebuild, check the target's page for a project to join.", "", "## Data", "",
        f"- [All {len(targets):,} software by category]({BASE}/catalog.md): look here for a software missing below",
        f"- [Full catalogue as JSON]({BASE}/catalog.json)",
        f"- [Suggest a project or a correction]({ADD})", "", "## Software with several projects, or reviewed by a person", ""]
        + [index_line(t) for t in targets if indexed(t)]) + "\n")
    write("catalog.md", catalogue_markdown(targets, refreshed))
    write("googleb9fb7c05318dfc9b.html", "google-site-verification: googleb9fb7c05318dfc9b.html")  # Search Console: must stay
    urls = [("", max(map(modified, targets))), ("about/", max(map(modified, targets)))] + [(f"targets/{t['slug']}/", modified(t)) for t in targets if indexed(t)]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
          + "".join(f"<url><loc>{BASE}/{path}</loc><lastmod>{day}</lastmod></url>" for path, day in urls) + "</urlset>\n")
    if BASE.count("/") == 2:  # crawlers only read robots.txt at the root of a domain, so not on github.io/<repo>
        write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n")
    print(f"{len(targets)} targets built in {OUT}")


if __name__ == "__main__":
    main()
