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

    updated = pattern.sub(block, text, count=1)
    if updated != text:
        readme_path.write_text(updated, encoding="utf-8")
        print("README.md updated.")
    else:
        print("README.md already up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
