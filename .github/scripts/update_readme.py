import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

AUTHOR = "DimitriChrysafis"
REPOS = [
    ("Unsloth", "unslothai/unsloth", "assets/unsloth.png"),
    ("MLX&nbsp;Audio", "Neywa-Labs/mlx-audio", "assets/mlx-audio.png"),
    ("audio.cpp", "0xShug0/audio.cpp", "assets/audio-cpp.svg"),
    ("agentmemory", "rohitg00/agentmemory", "assets/agentmemory.svg"),
]

START = "<!-- oss:start -->"
END = "<!-- oss:end -->"


def api_get(url: str, token: str | None) -> dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "profile-readme-refresh",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fmt_stars(count: int) -> str:
    if count < 1000:
        return str(count)
    return f"{count / 1000:.1f}k"


def main() -> int:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    readme_path = Path("README.md")
    text = readme_path.read_text(encoding="utf-8")

    pattern = re.compile(rf"{re.escape(START)}.*?{re.escape(END)}", re.DOTALL)
    if not pattern.search(text):
        print(f"Missing {START} ... {END} markers in README.md", file=sys.stderr)
        return 1

    private = int(os.environ["PRIVATE_MERGES"])
    q = urllib.parse.quote(f"is:public is:pr is:merged author:{AUTHOR}")
    public = api_get(f"https://api.github.com/search/issues?q={q}&per_page=1", token)
    if public["incomplete_results"] or private < 0:
        raise ValueError("Invalid merged PR counts")
    total = public["total_count"] + private
    counts = {}
    total_prs = 0
    items = []
    for label, repo, icon in REPOS:
        q = urllib.parse.quote(f"repo:{repo} is:pr is:merged author:{AUTHOR}")
        search = api_get(f"https://api.github.com/search/issues?q={q}&per_page=1", token)
        if search.get("incomplete_results"):
            print(f"Incomplete search result for {repo}", file=sys.stderr)
            return 1
        prs = int(search["total_count"])
        info = api_get(f"https://api.github.com/repos/{repo}", token)
        stars = int(info["stargazers_count"])
        counts[repo] = prs
        total_prs += prs
        pr_url = f"https://github.com/{repo}/pulls?q=is%3Apr+is%3Amerged+author%3A{AUTHOR}"
        items.append(
            f'<a href="{pr_url}">'
            f'<img src="{icon}" width="16" height="16" align="absmiddle" alt="">&nbsp;{label}</a>'
            f"&nbsp;<sub>{prs}&nbsp;&#9733;&nbsp;{fmt_stars(stars)}</sub>"
        )
        print(f"{repo}: {prs} PRs, {stars} stars ({fmt_stars(stars)})")

    plural = "request" if total_prs == 1 else "requests"
    row = "&nbsp;&nbsp;&nbsp; ".join(items)
    block = f"{START}\n{total_prs} merged pull {plural} across these four projects.\n\n{row}\n{END}"

    snapshot = Path(".github/contributions.json")
    if snapshot.exists():
        old = json.loads(snapshot.read_text())
        if total < old["total"] or any(n < old["projects"][repo] for repo, n in counts.items()):
            raise ValueError("Counts decreased, check search results and repository visibility")
    if total_prs > public["total_count"]:
        raise ValueError("Inconsistent GitHub search results")
    updated, matches = re.subn(r"(?m)^\d+ merged pull requests across all repositories\.$",
                               f"{total} merged pull requests across all repositories.", text)
    if matches != 1:
        raise ValueError("Expected one overall total in README.md")
    updated = pattern.sub(block, updated, count=1)
    snapshot.write_text(json.dumps({"total": total, "projects": counts}, indent=2) + "\n")
    if updated != text:
        readme_path.write_text(updated, encoding="utf-8")
        print("README.md updated.")
    else:
        print("README.md already up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
