"""Fetch live facts for every listed project into data/github.json, and add their stars and downloads to data/history.csv.

A project is `owner/name` on GitHub, or starts with its host: `gitlab.com/owner/name`, `codeberg.org/owner/name`.
Uses the `gh` CLI, already signed in locally and available in GitHub Actions, and the public GitLab and Codeberg APIs.
"""
import concurrent.futures, csv, datetime, json, os, pathlib, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE_REPO = os.environ.get("SITE_REPO", "digorpeptra/rebuild-commons")
TODAY = datetime.datetime.now(datetime.timezone.utc).date().isoformat()

REPO_FIELDS = """nameWithOwner stargazerCount forkCount pushedAt isArchived url
 primaryLanguage{name} licenseInfo{spdxId}
 help:issues(states:OPEN,labels:["good first issue","help wanted"]){totalCount}
 cargo:object(expression:"HEAD:Cargo.toml"){... on Blob{text}}
 contributing:object(expression:"HEAD:CONTRIBUTING.md"){id}
 releases(first:1,orderBy:{field:CREATED_AT,direction:DESC}){totalCount nodes{
  tagName isPrerelease publishedAt url releaseAssets(first:100){nodes{name}}}}"""

# Checksums, signatures and update manifests: fetched by programs, so they are not counted as downloads.
SIDE_FILES = r"\.(ya?ml|json|txt|sha\d*|sha\d+sums?|md5|sig|asc|minisig|blockmap|pem|sbom|spdx|zsync)$|checksums|sha\d+sums"

PLATFORMS = {
    "Windows": r"windows|win(32|64)|\.msi$|\.exe$",
    "macOS": r"macos|darwin|\.dmg$",
    "Linux": r"linux|\.appimage$|\.deb$|\.rpm$|\.flatpak$",
    "FreeBSD": r"freebsd",
    "Android": r"android|\.apk$",
}


class TooLarge(Exception):
    """GitHub cut the answer short: what is left would look complete but is not."""


def graphql(query):
    for pause in (5, 20, None):  # GitHub sometimes fails for a moment
        run = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}"],
                             capture_output=True, text=True, encoding="utf-8")
        try:
            answer = json.loads(run.stdout)
            data = answer["data"]
            break
        except (ValueError, KeyError, TypeError):
            if pause is None:
                raise SystemExit(f"GitHub query failed: {run.stderr.strip()}")
            time.sleep(pause)
    if any(x.get("type") == "RESOURCE_LIMITS_EXCEEDED" for x in answer.get("errors", [])):
        raise TooLarge(query[:200])
    # A deleted repository gives a null entry plus a NOT_FOUND error: keep the rest.
    if not data or not any(data.values()):
        raise SystemExit(f"GitHub returned no data: {run.stderr.strip()}")
    return data


def license_of(node):
    """The license the project declares; GitHub reports only one file of a dual license."""
    cargo = (node["cargo"] or {}).get("text") or ""
    declared = re.search(r'^license\s*=\s*"([^"]+)"', cargo, re.M)
    if declared:
        return declared[1].replace("/", " OR ")
    detected = (node["licenseInfo"] or {}).get("spdxId")
    return None if detected == "NOASSERTION" else detected


def facts(node):
    if node is None:
        return None
    release = next(iter(node["releases"]["nodes"]), None)
    if release:
        assets = [a["name"] for a in release["releaseAssets"]["nodes"]]
        release = {
            "tag": release["tagName"],
            "prerelease": release["isPrerelease"],
            "published": (release["publishedAt"] or "")[:10],
            "url": release["url"],
            "platforms": [p for p, rx in PLATFORMS.items()
                          if any(re.search(rx, a, re.I) for a in assets)],
            "has_files": bool(assets),
        }
    return {
        "url": node["url"],
        "stars": node["stargazerCount"],
        "forks": node["forkCount"],
        "downloads": None,
        "last_push": node["pushedAt"][:10],
        "archived": node["isArchived"],
        "language": (node["primaryLanguage"] or {}).get("name"),
        "license": license_of(node),
        "help_wanted": node["help"]["totalCount"],
        "contributing_guide": bool(node["contributing"]),
        "release": release,
    }


def wishes():
    """Open issues labelled `wish` that a maintainer accepted by adding a target label."""
    run = subprocess.run(["gh", "api", "--paginate", f"repos/{SITE_REPO}/issues?labels=wish&state=open&per_page=100"],
                         capture_output=True, text=True, encoding="utf-8")
    if run.returncode:
        if "404" in run.stderr:  # repository not published yet
            return []
        raise SystemExit(f"Could not read votes: {run.stderr.strip()}")
    found = []
    for issue in json.loads(run.stdout):
        labels = [label["name"] for label in issue["labels"]]
        target = next((l[7:] for l in labels if l.startswith("target:")), None)
        if "pull_request" not in issue and (target or "new-target" in labels):
            found.append({"title": issue["title"], "url": issue["html_url"],
                          "votes": issue["reactions"]["+1"], "target": target})
    return sorted(found, key=lambda w: -w["votes"])


FEW = 30  # releases: up to there, many projects are read in one query. GitHub Actions allows 1,000 single reads an hour

SPARE = 50  # single reads left for the other jobs of the same hour


def total(files):
    """Downloads of (name, count) pairs, or None without files."""
    counts = [n for name, n in files if not re.search(SIDE_FILES, name, re.I)]
    return sum(counts) if counts else None


def few_downloads(batch):
    """Downloads of projects with few releases. One with a very large release is left out, to be read on its own."""
    fields = f"releases(first:{FEW}){{nodes{{releaseAssets(first:100){{totalCount nodes{{name downloadCount}}}}}}}}"
    parts = [f"r{i}:repository(owner:{json.dumps(r.split('/')[0])},name:{json.dumps(r.split('/')[1])}){{{fields}}}" for i, r in enumerate(batch)]
    try:
        data = graphql("query{" + " ".join(parts) + "}")
    except TooLarge:
        return few_downloads(batch[::2]) | few_downloads(batch[1::2]) if len(batch) > 1 else {}
    found = {}
    for i, repo in enumerate(batch):
        assets = [r["releaseAssets"] for r in data[f"r{i}"]["releases"]["nodes"]] if data[f"r{i}"] else None
        if assets is not None and all(a["totalCount"] <= 100 for a in assets):
            found[repo] = total((x["name"], x["downloadCount"]) for a in assets for x in a["nodes"])
    return found


def downloads(repo):
    """Downloads of the files of the 100 latest releases, or None without files."""
    def read(size, page):
        run = subprocess.run(["gh", "api", f"repos/{repo}/releases?per_page={size}&page={page}"], capture_output=True, text=True, encoding="utf-8")
        if run.returncode:
            raise SystemExit(f"Could not read the releases of {repo}: {run.stderr.strip()}")
        return json.loads(run.stdout)
    try:
        releases = read(100, 1)
    except SystemExit:  # GitHub gives up on thousands of files at once (sagemath/sage)
        releases = [r for page in (1, 2, 3, 4) for r in read(25, page)]
    return total((a["name"], a["download_count"]) for r in releases for a in r["assets"])


def in_turns(repos):
    """Give the projects to read one by one in groups that fit the hourly limit, and wait for the next hour between them."""
    while repos:
        run = subprocess.run(["gh", "api", "rate_limit", "--jq", ".resources.core"], capture_output=True, text=True, encoding="utf-8")
        if run.returncode:
            raise SystemExit(f"Could not read the hourly limit: {run.stderr.strip()}")
        limit = json.loads(run.stdout)
        room = max(0, limit["remaining"] - SPARE)
        if room:
            yield repos[:room]
            repos = repos[room:]
        if repos:
            pause = max(0, limit["reset"] - time.time()) + 10
            print(f"{len(repos)} projects left to read one by one: waiting {pause / 60:.0f} minutes for the hourly limit", flush=True)
            time.sleep(pause)


def read_today():
    """Downloads by project when the daily run has already read them today: publishing again then costs few single reads."""
    path = ROOT / "data/history.csv"
    if os.environ.get("GITHUB_EVENT_NAME") != "push" or not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as lines:
        rows = list(csv.DictReader(lines))
    if max((row["date"] for row in rows), default="") != TODAY:
        return {}
    return {row["repo"]: int(row["downloads"]) for row in rows if row["downloads"]}  # only changes are written: the last line holds


def record(repos):
    """Add a line per project to the history when a number changed, at most once a day: hosts only give totals.

    A number read earlier (`read`) is not today's, so it is left out. The site's workflow keeps the file on the `history` branch.
    """
    path = ROOT / "data/history.csv"
    last = {}
    if path.exists():
        with path.open(encoding="utf-8", newline="") as lines:
            last = {row["repo"]: row for row in csv.DictReader(lines)}
    else:
        path.write_text("date,repo,stars,downloads\n", "utf-8", newline="\n")
    with path.open("a", encoding="utf-8", newline="") as lines:
        out = csv.writer(lines, lineterminator="\n")
        for repo, x in repos.items():
            old = last.get(repo)
            now = x and [str(x["stars"]), "" if x["downloads"] is None else str(x["downloads"])]
            if now and x.get("read", TODAY) == TODAY and (not old or old["date"] < TODAY and now != [old["stars"], old["downloads"]]):
                out.writerow([TODAY, repo, *now])


def api(url):
    """A public API answer, or None when the project or page does not exist."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "rebuild-commons"}), timeout=30) as reply:
            return json.load(reply)
    except urllib.error.HTTPError as error:
        if error.code in (403, 404):
            return None
        raise


def elsewhere(repo):
    """The same facts for a project hosted on GitLab or Codeberg."""
    host, path = repo.split("/", 1)
    gitlab = host == "gitlab.com"
    root = f"https://gitlab.com/api/v4/projects/{urllib.parse.quote(path, safe='')}" if gitlab else f"https://codeberg.org/api/v1/repos/{path}"
    node = api(root + ("?license=true" if gitlab else ""))
    if node is None:
        return None
    release = next(iter(api(root + ("/releases?per_page=1" if gitlab else "/releases?limit=1")) or []), None)
    if release:
        assets = [a["name"] for a in (release["assets"]["links"] if gitlab else release["assets"])]
        release = {"tag": release["tag_name"], "prerelease": bool(release.get("prerelease") or release.get("upcoming_release")),
                   "published": (release["released_at"] if gitlab else release["published_at"] or "")[:10],
                   "url": release["_links"]["self"] if gitlab else release["html_url"],
                   "platforms": [p for p, rx in PLATFORMS.items() if any(re.search(rx, a, re.I) for a in assets)], "has_files": bool(assets)}
    declared = (node.get("license") or {}).get("key", "").upper() if gitlab else " OR ".join(node.get("licenses") or [])
    return {"url": node["web_url"] if gitlab else node["html_url"], "stars": node["star_count" if gitlab else "stars_count"],
            "forks": node["forks_count"], "downloads": None,
            "last_push": node["last_activity_at" if gitlab else "updated_at"][:10], "archived": bool(node.get("archived")),
            "language": node.get("language") or None, "license": None if declared in ("", "OTHER") else declared,
            "help_wanted": 0, "contributing_guide": False, "release": release, "read": TODAY}


def main():
    repos = sorted({p["repo"] for f in (ROOT / "data/targets").glob("*.json")
                    for p in json.loads(f.read_text("utf-8"))["projects"]}, key=str.lower)
    result = {}
    hosted = [r for r in repos if r.count("/") > 1]
    before = json.loads((ROOT / "data/github.json").read_text("utf-8"))
    previous = before["repos"]
    # GitLab allows about ten anonymous reads an hour: the ones never read come first, then the oldest, until it says stop.
    for repo in sorted(hosted, key=lambda r: (previous.get(r) or {}).get("read", "")):
        try:
            result[repo] = elsewhere(repo)
        except OSError as error:
            print(f"{repo}: {error}; the others wait for a later run")
            break
    result.update({r: previous[r] for r in hosted if r not in result and r in previous})
    github = [r for r in repos if r.count("/") == 1]
    few, asked = [], wishes()  # before the single reads, which can use up the hourly limit

    def read(batch):
        parts = []
        for i, repo in enumerate(batch):
            owner, name = repo.split("/")
            parts.append(f"r{i}:repository(owner:{json.dumps(owner)},name:{json.dumps(name)}){{{REPO_FIELDS}}}")
        try:
            data = graphql("query{" + " ".join(parts) + "}")
        except TooLarge:
            if len(batch) == 1:
                raise
            return read(batch[::2]) | read(batch[1::2])
        few.extend(repo for i, repo in enumerate(batch) if data[f"r{i}"] and 0 < data[f"r{i}"]["releases"]["totalCount"] <= FEW)
        return {repo: facts(data[f"r{i}"]) for i, repo in enumerate(batch)}

    with concurrent.futures.ThreadPoolExecutor(6) as pool:
        for found in pool.map(read, [github[i:i + 25] for i in range(0, len(github), 25)]):
            result.update(found)
        counted = {}
        for found in pool.map(few_downloads, [few[i:i + 5] for i in range(0, len(few), 5)]):
            counted.update(found)
        released = [r for r in github if result[r] and result[r]["release"] and r not in counted]
        known = read_today()
        counted.update({r: known[r] for r in released if r in known})
        released = [r for r in released if r not in counted]

        def count(repo):
            try:
                return downloads(repo)
            except SystemExit as error:  # one project must not stop the others: its last known number stays
                print(error, file=sys.stderr)
                old = previous.get(repo) or {}
                result[repo]["read"] = old.get("read", before["refreshed"])
                return old.get("downloads")
        for group in in_turns(released):
            counted.update(zip(group, pool.map(count, group)))
        for repo, n in counted.items():
            result[repo]["downloads"] = n
    out = {"refreshed": TODAY,
           "repos": dict(sorted(result.items(), key=lambda x: x[0].lower())), "wishes": asked}
    (ROOT / "data/github.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", "utf-8", newline="\n")
    record(out["repos"])
    print(f"{len(result)} projects refreshed ({len(released)} read one by one), {len(out['wishes'])} wishes")


if __name__ == "__main__":
    main()
