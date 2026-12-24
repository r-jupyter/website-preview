"""Builds the open pull requests of r-jupyter's website into _site/.

python3 build.py check   says if the published previews are out of date
python3 build.py build   builds them all
"""

import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

WEBSITE = "r-jupyter/r-jupyter.github.io"
BASE = "/website-preview"
URL = "https://r-jupyter.github.io" + BASE
SITE = Path("_site")
WORK = Path("_work")


def get(url):
    headers = {"User-Agent": "website-preview", "Cache-Control": "no-cache"}
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers)) as r:
        return json.load(r)


def pull_requests():
    """The open pull requests, except from forks: their content would be
    published under r-jupyter's address without anyone having looked at it."""
    pulls = get(f"https://api.github.com/repos/{WEBSITE}/pulls?state=open&per_page=100")
    return [
        {"number": p["number"], "title": p["title"], "sha": p["head"]["sha"]}
        for p in sorted(pulls, key=lambda p: -p["number"])
        if (p["head"]["repo"] or {}).get("full_name") == WEBSITE
    ]


def check():
    wanted = [[p["number"], p["title"], p["sha"]] for p in pull_requests()]
    try:
        state = get(f"{URL}/state.json?run={os.environ.get('GITHUB_RUN_ID', '')}")
        published = [[p["number"], p["title"], p["sha"]] for p in state]
    except urllib.error.HTTPError:
        published = None
    stale = wanted != published
    print("out of date" if stale else "up to date")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"stale={str(stale).lower()}\n")


def run(*args, cwd=None):
    subprocess.run([str(a) for a in args], cwd=cwd, check=True)


def adapt(site, pull):
    """Moves a site built for the root of the domain to its own folder, and
    marks its pages as drafts, which search engines should not list."""
    base = f"{BASE}/pr-{pull['number']}"
    link = f"https://github.com/{WEBSITE}/pull/{pull['number']}"
    banner = (
        '<a href="%s" style="position:fixed;bottom:0.75rem;left:0.75rem;z-index:2000;'
        "padding:0.35rem 0.8rem;border-radius:1rem;background:#b3261e;color:#fff;"
        'font:600 0.8rem system-ui,sans-serif;text-decoration:none">'
        "Draft, not published: #%d</a>" % (link, pull["number"])
    )
    for page in site.rglob("*.html"):
        s = page.read_text()
        s = re.sub(r'\b(href|src)="/(?!/)', rf'\1="{base}/', s)
        s = s.replace("<head>", '<head>\n<meta name="robots" content="noindex">', 1)
        s = s.replace("</body>", banner + "\n</body>", 1)
        page.write_text(s)
    for css in site.rglob("*.css"):
        s = css.read_text()
        css.write_text(re.sub(r"""url\((["']?)/(?!/)""", rf"url(\1{base}/", s))
    for name in ("sitemap.xml", "robots.txt"):
        (site / name).unlink(missing_ok=True)


def index(pulls):
    items = "\n".join(
        f'<li><a href="pr-{p["number"]}/">{html.escape(p["title"])}</a> '
        f'(<a href="https://github.com/{WEBSITE}/pull/{p["number"]}">#{p["number"]}</a>, '
        f"{p['sha'][:7]}){'' if p['built'] else ': this version does not build'}</li>"
        for p in pulls
    )
    template = Path("index.html").read_text()
    empty = "<li>No open pull request at the moment.</li>"
    (SITE / "index.html").write_text(template.replace("<!-- previews -->", items or empty))


def build():
    pulls = pull_requests()
    shutil.rmtree(SITE, ignore_errors=True)
    shutil.rmtree(WORK, ignore_errors=True)
    SITE.mkdir()
    run("git", "clone", "--quiet", f"https://github.com/{WEBSITE}", WORK)
    for pull in pulls:
        print(f"#{pull['number']} at {pull['sha'][:7]}", flush=True)
        try:
            run("git", "fetch", "--quiet", "origin", pull["sha"], cwd=WORK)
            run("git", "checkout", "--quiet", "--force", pull["sha"], cwd=WORK)
            run("git", "clean", "-fdxq", cwd=WORK)
            run("quarto", "render", cwd=WORK)
            target = SITE / f"pr-{pull['number']}"
            shutil.copytree(WORK / "_site", target)
            adapt(target, pull)
            pull["built"] = True
        except subprocess.CalledProcessError as e:
            print(f"::error::#{pull['number']} does not build: {e}")
            pull["built"] = False
    index(pulls)
    (SITE / "state.json").write_text(json.dumps(pulls, indent=1) + "\n")


if __name__ == "__main__":
    {"check": check, "build": build}[sys.argv[1]]()
