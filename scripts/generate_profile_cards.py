#!/usr/bin/env python3
"""Generate self-hosted GitHub profile cards from the GitHub REST API."""
import json
import os
import urllib.request
from collections import Counter
from html import escape

USERNAME = "huzaifamw"
TOKEN = os.environ.get("GITHUB_TOKEN", "")

def api(path):
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

def svg_card(title, rows, width=495, height=190):
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" rx="12" fill="#1a1b27" stroke="#414868"/>',
        '<style>text{font-family:Segoe UI,Arial,sans-serif}.title{fill:#7aa2f7;font-size:19px;font-weight:700}.label{fill:#c0caf5;font-size:13px}.value{fill:#bb9af7;font-size:17px;font-weight:700}.muted{fill:#9aa5ce;font-size:11px}</style>',
        f'<text x="24" y="34" class="title">{escape(title)}</text>',
    ]
    y = 70
    for label, value in rows:
        parts.append(f'<text x="26" y="{y}" class="label">{escape(str(label))}</text>')
        parts.append(f'<text x="{width-26}" y="{y}" text-anchor="end" class="value">{escape(str(value))}</text>')
        y += 29
    parts.append('<text x="24" y="174" class="muted">Updated automatically from GitHub public profile data</text>')
    parts.append('</svg>')
    return "\n".join(parts)

def main():
    user = api(f"/users/{USERNAME}")
    repos = []
    page = 1
    while page <= 5:
        batch = api(f"/users/{USERNAME}/repos?per_page=100&sort=updated&page={page}")
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    stars = sum(repo.get("stargazers_count", 0) for repo in repos)
    forks = sum(repo.get("forks_count", 0) for repo in repos)
    languages = Counter()
    for repo in repos:
        if repo.get("fork"):
            continue
        lang_url = repo.get("languages_url")
        if not lang_url:
            continue
        path = lang_url.replace("https://api.github.com", "")
        try:
            languages.update(api(path))
        except Exception:
            continue

    total_bytes = sum(languages.values()) or 1
    top = languages.most_common(5)
    language_rows = [(name, f"{size / total_bytes * 100:.1f}%") for name, size in top]
    if not language_rows:
        language_rows = [("No public language data yet", "—")]

    os.makedirs("assets", exist_ok=True)
    stats_rows = [
        ("Public repositories", user.get("public_repos", 0)),
        ("Followers", user.get("followers", 0)),
        ("Stars earned", stars),
        ("Forks across repositories", forks),
    ]
    with open("assets/github-stats.svg", "w", encoding="utf-8") as f:
        f.write(svg_card("GitHub Overview", stats_rows))
    with open("assets/top-languages.svg", "w", encoding="utf-8") as f:
        f.write(svg_card("Most Used Languages", language_rows, height=190))

if __name__ == "__main__":
    main()
