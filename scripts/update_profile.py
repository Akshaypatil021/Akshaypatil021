#!/usr/bin/env python3
"""
Auto-updates Seal Ink Monograph SVGs (hero.svg & space-shooter.svg)
using the live GitHub GraphQL API. Uses only Python stdlib.
"""

import json
import os
import re
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

USERNAME = os.environ.get("GITHUB_USERNAME", "Akshaypatil021")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

GRAPHQL_URL = "https://api.github.com/graphql"

QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    followers {
      totalCount
    }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, orderBy: {field: STARGAZERS, direction: DESC}) {
      totalCount
      nodes {
        name
        stargazerCount
        forkCount
        primaryLanguage {
          name
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            weekday
            date
          }
        }
      }
    }
  }
}
"""

LEVEL_COLORS = [
    "#25211D",  # 0
    "#4A433B",  # 1
    "#7A6F63",  # 2
    "#B7AC9F",  # 3
    "#F3EDE2",  # 4
]


def fetch_github_data() -> dict:
    if not TOKEN:
        raise RuntimeError("GITHUB_TOKEN environment variable is required.")
    payload = json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "seal-ink-monograph-updater",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GitHub GraphQL error: {data['errors']}")
    return data["data"]["user"]


def count_to_level(count: int) -> int:
    if count <= 0:
        return 0
    if count == 1:
        return 1
    if count <= 3:
        return 2
    if count <= 6:
        return 3
    return 4


def update_hero(user: dict) -> None:
    hero_path = ASSETS / "hero.svg"
    if not hero_path.exists():
        return

    public_repos = user["repositories"]["totalCount"]
    nodes = user["repositories"]["nodes"]
    total_stars = sum(repo.get("stargazerCount", 0) for repo in nodes)

    # Top 3 primary languages
    langs = []
    for repo in nodes:
        lang = (repo.get("primaryLanguage") or {}).get("name")
        if lang and lang not in langs:
            langs.append(lang)
        if len(langs) == 3:
            break
    lang_summary = " · ".join(langs) if langs else "TypeScript · Python"

    svg = hero_path.read_text(encoding="utf-8")

    # Update PUBLIC REPOS value & subtitle
    svg = re.sub(
        r'(<text x="30" y="294"[^>]*>)[^<]*(</text>)',
        rf"\g<1>{public_repos}\g<2>",
        svg,
        count=1,
    )
    svg = re.sub(
        r'(<text x="30" y="312"[^>]*>)[^<]*(</text>)',
        rf"\g<1>{escape(lang_summary)}\g<2>",
        svg,
        count=1,
    )

    # Update TOTAL STARS value
    svg = re.sub(
        r'(<text x="250" y="294"[^>]*>)[^<]*(</text>)',
        rf"\g<1>{total_stars}\g<2>",
        svg,
        count=1,
    )

    hero_path.write_text(svg, encoding="utf-8")
    print(f"Updated hero.svg -> repos={public_repos}, stars={total_stars}, langs={lang_summary}")


def render_space_shooter(user: dict) -> None:
    cal = user["contributionsCollection"]["contributionCalendar"]
    total_contribs = cal["totalContributions"]
    weeks = cal["weeks"][-48:]  # Fit 48 columns cleanly

    rects = []
    active_targets = 0
    for col_idx, week in enumerate(weeks):
        x = col_idx * 16
        for day in week["contributionDays"]:
            row_idx = day["weekday"]  # 0 = Sun .. 6 = Sat
            y = row_idx * 14
            count = day["contributionCount"]
            if count > 0:
                active_targets += 1
            color = LEVEL_COLORS[count_to_level(count)]
            rects.append(f'<rect x="{x}" y="{y}" width="12" height="11" rx="2" fill="{color}"/>')

    grid_svg = "\n    ".join(rects)
    handle_lower = escape(USERNAME.lower())

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="260" viewBox="0 0 900 260" role="img" aria-label="Space Shooter Contribution Activity - Ink and Seal">
  <defs>
    <linearGradient id="ssBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#191613"/>
      <stop offset="100%" stop-color="#12100E"/>
    </linearGradient>
    <style>
      @keyframes shipGlide {{
        0%   {{ transform: translateX(-180px); }}
        50%  {{ transform: translateX(180px); }}
        100% {{ transform: translateX(-180px); }}
      }}
      @keyframes laserFire {{
        0%   {{ transform: translateY(0px); opacity: 1; }}
        75%  {{ transform: translateY(-96px); opacity: 0.9; }}
        100% {{ transform: translateY(-112px); opacity: 0; }}
      }}
      .ship {{
        animation: shipGlide 9s ease-in-out infinite;
      }}
      .laser {{
        animation: laserFire 1.5s linear infinite;
      }}
    </style>
  </defs>

  <!-- Outer Card -->
  <rect x="2" y="2" width="896" height="256" rx="12" fill="url(#ssBg)" stroke="#3A322B" stroke-width="1.4"/>
  <rect x="10" y="10" width="880" height="240" rx="8" fill="none" stroke="#2B2520" stroke-width="1"/>

  <!-- Vermilion Fretwork Corners -->
  <path d="M12 30 L12 12 L30 12" fill="none" stroke="#DF5E4F" stroke-width="2" stroke-linecap="square"/>
  <path d="M870 12 L888 12 L888 30" fill="none" stroke="#DF5E4F" stroke-width="2" stroke-linecap="square"/>
  <path d="M12 230 L12 248 L30 248" fill="none" stroke="#DF5E4F" stroke-width="2" stroke-linecap="square"/>
  <path d="M870 248 L888 248 L888 230" fill="none" stroke="#DF5E4F" stroke-width="2" stroke-linecap="square"/>

  <!-- Header -->
  <rect x="28" y="24" width="14" height="14" rx="1.5" fill="none" stroke="#DF5E4F" stroke-width="1.8"/>
  <rect x="32" y="28" width="6" height="6" fill="#DF5E4F"/>
  <text x="50" y="35" font-family="'Courier New', Courier, monospace" font-size="12" font-weight="bold" letter-spacing="1.6" fill="#F3EDE2">SPACE SHOOTER</text>
  <text x="870" y="35" text-anchor="end" font-family="'Courier New', Courier, monospace" font-size="11" letter-spacing="1" fill="#8E8579">@{handle_lower} · LIVE SYNC SVG</text>
  <line x1="28" y1="48" x2="872" y2="48" stroke="#2B2520" stroke-width="1"/>

  <!-- Weekday Labels -->
  <text x="64" y="83" text-anchor="end" font-family="'Courier New', Courier, monospace" font-size="10" fill="#7D7469">MON</text>
  <text x="64" y="111" text-anchor="end" font-family="'Courier New', Courier, monospace" font-size="10" fill="#7D7469">WED</text>
  <text x="64" y="139" text-anchor="end" font-family="'Courier New', Courier, monospace" font-size="10" fill="#7D7469">FRI</text>

  <!-- Live Contribution Matrix -->
  <g transform="translate(76, 62)">
    {grid_svg}
  </g>

  <!-- Subtle Horizon Wave Line -->
  <path d="M76 206 C240 202, 410 194, 560 200 C690 204, 780 198, 840 195" fill="none" stroke="#3F3831" stroke-width="1.5"/>

  <!-- Animated Space Shooter Ship + Vermilion Laser -->
  <g class="ship">
    <rect class="laser" x="458" y="168" width="6" height="6" rx="1" fill="#DF5E4F"/>
    <path d="M450 170 C444 176, 442 184, 442 192 L458 192 C458 184, 456 176, 450 170 Z" fill="#F3EDE2"/>
    <ellipse cx="450" cy="193" rx="22" ry="6" fill="#F3EDE2"/>
    <ellipse cx="450" cy="195" rx="14" ry="2.5" fill="#C6BEB1"/>
    <rect x="459" y="178" width="7" height="7" rx="1" fill="#DF5E4F"/>
  </g>

  <!-- Bottom Telemetry Strip -->
  <rect x="28" y="224" width="8" height="8" fill="#DF5E4F"/>
  <text x="44" y="232" font-family="'Courier New', Courier, monospace" font-size="10.5" letter-spacing="1.2" fill="#8E8579">GITHUB GRAPHQL · INK &amp; SEAL · {active_targets} ACTIVE DAYS</text>

  <text x="720" y="232" text-anchor="end" font-family="'Courier New', Courier, monospace" font-size="10.5" font-weight="bold" letter-spacing="1.2" fill="#F3EDE2">SCORE {total_contribs}</text>
  <text x="768" y="232" text-anchor="end" font-family="'Courier New', Courier, monospace" font-size="10" letter-spacing="1" fill="#8E8579">LESS</text>
  <rect x="776" y="223" width="10" height="10" rx="1.5" fill="#25211D"/>
  <rect x="790" y="223" width="10" height="10" rx="1.5" fill="#4A433B"/>
  <rect x="804" y="223" width="10" height="10" rx="1.5" fill="#7A6F63"/>
  <rect x="818" y="223" width="10" height="10" rx="1.5" fill="#B7AC9F"/>
  <rect x="832" y="223" width="10" height="10" rx="1.5" fill="#F3EDE2"/>
  <text x="872" y="232" text-anchor="end" font-family="'Courier New', Courier, monospace" font-size="10" letter-spacing="1" fill="#8E8579">MORE</text>
</svg>
"""
    (ASSETS / "space-shooter.svg").write_text(svg, encoding="utf-8")
    print(f"Updated space-shooter.svg -> active_days={active_targets}, total_contribs={total_contribs}")


def main() -> None:
    user = fetch_github_data()
    update_hero(user)
    render_space_shooter(user)


if __name__ == "__main__":
    main()
