#!/usr/bin/env python3
"""Generate lightweight SVG profile cards from the GitHub public REST API."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

USERNAME = os.getenv("GITHUB_USERNAME", "la9lou9")
TOKEN = os.getenv("GITHUB_TOKEN")
OUT = Path("assets")
OUT.mkdir(exist_ok=True)

def api(path: str):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "github-profile-readme-generator",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(f"https://api.github.com{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)

def svg_card(title: str, rows: list[tuple[str, str]], filename: str):
    width, height = 900, max(150, 78 + len(rows) * 34)
    content = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" rx="14" fill="#0A0A0A" stroke="#343434"/>',
        f'<text x="28" y="38" fill="#FFC300" font-family="Arial,sans-serif" font-size="18" font-weight="700">{escape(title.upper())}</text>',
    ]
    y = 78
    for label, value in rows:
        content.append(f'<text x="30" y="{y}" fill="#F6F2E7" font-family="Arial,sans-serif" font-size="15">{escape(label)}</text>')
        content.append(f'<text x="870" y="{y}" text-anchor="end" fill="#FFC300" font-family="Arial,sans-serif" font-size="15" font-weight="700">{escape(value)}</text>')
        y += 34
    content.append("</svg>")
    (OUT / filename).write_text("\\n".join(content), encoding="utf-8")

def main():
    user = api(f"/users/{USERNAME}")
    repos = api(f"/users/{USERNAME}/repos?per_page=100&sort=updated")
    repos = [r for r in repos if not r.get("fork") and not r.get("archived")]
    stars = sum(r.get("stargazers_count", 0) for r in repos)
    forks = sum(r.get("forks_count", 0) for r in repos)

    languages: dict[str, int] = {}
    # Limit calls to the 20 most recently updated original, non-archived repositories.
    for repo in repos[:20]:
        lang_url = repo.get("languages_url")
        if not lang_url:
            continue
        req = urllib.request.Request(
            lang_url,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "github-profile-readme-generator",
                **({"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}),
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                data = json.load(response)
            for language, amount in data.items():
                languages[language] = languages.get(language, 0) + amount
        except (urllib.error.URLError, TimeoutError):
            continue

    svg_card("GitHub overview", [
        ("Public repositories (excluding forks)", str(user.get("public_repos", 0))),
        ("Followers", str(user.get("followers", 0))),
        ("Stars across original public repositories", str(stars)),
        ("Forks across original public repositories", str(forks)),
    ], "github-stats.svg")

    top = sorted(languages.items(), key=lambda item: item[1], reverse=True)[:7]
    if top:
        total = sum(value for _, value in top) or 1
        rows = [(name, f"{value / total * 100:.1f}%") for name, value in top]
    else:
        rows = [("No public language data available yet", "—")]
    svg_card("Top languages · latest 20 updated repositories", rows, "top-languages.svg")

if __name__ == "__main__":
    main()
