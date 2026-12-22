"""Fetch live GitHub facts for every listed project into data/github.json.

Uses the `gh` CLI, already signed in locally and available in GitHub Actions.
"""
import datetime, json, os, pathlib, re, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE_REPO = os.environ.get("SITE_REPO", "digorpeptra/rebuild-commons")

REPO_FIELDS = """nameWithOwner stargazerCount pushedAt isArchived url
 primaryLanguage{name} licenseInfo{spdxId}
 help:issues(states:OPEN,labels:["good first issue","help wanted"]){totalCount}
 cargo:object(expression:"HEAD:Cargo.toml"){... on Blob{text}}
 contributing:object(expression:"HEAD:CONTRIBUTING.md"){id}
 releases(first:1,orderBy:{field:CREATED_AT,direction:DESC}){nodes{
  tagName isPrerelease publishedAt url releaseAssets(first:100){nodes{name}}}}"""

PLATFORMS = {
    "Windows": r"windows|win(32|64)|\.msi$|\.exe$",
    "macOS": r"macos|darwin|\.dmg$",
    "Linux": r"linux|\.appimage$|\.deb$|\.rpm$|\.flatpak$",
    "FreeBSD": r"freebsd",
    "Android": r"android|\.apk$",
}


def graphql(query):
    run = subprocess.run(["gh", "api", "graphql", "-f", f"query={query}"],
                         capture_output=True, text=True, encoding="utf-8")
    try:
        data = json.loads(run.stdout)["data"]
    except (ValueError, KeyError, TypeError):
        raise SystemExit(f"GitHub query failed: {run.stderr.strip()}")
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


def main():
    repos = sorted({p["repo"] for f in (ROOT / "data/targets").glob("*.json")
                    for p in json.loads(f.read_text("utf-8"))["projects"]}, key=str.lower)
    result = {}
    for start in range(0, len(repos), 40):
        batch = repos[start:start + 40]
        parts = []
        for i, repo in enumerate(batch):
            owner, name = repo.split("/")
            parts.append(f"r{i}:repository(owner:{json.dumps(owner)},name:{json.dumps(name)}){{{REPO_FIELDS}}}")
        data = graphql("query{" + " ".join(parts) + "}")
        for i, repo in enumerate(batch):
            result[repo] = facts(data[f"r{i}"])
    out = {"refreshed": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
           "repos": result, "wishes": wishes()}
    (ROOT / "data/github.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", "utf-8", newline="\n")
    print(f"{len(result)} projects refreshed, {len(out['wishes'])} wishes")


if __name__ == "__main__":
    main()
