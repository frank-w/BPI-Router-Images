#!/usr/bin/env python3

# GH_TOKEN=ghp_1234 python3 generate_page.py

import os
import re
import json
import html
import urllib.request
from pathlib import Path

import yaml #apt install python3-yaml

REPO = "frank-w/BPI-Router-Images"
WORKFLOW = ".github/workflows/debian.yml"
OUTPUT = Path("site/index.html")
MAX_RELEASES = 5

def get_boards():
    # BaseLoader prevents YAML 1.1 from interpreting "on" as True.
    with open(WORKFLOW, encoding="utf-8") as f:
        workflow = yaml.load(f, Loader=yaml.BaseLoader)

    return workflow["on"]["workflow_dispatch"]["inputs"]["target"]["options"]

def get_releases():
    token = os.environ["GH_TOKEN"]
    releases = []
    page = 1

    while True:
        url = (
            f"https://api.github.com/repos/{REPO}/releases"
            f"?per_page=100&page={page}"
        )

        request = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )

        with urllib.request.urlopen(request) as response:
            batch = json.load(response)

        if not batch:
            break

        releases.extend(batch)
        page += 1

    return releases

def matches_board(release, board):
    # Match the complete board name, not just a substring.
    pattern = re.compile(
        rf"(?<![A-Za-z0-9]){re.escape(board)}(?![A-Za-z0-9])",
        re.IGNORECASE,
    )

    return any(
        pattern.search(asset["name"])
        for asset in release.get("assets", [])
    )

def generate_html(boards, releases):
    parts = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="UTF-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>BPI Router Images - Releases</title>",
        """
        <style>
          body {
            font-family: system-ui, sans-serif;
            max-width: 1000px;
            margin: 40px auto;
            padding: 0 20px;
            background: #f5f5f5;
            color: #222;
          }
          section {
            background: white;
            padding: 20px;
            margin-bottom: 20px;
            border-radius: 8px;
          }
          li { margin: 10px 0; }
          a { color: #0969da; }
          .badge { color: #777; font-size: .85em; }
        </style>
        """,
        "</head><body>",
        "<h1>BPI Router Images</h1>",
        "<p>Latest releases per board</p>",
    ]

    for board in boards:
        matching = [
            r for r in releases if matches_board(r, board)
        ]

        matching.sort(
            key=lambda r: r.get("created_at") or "",
            reverse=True,
        )

        parts.append(f"<section><h2>{html.escape(board)}</h2>")

        if not matching:
            parts.append("<p>No releases found.</p>")
        else:
            parts.append("<ol>")

            for release in matching[:MAX_RELEASES]:
                title = html.escape(release["name"] or release["tag_name"])
                url = html.escape(release["html_url"], quote=True)
                date = (release.get("created_at") or "")[:10]

                status = (
                    "Draft" if release["draft"]
                    else "Pre-release" if release["prerelease"]
                    else "Release"
                )

                parts.append(
                    f'<li><a href="{url}">{title}</a> '
                    f'<span class="badge">({status}, {date})</span></li>'
                )

            parts.append("</ol>")

        parts.append("</section>")

    parts.extend(["</body></html>"])

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text("\n".join(parts), encoding="utf-8")

def main():
    boards = get_boards()
    releases = get_releases()

    print(f"Found {len(boards)} boards")
    print(f"Found {len(releases)} releases")

    generate_html(boards, releases)

    print(f"Generated {OUTPUT}")

if __name__ == "__main__":
    main()
