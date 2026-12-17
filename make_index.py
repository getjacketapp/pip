#!/usr/bin/env python3
"""Write a pip index (PEP 503 "simple" pages) listing the wheels attached to our repositories' GitHub Releases.

    python3 make_index.py out/          # writes out/simple/index.html and out/simple/<package>/index.html

Each link points at the release asset on GitHub with its sha256, so pip checks what it downloads. Repositories
are listed in repos.txt. GITHUB_TOKEN, if set, is used for the API (higher rate limit)."""
import html, json, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))


def api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def releases(repo):
    page = 1
    while True:
        rs = api(f"https://api.github.com/repos/{repo}/releases?per_page=100&page={page}")
        if not rs: return
        yield from (r for r in rs if not r["draft"])
        page += 1


def normalize(name):   # PEP 503
    return re.sub(r"[-_.]+", "-", name).lower()


def main(out):
    repos = [l.strip() for l in open(os.path.join(HERE, "repos.txt")) if l.strip() and not l.startswith("#")]
    pkgs = {}
    for repo in repos:
        for rel in releases(repo):
            for a in rel["assets"]:
                if not a["name"].endswith(".whl"): continue
                sha = (a.get("digest") or "").removeprefix("sha256:")
                url = a["browser_download_url"] + (f"#sha256={sha}" if sha else "")
                pkgs.setdefault(normalize(a["name"].split("-")[0]), []).append((a["name"], url))
    os.makedirs(f"{out}/simple", exist_ok=True)
    page = lambda title, links: ("<!DOCTYPE html>\n<html><head><meta name=\"pypi:repository-version\" content=\"1.0\">"
        f"<title>{html.escape(title)}</title></head><body>\n" + "".join(links) + "</body></html>\n")
    with open(f"{out}/simple/index.html", "w") as f:
        f.write(page("Simple index", [f'<a href="{p}/">{p}</a><br>\n' for p in sorted(pkgs)]))
    for p, files in pkgs.items():
        os.makedirs(f"{out}/simple/{p}", exist_ok=True)
        with open(f"{out}/simple/{p}/index.html", "w") as f:
            f.write(page(f"Links for {p}", [f'<a href="{html.escape(u)}">{html.escape(n)}</a><br>\n'
                                            for n, u in sorted(files)]))
    print(f"{len(pkgs)} packages, {sum(len(v) for v in pkgs.values())} files")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "out")
