"""
Generates all animated cybersecurity HUD SVGs for Sarthak23Deodhar's GitHub Profile.

Uses ONLY Python 3 standard library so GitHub Actions can run it daily in ~1 second
with zero third-party package installations.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import sys
import urllib.error
import urllib.request
from collections import Counter

USERNAME = "Sarthak23Deodhar"
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
ASSETS_DIR = os.path.join(ROOT_DIR, "assets")
PORTRAIT_JSON = os.path.join(SCRIPTS_DIR, "portrait_dots.json")

FONT_MONO = "ui-monospace, 'Cascadia Code', 'JetBrains Mono', 'Fira Code', SFMono-Regular, Menlo, Monaco, Consolas, monospace"
FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

# ---------------------------------------------------------------------------
# Crisp 5x7 dot-matrix bitmap glyphs (pure vector — zero font dependency!)
# ---------------------------------------------------------------------------
DOT_FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}

LANG_COLORS = {
    "JavaScript": "#F1E05A",
    "Python": "#3B82F6",
    "TypeScript": "#38BDF8",
    "CSS": "#A855F7",
    "HTML": "#F97316",
    "Java": "#F59E0B",
    "Shell": "#39D353",
    "Dockerfile": "#22D3EE",
    "PowerShell": "#60A5FA",
    "C++": "#F43F5E",
    "C": "#94A3B8",
}

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    login
    createdAt
    followers { totalCount }
    following { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC) {
      totalCount
      nodes {
        name
        isFork
        isArchived
        stargazerCount
        forkCount
        pushedAt
        primaryLanguage { name color }
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalRepositoryContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            weekday
            color
          }
        }
      }
    }
  }
}
"""


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def github_request(url: str, token: str | None, payload: dict | None = None):
    headers = {
        "User-Agent": "Sarthak23Deodhar-Profile-Engine/2.0",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_github_stats(token: str | None) -> dict:
    """Fetches live stats from GitHub GraphQL + REST APIs with graceful local fallback."""
    cache_path = os.path.join(SCRIPTS_DIR, "_cache_stats.json")
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))

    if not token:
        # Try local scratch cache if present during offline testing
        if os.path.exists(cache_path):
            with open(cache_path, "r", encoding="utf-8") as f:
                return json.load(f)
        raise RuntimeError("GITHUB_TOKEN is required to query live GitHub GraphQL data.")

    gql = github_request("https://api.github.com/graphql", token, {
        "query": GRAPHQL_QUERY,
        "variables": {"login": USERNAME},
    })
    if "errors" in gql and not gql.get("data"):
        raise RuntimeError(f"GraphQL error: {gql['errors']}")

    user = gql["data"]["user"]
    contrib = user["contributionsCollection"]
    cal = contrib["contributionCalendar"]
    repos = user["repositories"]["nodes"]

    # Languages byte aggregation across public owner repos
    lang_bytes: Counter[str] = Counter()
    lang_colors: dict[str, str] = {}
    total_stars = 0
    total_forks = 0
    for r in repos:
        total_stars += r.get("stargazerCount", 0)
        total_forks += r.get("forkCount", 0)
        for edge in r.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            size = edge["size"]
            lang_bytes[name] += size
            if name not in lang_colors:
                lang_colors[name] = LANG_COLORS.get(name) or edge["node"].get("color") or "#8B949E"

    total_lang_bytes = sum(lang_bytes.values()) or 1
    languages = [
        {
            "name": name,
            "bytes": sz,
            "pct": round(sz / total_lang_bytes * 100.0, 1),
            "color": lang_colors.get(name, "#8B949E"),
        }
        for name, sz in lang_bytes.most_common(8)
        if sz / total_lang_bytes >= 0.002
    ]

    # Contribution calendar analysis
    weeks = cal["weeks"]
    all_days = [d for w in weeks for d in w["contributionDays"]]
    active_days = sum(1 for d in all_days if d["contributionCount"] > 0)
    max_day = max(all_days, key=lambda d: d["contributionCount"]) if all_days else {"date": "", "contributionCount": 0}

    best_streak = 0
    tmp = 0
    for d in all_days:
        if d["contributionCount"] > 0:
            tmp += 1
            best_streak = max(best_streak, tmp)
        else:
            tmp = 0

    cur_streak = 0
    for idx, d in enumerate(reversed(all_days)):
        if d["contributionCount"] > 0:
            cur_streak += 1
        elif idx == 0:
            # Allow today to still be 0 if yesterday was active
            continue
        else:
            break

    # Day-of-week totals across the 1-year calendar (0=Sun .. 6=Sat)
    weekday_counts = [0] * 7
    for d in all_days:
        wd = int(d["weekday"])
        weekday_counts[wd] += int(d["contributionCount"])

    # Hourly commit activity (IST) — combine recent commits across top repos + public events
    hour_counts = [0] * 24
    seen_timestamps: set[str] = set()

    # 1. Recent commits from public repos (gives rich year-round coding-hour history!)
    non_fork_repos = [r["name"] for r in repos if not r.get("isFork")]
    for repo_name in non_fork_repos[:12]:
        try:
            commits = github_request(
                f"https://api.github.com/repos/{USERNAME}/{repo_name}/commits?author={USERNAME}&per_page=40",
                token,
            )
            if isinstance(commits, list):
                for cm in commits:
                    sha = cm.get("sha")
                    cdate = (cm.get("commit", {}).get("author") or {}).get("date")
                    if sha and cdate and sha not in seen_timestamps:
                        seen_timestamps.add(sha)
                        ts = dt.datetime.fromisoformat(cdate.replace("Z", "+00:00")).astimezone(ist)
                        hour_counts[ts.hour] += 1
        except Exception:
            continue

    # 2. Supplement with public events if commits yielded very few points
    if sum(hour_counts) < 15:
        try:
            events = github_request(f"https://api.github.com/users/{USERNAME}/events/public?per_page=100", token)
            if isinstance(events, list):
                for ev in events:
                    eid = ev.get("id")
                    cdate = ev.get("created_at")
                    if eid and cdate and eid not in seen_timestamps:
                        seen_timestamps.add(eid)
                        ts = dt.datetime.fromisoformat(cdate.replace("Z", "+00:00")).astimezone(ist)
                        hour_counts[ts.hour] += 1
        except Exception:
            pass

    stats = {
        "updated_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
        "created_at": user["createdAt"][:10],
        "followers": user["followers"]["totalCount"],
        "following": user["following"]["totalCount"],
        "public_repos": user["repositories"]["totalCount"],
        "total_stars": total_stars,
        "total_forks": total_forks,
        "total_contributions": cal["totalContributions"],
        "total_commits": contrib["totalCommitContributions"],
        "total_prs": contrib["totalPullRequestContributions"],
        "total_issues": contrib["totalIssueContributions"],
        "active_days": active_days,
        "max_day_date": max_day["date"],
        "max_day_count": max_day["contributionCount"],
        "current_streak": cur_streak,
        "best_streak": best_streak,
        "weekday_counts": weekday_counts,
        "hour_counts": hour_counts,
        "languages": languages,
        "recent_weeks": [
            [
                {"date": d["date"], "count": d["contributionCount"], "weekday": d["weekday"]}
                for d in w["contributionDays"]
            ]
            for w in weeks[-22:]
        ],
        "recent_12_days": [d["contributionCount"] for d in all_days[-12:]],
    }

    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    return stats


# ---------------------------------------------------------------------------
# SVG Helper Primitives
# ---------------------------------------------------------------------------
def render_dot_word(word: str, start_x: float, start_y: float, step_x: float = 8.2, step_y: float = 7.4) -> str:
    """Renders a word as crisp glowing LED halftone dots (GitSkins style)."""
    out = []
    cursor_x = start_x
    for ci, ch in enumerate(word.upper()):
        bitmap = DOT_FONT.get(ch, DOT_FONT[" "])
        for r_idx, row in enumerate(bitmap):
            for c_idx, bit in enumerate(row):
                cx = cursor_x + c_idx * step_x
                cy = start_y + r_idx * step_y
                if bit == "1":
                    # Top edge cool ice-white highlight, subtle cyan tint on lower edge
                    if r_idx <= 1:
                        fill = "#F8FAFC"
                    elif r_idx <= 4:
                        fill = "#E2EDF8"
                    else:
                        fill = "#BAE6FD"
                    # Subtle wave shimmer phase across horizontal columns
                    phase = (ci * 5 + c_idx) % 7
                    out.append(
                        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="2.65" fill="{fill}" class="dm d{phase}"/>'
                    )
                else:
                    # Subtle unlit dot-matrix grid cell for tactile hardware depth
                    out.append(
                        f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="1.05" fill="#1A2639" opacity="0.55"/>'
                    )
        cursor_x += 6.25 * step_x
    return "\n".join(out)


def render_portrait_dots(cx_center: float, cy_center: float, box_size: float = 194.0) -> str:
    """Renders Sarthak's pre-computed dot-matrix halftone portrait inside the radar frame."""
    with open(PORTRAIT_JSON, "r", encoding="utf-8") as f:
        pdata = json.load(f)
    grid = pdata["grid"]
    step = box_size / (grid - 1)
    x0 = cx_center - box_size / 2.0
    y0 = cy_center - box_size / 2.0

    # Group by color kind for compact SVG output
    groups = {0: [], 1: [], 2: [], 3: [], 4: []}
    for col, row, rad, op, kind in pdata["dots"]:
        px = x0 + col * step
        py = y0 + row * step
        groups[kind].append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{rad:.2f}" opacity="{op:.2f}"/>')

    parts = [
        '<g fill="#5B7699">' + "".join(groups[0]) + "</g>",
        '<g fill="#2A3B54">' + "".join(groups[4]) + "</g>",
        '<g fill="#E6F1FF">' + "".join(groups[1]) + "</g>",
        '<g fill="#FF3358">' + "".join(groups[3]) + "</g>",
        '<g fill="#38BDF8">' + "".join(groups[2]) + "</g>",
    ]
    return "\n    ".join(parts)


def hud_corner_brackets(x: float, y: float, w: float, h: float, size: float = 12, color: str = "#38BDF8", op: float = 0.55) -> str:
    x2, y2 = x + w, y + h
    return (
        f'<g fill="none" stroke="{color}" stroke-width="1.4" opacity="{op}">'
        f'<path d="M {x} {y+size} L {x} {y} L {x+size} {y}"/>'
        f'<path d="M {x2-size} {y} L {x2} {y} L {x2} {y+size}"/>'
        f'<path d="M {x} {y2-size} L {x} {y2} L {x+size} {y2}"/>'
        f'<path d="M {x2-size} {y2} L {x2} {y2} L {x2} {y2-size}"/>'
        f"</g>"
    )


def pill(x: float, y: float, label: str, accent: str, bg_op: float = 0.12, font_size: float = 9.5, dot: bool = True) -> tuple[str, float]:
    """Renders a precisely measured rounded pill chip and returns (svg_str, width)."""
    char_w = font_size * 0.62
    pad_l = 18 if dot else 10
    pad_r = 10
    w = max(44.0, pad_l + len(label) * char_w + pad_r)
    h = 22.0
    dot_svg = f'<circle cx="{x + 9:.1f}" cy="{y + h/2:.1f}" r="2.6" fill="{accent}"/>' if dot else ""
    tx = x + (16 if dot else w / 2.0)
    anchor = "start" if dot else "middle"
    svg = (
        f'<g>'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="5" '
        f'fill="{accent}" fill-opacity="{bg_op}" stroke="{accent}" stroke-opacity="0.42" stroke-width="1"/>'
        f'{dot_svg}'
        f'<text x="{tx:.1f}" y="{y + 14.3:.1f}" font-family="{FONT_MONO}" font-size="{font_size}" '
        f'font-weight="600" fill="{accent}" text-anchor="{anchor}" letter-spacing="0.4">{esc(label)}</text>'
        f'</g>'
    )
    return svg, w


# ---------------------------------------------------------------------------
# 1. HERO IDENTITY CARD (GitSkins Living Identity + Red Team Radar HUD)
# ---------------------------------------------------------------------------
def build_hero_svg(stats: dict) -> str:
    W, H = 900, 412
    rcx, rcy = 720.0, 185.0

    # Radial degree tick marks around outer radar ring
    ticks = []
    for deg in range(0, 360, 10):
        ang = math.radians(deg)
        r_in = 114 if deg % 30 == 0 else 118
        r_out = 124
        x1 = rcx + math.cos(ang) * r_in
        y1 = rcy + math.sin(ang) * r_in
        x2 = rcx + math.cos(ang) * r_out
        y2 = rcy + math.sin(ang) * r_out
        col = "#FF3358" if deg % 90 == 0 else "#38BDF8"
        op = "0.75" if deg % 30 == 0 else "0.28"
        sw = "1.5" if deg % 90 == 0 else "1"
        ticks.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}" opacity="{op}"/>')

    # Pills under bio
    p1, w1 = pill(46, 282, "PASSIVE RECON", "#FF3358")
    p2, w2 = pill(46 + w1 + 8, 282, "AVIATION & CRIT-INFRA", "#38BDF8")
    p3, _ = pill(46 + w1 + 8 + w2 + 8, 282, "OFFLINE-FIRST", "#39D353")

    word1 = render_dot_word("SARTHAK", 46, 103, step_x=8.3, step_y=7.2)
    word2 = render_dot_word("DEODHAR", 46, 165, step_x=8.3, step_y=7.2)
    portrait = render_portrait_dots(rcx, rcy, box_size=196.0)

    kpis = [
        ("PUBLIC REPOS", str(stats["public_repos"]), "#38BDF8"),
        ("CONTRIBUTIONS (1Y)", str(stats["total_contributions"]), "#39D353"),
        ("COMMITS SHIPPED", str(stats["total_commits"]), "#FF3358"),
        ("ACTIVE DAYS", str(stats["active_days"]), "#A78BFA"),
    ]
    kpi_svg = []
    xs = [46, 260, 474, 688]
    for i, (label, val, col) in enumerate(kpis):
        kx = xs[i]
        kpi_svg.append(
            f'<text x="{kx}" y="352" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" '
            f'fill="#697D96" letter-spacing="1.8">{esc(label)}</text>'
            f'<text x="{kx}" y="381" font-family="{FONT_MONO}" font-size="23" font-weight="700" '
            f'fill="#F0F6FC">{esc(val)}</text>'
        )
        if i < len(kpis) - 1:
            dx = kx + 178
            kpi_svg.append(
                f'<circle cx="{dx}" cy="348" r="2.4" fill="{col}" opacity="0.85"/>'
                f'<line x1="{dx}" y1="358" x2="{dx}" y2="381" stroke="#182436" stroke-width="1"/>'
            )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Sarthak Deodhar Living Identity HUD">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#05080F"/>
      <stop offset="55%" stop-color="#080E19"/>
      <stop offset="100%" stop-color="#0B111E"/>
    </linearGradient>
    <pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse">
      <path d="M 28 0 L 0 0 0 28" fill="none" stroke="#121E32" stroke-width="0.85"/>
    </pattern>
    <radialGradient id="portraitGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.16"/>
      <stop offset="58%" stop-color="#FF3358" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#05080F" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="dividerGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#FF3358" stop-opacity="0.65"/>
      <stop offset="35%" stop-color="#38BDF8" stop-opacity="0.5"/>
      <stop offset="100%" stop-color="#1A2639" stop-opacity="0.2"/>
    </linearGradient>
    <linearGradient id="radarCone" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#38BDF8" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="scanGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#38BDF8" stop-opacity="0"/>
      <stop offset="50%" stop-color="#38BDF8" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#38BDF8" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="cardClip">
      <rect x="0" y="0" width="{W}" height="{H}" rx="14"/>
    </clipPath>
  </defs>
  <style>
    @keyframes spinCW {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
    @keyframes spinCCW {{ from {{ transform: rotate(360deg); }} to {{ transform: rotate(0deg); }} }}
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    @keyframes pulseLed {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
    @keyframes scanDown {{ 0% {{ transform: translateY(-48px); }} 100% {{ transform: translateY(420px); }} }}
    @keyframes dotShimmer {{ 0%, 100% {{ opacity: 0.96; }} 50% {{ opacity: 0.68; }} }}
    .ring-cw {{ transform-origin: {rcx}px {rcy}px; animation: spinCW 36s linear infinite; }}
    .ring-ccw {{ transform-origin: {rcx}px {rcy}px; animation: spinCCW 24s linear infinite; }}
    .radar-sweep {{ transform-origin: {rcx}px {rcy}px; animation: spinCW 7s linear infinite; }}
    .cursor {{ animation: blink 1.05s steps(1) infinite; }}
    .led {{ animation: pulseLed 2.2s ease-in-out infinite; }}
    .scanline {{ animation: scanDown 8.5s linear infinite; }}
    .dm {{ animation: dotShimmer 4.2s ease-in-out infinite; }}
    .d0 {{ animation-delay: 0s; }}
    .d1 {{ animation-delay: 0.3s; }}
    .d2 {{ animation-delay: 0.6s; }}
    .d3 {{ animation-delay: 0.9s; }}
    .d4 {{ animation-delay: 1.2s; }}
    .d5 {{ animation-delay: 1.5s; }}
    .d6 {{ animation-delay: 1.8s; }}
  </style>

  <g clip-path="url(#cardClip)">
    <!-- Deep obsidian canvas & engineering blueprint grid -->
    <rect width="{W}" height="{H}" rx="14" fill="url(#bg)"/>
    <rect width="{W}" height="{H}" fill="url(#grid)" opacity="0.65"/>

    <!-- Subtle top accent light bar -->
    <rect x="0" y="0" width="{W}" height="2.5" fill="url(#dividerGrad)"/>

    <!-- Ambient tactical aura behind portrait -->
    <circle cx="{rcx}" cy="{rcy}" r="168" fill="url(#portraitGlow)"/>

    <!-- Animated subtle HUD scanline -->
    <rect x="0" y="0" width="{W}" height="42" fill="url(#scanGrad)" class="scanline"/>

    <!-- Top HUD telemetry bar -->
    <circle cx="32" cy="25" r="3.6" fill="#39D353" class="led"/>
    <text x="45" y="29" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" fill="#9FB0C7" letter-spacing="2.2">SARTHAK // LIVING IDENTITY</text>
    <rect x="286" y="15" width="144" height="19" rx="4" fill="#FF3358" fill-opacity="0.14" stroke="#FF3358" stroke-opacity="0.5" stroke-width="1"/>
    <text x="358" y="28" font-family="{FONT_MONO}" font-size="9" font-weight="700" fill="#FF6B84" text-anchor="middle" letter-spacing="1.1">RED TEAM · DC-311</text>

    <text x="872" y="29" font-family="{FONT_MONO}" font-size="10" fill="#647892" text-anchor="end" letter-spacing="1">
      18.5204°N 73.8567°E  ·  <tspan fill="#38BDF8" font-weight="600">@Sarthak23Deodhar</tspan>
    </text>
    <line x1="24" y1="44" x2="876" y2="44" stroke="#172336" stroke-width="1"/>

    <!-- Left column: Terminal eyebrow + Vector Dot-Matrix Display Name -->
    <text x="46" y="81" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="#38BDF8" letter-spacing="1.4">$ whoami <tspan fill="#5E738E">// OPERATOR DOSSIER</tspan></text>
    <rect x="294" y="70" width="7.5" height="13" rx="1" fill="#38BDF8" class="cursor"/>

    <g>{word1}</g>
    <g>{word2}</g>

    <text x="46" y="242" font-family="{FONT_SANS}" font-size="14.5" font-weight="600" fill="#E6EEF8">
      Offensive Security <tspan fill="#FF3358" font-weight="700">/</tspan> Networks &amp; Linux <tspan fill="#38BDF8" font-weight="700">/</tspan> Resilient Systems
    </text>
    <text x="46" y="264" font-family="{FONT_MONO}" font-size="11" fill="#7D91AA">
      MIT-WPU Pune (CSE · 9.67)  ·  DeepCytes Cyber Labs UK Fellow
    </text>

    {p1}
    {p2}
    {p3}

    <!-- Right column: Animated Tactical Radar + Dot-Matrix Portrait -->
    <g class="ring-cw">
      <circle cx="{rcx}" cy="{rcy}" r="126" fill="none" stroke="#1E304A" stroke-width="1" stroke-dasharray="4 7"/>
      <path d="M {rcx} {rcy-126} A 126 126 0 0 1 {rcx+89.1:.1f} {rcy-89.1:.1f}" fill="none" stroke="#38BDF8" stroke-width="1.6" opacity="0.7"/>
      <path d="M {rcx} {rcy+126} A 126 126 0 0 1 {rcx-89.1:.1f} {rcy+89.1:.1f}" fill="none" stroke="#FF3358" stroke-width="1.6" opacity="0.7"/>
    </g>
    <g class="ring-ccw">
      <circle cx="{rcx}" cy="{rcy}" r="112" fill="none" stroke="#18263C" stroke-width="1" stroke-dasharray="2 5"/>
      {''.join(ticks)}
    </g>

    <!-- Radar sweeping wedge -->
    <g class="radar-sweep">
      <path d="M {rcx} {rcy} L {rcx} {rcy-110} A 110 110 0 0 1 {rcx+77.8:.1f} {rcy-77.8:.1f} Z" fill="url(#radarCone)"/>
      <line x1="{rcx}" y1="{rcy}" x2="{rcx}" y2="{rcy-112}" stroke="#38BDF8" stroke-width="1.1" opacity="0.65"/>
    </g>

    <!-- Subtle reticle crosshairs -->
    <line x1="{rcx-134}" y1="{rcy}" x2="{rcx-104}" y2="{rcy}" stroke="#253956" stroke-width="1"/>
    <line x1="{rcx+104}" y1="{rcy}" x2="{rcx+134}" y2="{rcy}" stroke="#253956" stroke-width="1"/>
    <line x1="{rcx}" y1="{rcy-134}" x2="{rcx}" y2="{rcy-104}" stroke="#253956" stroke-width="1"/>
    <line x1="{rcx}" y1="{rcy+104}" x2="{rcx}" y2="{rcy+134}" stroke="#253956" stroke-width="1"/>

    <!-- Custom Vector Dot-Matrix Portrait of Sarthak -->
    {portrait}

    <!-- Targeting frame brackets around portrait -->
    {hud_corner_brackets(rcx - 104, rcy - 104, 208, 208, size=14, color="#38BDF8", op=0.6)}
    <text x="{rcx + 128}" y="{rcy - 116}" font-family="{FONT_MONO}" font-size="8" fill="#FF6B84" text-anchor="end" letter-spacing="1.2">TARGET // LOCKED</text>
    <text x="{rcx + 132}" y="{rcy + 130}" font-family="{FONT_MONO}" font-size="8" fill="#5D7491" text-anchor="end" letter-spacing="1">AZ 045° · 0 OPEN PORTS</text>

    <!-- Bottom Telemetry Strip -->
    <line x1="24" y1="330" x2="876" y2="330" stroke="url(#dividerGrad)" stroke-width="1"/>
    {''.join(kpi_svg)}
    <text x="876" y="399" font-family="{FONT_MONO}" font-size="8.5" fill="#465973" text-anchor="end" letter-spacing="0.8">sarthakdeodhar.in // auto-synced {esc(stats["updated_utc"])}</text>
  </g>

  <!-- Crisp outer bezel -->
  <rect x="0.75" y="0.75" width="{W-1.5}" height="{H-1.5}" rx="13.5" fill="none" stroke="#1C2B42" stroke-width="1.5"/>
</svg>'''


# ---------------------------------------------------------------------------
# 2. RECON PIPELINE & LIVE TERMINAL CONSOLE (Cybersecurity Signature!)
# ---------------------------------------------------------------------------
def build_recon_svg() -> str:
    W, H = 900, 214
    stages = [
        ("01", "SUBFINDER", "Passive CT & DNS", "35+ Subdomains", "#38BDF8"),
        ("02", "DNSX", "A & CNAME Map", "Origin vs Edge", "#22D3EE"),
        ("03", "HTTPX", "HTTP Tech Probe", "HSTS Audits", "#A78BFA"),
        ("04", "NAABU -150", "Rate-Cap Scan", "FTP·SSH·MySQL", "#FF3358"),
        ("05", "WAFW00F", "WAF Fingerprint", "Edge Posture", "#F59E0B"),
        ("06", "KATANA", "Crawl & SOP", "OWASP · MITRE", "#39D353"),
    ]
    nw, nh, gap = 124, 80, 18
    x0, y0 = 33, 56
    nodes_svg = []
    conns_svg = []

    for i, (num, title, desc, outcome, col) in enumerate(stages):
        nx = x0 + i * (nw + gap)
        delay = i * 0.45
        nodes_svg.append(
            f'<g>'
            f'<rect x="{nx}" y="{y0}" width="{nw}" height="{nh}" rx="8" fill="#0A101C" stroke="#1C2A40" stroke-width="1"/>'
            f'<rect x="{nx}" y="{y0}" width="{nw}" height="2.8" rx="1.4" fill="{col}" opacity="0.9"/>'
            f'<text x="{nx+10}" y="{y0+18}" font-family="{FONT_MONO}" font-size="8.5" font-weight="700" fill="{col}" opacity="0.85">STAGE {num}</text>'
            f'<circle cx="{nx+nw-11}" cy="{y0+15}" r="3" fill="{col}" class="stage-led" style="animation-delay:{delay:.2f}s"/>'
            f'<text x="{nx+10}" y="{y0+37}" font-family="{FONT_MONO}" font-size="12" font-weight="700" fill="#F0F6FC">{esc(title)}</text>'
            f'<text x="{nx+10}" y="{y0+52}" font-family="{FONT_SANS}" font-size="9.5" fill="#8B9EB7">{esc(desc)}</text>'
            f'<rect x="{nx+8}" y="{y0+60}" width="{nw-16}" height="14" rx="3.5" fill="{col}" fill-opacity="0.12"/>'
            f'<text x="{nx+nw/2:.1f}" y="{y0+70.2}" font-family="{FONT_MONO}" font-size="8" font-weight="600" fill="{col}" text-anchor="middle">{esc(outcome)}</text>'
            f'</g>'
        )
        if i < len(stages) - 1:
            lx1 = nx + nw + 1
            lx2 = nx + nw + gap - 2
            ly = y0 + nh / 2
            conns_svg.append(
                f'<line x1="{lx1}" y1="{ly}" x2="{lx2}" y2="{ly}" stroke="#1E2F47" stroke-width="2"/>'
                f'<line x1="{lx1}" y1="{ly}" x2="{lx2}" y2="{ly}" stroke="{col}" stroke-width="2" '
                f'stroke-dasharray="5 9" class="pkt-flow"/>'
                f'<polygon points="{lx2-2},{ly-3.5} {lx2+3},{ly} {lx2-2},{ly+3.5}" fill="{col}" opacity="0.9"/>'
            )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Passive Recon Pipeline Console">
  <defs>
    <linearGradient id="rbg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#060A12"/>
      <stop offset="100%" stop-color="#0B111E"/>
    </linearGradient>
    <pattern id="rgrid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#111C2F" stroke-width="0.75"/>
    </pattern>
  </defs>
  <style>
    @keyframes flow {{ from {{ stroke-dashoffset: 28; }} to {{ stroke-dashoffset: 0; }} }}
    @keyframes ledWave {{ 0%, 100% {{ opacity: 0.25; }} 30%, 50% {{ opacity: 1; }} }}
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    .pkt-flow {{ animation: flow 1.2s linear infinite; }}
    .stage-led {{ animation: ledWave 2.7s ease-in-out infinite; }}
    .cur {{ animation: blink 1s steps(1) infinite; }}
  </style>

  <rect width="{W}" height="{H}" rx="12" fill="url(#rbg)"/>
  <rect width="{W}" height="{H}" rx="12" fill="url(#rgrid)" opacity="0.55"/>

  <!-- Header -->
  <circle cx="32" cy="24" r="3.5" fill="#FF3358" class="stage-led"/>
  <text x="45" y="28" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="#E6EEF8" letter-spacing="1.8">OPS // PASSIVE-FIRST RECON PIPELINE</text>
  <text x="872" y="28" font-family="{FONT_MONO}" font-size="9.5" fill="#7387A2" text-anchor="end" letter-spacing="0.8">
    DEEPCYTES CYBER LABS UK  ·  <tspan fill="#FF6B84" font-weight="600">BADGE DC-311</tspan>  ·  RATE-CAP 150 PPS
  </text>
  <line x1="24" y1="42" x2="876" y2="42" stroke="#182436" stroke-width="1"/>

  <!-- Connectors & Stage Nodes -->
  {''.join(conns_svg)}
  {''.join(nodes_svg)}

  <!-- Live Kali Terminal Footer -->
  <rect x="33" y="152" width="834" height="44" rx="8" fill="#04070D" stroke="#1A273B" stroke-width="1"/>
  <text x="48" y="178" font-family="{FONT_MONO}" font-size="10.2" fill="#CBD5E1">
    <tspan fill="#39D353" font-weight="700">sarthak@kali</tspan><tspan fill="#5E738E">:</tspan><tspan fill="#38BDF8" font-weight="600">~/ops</tspan><tspan fill="#FF3358" font-weight="700">$ </tspan>subfinder -d scope.lab | dnsx -a | httpx -tech | naabu -rate 150
  </text>
  <rect x="558" y="168" width="6.5" height="12" rx="1" fill="#39D353" class="cur"/>

  <rect x="698" y="162" width="158" height="23" rx="5" fill="#39D353" fill-opacity="0.11" stroke="#39D353" stroke-opacity="0.45" stroke-width="1"/>
  <circle cx="710" cy="173.5" r="2.6" fill="#39D353" class="stage-led"/>
  <text x="719" y="177" font-family="{FONT_MONO}" font-size="8.5" font-weight="700" fill="#39D353" letter-spacing="0.6">DVWA · TRYHACKME LABS</text>

  <rect x="0.75" y="0.75" width="{W-1.5}" height="{H-1.5}" rx="11.5" fill="none" stroke="#1C2B42" stroke-width="1.5"/>
</svg>'''


# ---------------------------------------------------------------------------
# 3. LIVE METRICS & 3D ISOMETRIC CALENDAR (lowlighter/metrics inspired!)
# ---------------------------------------------------------------------------
def build_metrics_svg(stats: dict) -> str:
    W, H = 900, 456

    # Format joined date & max day nicely
    try:
        j_dt = dt.datetime.strptime(stats["created_at"], "%Y-%m-%d")
        joined_str = j_dt.strftime("%b %Y")
    except Exception:
        joined_str = "Aug 2024"

    try:
        m_dt = dt.datetime.strptime(stats["max_day_date"], "%Y-%m-%d")
        max_day_lbl = f"{stats['max_day_count']} ({m_dt.strftime('%b %d')})"
    except Exception:
        max_day_lbl = str(stats["max_day_count"])

    # Recent 12-day LED strip in top-right header (signature lowlighter/metrics touch!)
    led12 = []
    rec12 = stats.get("recent_12_days", [0] * 12)[-12:]
    for i, cnt in enumerate(rec12):
        lx = 740 + i * 11
        if cnt == 0:
            col = "#182334"
        elif cnt <= 2:
            col = "#0E4429"
        elif cnt <= 6:
            col = "#006D32"
        elif cnt <= 12:
            col = "#26A641"
        else:
            col = "#39D353"
        led12.append(f'<rect x="{lx}" y="19" width="8" height="8" rx="2" fill="{col}"/>')

    # Top-Left: 2-column operator telemetry stat rows
    stat_items = [
        ("Joined GitHub", joined_str, "#38BDF8"),
        ("Public Repos", f"{stats['public_repos']} active", "#38BDF8"),
        ("Contributions (1Y)", str(stats["total_contributions"]), "#39D353"),
        ("Active Days", f"{stats['active_days']} days", "#39D353"),
        ("Commits Shipped", str(stats["total_commits"]), "#FF3358"),
        ("Pull Requests", str(stats["total_prs"]), "#A78BFA"),
        ("Peak Single Day", max_day_lbl, "#F59E0B"),
        ("Streak (Cur / Best)", f"{stats['current_streak']}d / {stats['best_streak']}d", "#39D353"),
    ]
    stats_svg = []
    for idx, (k, v, col) in enumerate(stat_items):
        col_i = idx % 2
        row_i = idx // 2
        sx = 40 + col_i * 198
        sy = 104 + row_i * 27
        stats_svg.append(
            f'<rect x="{sx}" y="{sy-10}" width="186" height="22" rx="4" fill="#070C15" stroke="#162235" stroke-width="0.8"/>'
            f'<circle cx="{sx+10}" cy="{sy+1}" r="2.7" fill="{col}"/>'
            f'<text x="{sx+20}" y="{sy+4.2}" font-family="{FONT_SANS}" font-size="10" fill="#8B9EB7">{esc(k)}</text>'
            f'<text x="{sx+178}" y="{sy+4.2}" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" fill="#F0F6FC" text-anchor="end">{esc(v)}</text>'
        )

    # Top-Right: Genuine 3D Isometric Extruded Contribution Calendar (20 weeks x 7 days)
    recent_weeks = stats.get("recent_weeks", [])[-20:]
    iso_svg = []
    # Isometric projection parameters centered cleanly inside x=458..868, y=86..204
    dx = 10.6
    dy = 3.9
    ox = 574.0
    oy = 106.0
    max_cal = max((d["count"] for w in recent_weeks for d in w), default=1) or 1

    # Draw back-to-front (w increasing, d increasing) for exact 3D painter occlusion
    for wi, week in enumerate(recent_weeks):
        for d in week:
            di = int(d["weekday"])
            cnt = int(d["count"])
            px = ox + (wi - di) * dx
            py = oy + (wi + di) * dy

            if cnt == 0:
                h = 2.2
                c_top, c_left, c_right = "#152033", "#0F1827", "#0B121F"
                cls = ""
            else:
                # Non-linear height scaling so moderate & peak days both pop dramatically!
                ratio = math.sqrt(cnt / max_cal)
                h = 5.5 + ratio * 23.0
                if cnt <= 2:
                    c_top, c_left, c_right = "#196C2E", "#125022", "#0C3A18"
                    cls = ""
                elif cnt <= 6:
                    c_top, c_left, c_right = "#2EA043", "#238636", "#196C2E"
                    cls = ""
                elif cnt <= 12:
                    c_top, c_left, c_right = "#39D353", "#26A641", "#1B7F32"
                    cls = ""
                else:
                    c_top, c_left, c_right = "#6EE7B7", "#39D353", "#26A641"
                    cls = ' class="voxel-peak"'

            # Tile top face diamond shifted UP by h
            s = 0.86  # tiny gap between tiles for crisp voxel grid separation
            tx, ty = dx * s, dy * s
            top_pts = f"{px:.1f},{py-h-ty:.1f} {px+tx:.1f},{py-h:.1f} {px:.1f},{py-h+ty:.1f} {px-tx:.1f},{py-h:.1f}"
            left_pts = f"{px-tx:.1f},{py-h:.1f} {px:.1f},{py-h+ty:.1f} {px:.1f},{py+ty:.1f} {px-tx:.1f},{py:.1f}"
            right_pts = f"{px+tx:.1f},{py-h:.1f} {px:.1f},{py-h+ty:.1f} {px:.1f},{py+ty:.1f} {px+tx:.1f},{py:.1f}"

            iso_svg.append(
                f'<g{cls}>'
                f'<polygon points="{left_pts}" fill="{c_left}"/>'
                f'<polygon points="{right_pts}" fill="{c_right}"/>'
                f'<polygon points="{top_pts}" fill="{c_top}"/>'
                f'</g>'
            )

    # Bottom-Left: 24-Hour IST Commit Activity Chart
    hours = stats.get("hour_counts", [0] * 24)
    max_hr = max(hours) or 1
    peak_hr = hours.index(max_hr)
    hr_svg = []
    chart_base_y = 352.0
    chart_max_h = 84.0
    for h_idx, val in enumerate(hours):
        bx = 42.0 + h_idx * 12.2
        bh = max(3.0, (val / max_hr) * chart_max_h) if val > 0 else 2.5
        by = chart_base_y - bh
        if val == 0:
            fill = "#162133"
        elif val >= max_hr * 0.7:
            fill = "#39D353"
        elif val >= max_hr * 0.35:
            fill = "#22D3EE"
        else:
            fill = "#26A641"
        hr_svg.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="7.8" height="{bh:.1f}" rx="3.2" fill="{fill}"/>')
        if val > 0 and (val >= max_hr * 0.45 or val == max_hr):
            hr_svg.append(
                f'<text x="{bx+3.9:.1f}" y="{by-4:.1f}" font-family="{FONT_MONO}" font-size="7.5" '
                f'font-weight="700" fill="{fill}" text-anchor="middle">{val}</text>'
            )
        if h_idx % 3 == 0 or h_idx == 23:
            hr_svg.append(
                f'<text x="{bx+3.9:.1f}" y="365" font-family="{FONT_MONO}" font-size="8" '
                f'fill="#5D728E" text-anchor="middle">{h_idx:02d}</text>'
            )

    # Bottom-Middle (inside left panel): Day-of-Week Activity Chart
    wd_labels = ["S", "M", "T", "W", "T", "F", "S"]
    wd_counts = stats.get("weekday_counts", [0] * 7)
    max_wd = max(wd_counts) or 1
    wd_svg = []
    for wi, val in enumerate(wd_counts):
        bx = 362.0 + wi * 20.0
        bh = max(3.5, (val / max_wd) * chart_max_h) if val > 0 else 2.5
        by = chart_base_y - bh
        fill = "#39D353" if val == max_wd else ("#26A641" if val >= max_wd * 0.4 else ("#1B6E36" if val > 0 else "#162133"))
        wd_svg.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="11" height="{bh:.1f}" rx="3.8" fill="{fill}"/>')
        if val > 0:
            wd_svg.append(
                f'<text x="{bx+5.5:.1f}" y="{by-4:.1f}" font-family="{FONT_MONO}" font-size="7.5" '
                f'font-weight="700" fill="#9FB0C7" text-anchor="middle">{val}</text>'
            )
        wd_svg.append(
            f'<text x="{bx+5.5:.1f}" y="365" font-family="{FONT_MONO}" font-size="8.5" '
            f'fill="#697D96" text-anchor="middle">{wd_labels[wi]}</text>'
        )

    # Bottom-Right: Top 5 Languages Animated Bar Breakdown
    langs = stats.get("languages", [])
    top5 = langs[:5]
    lang_bars_svg = []
    bar_max_w = 198.0
    for li, lang in enumerate(top5):
        ly = 264 + li * 21.5
        bw = max(6.0, (lang["pct"] / 100.0) * bar_max_w)
        col = lang["color"]
        lang_bars_svg.append(
            f'<circle cx="546" cy="{ly-3.5:.1f}" r="3.2" fill="{col}"/>'
            f'<text x="556" y="{ly:.1f}" font-family="{FONT_SANS}" font-size="10.5" font-weight="600" fill="#DCE6F2">{esc(lang["name"])}</text>'
            f'<rect x="630" y="{ly-8.5:.1f}" width="{bar_max_w}" height="8.5" rx="4.2" fill="#131D2E"/>'
            f'<rect x="630" y="{ly-8.5:.1f}" width="{bw:.1f}" height="8.5" rx="4.2" fill="{col}"/>'
            f'<text x="862" y="{ly:.1f}" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" fill="#8EA3BF" text-anchor="end">{lang["pct"]:.1f}%</text>'
        )

    # Full-width segmented Language Spectrum bar at bottom
    spec_x = 28.0
    spec_w = 844.0
    spec_y = 396.0
    seg_svg = []
    leg_svg = []
    cur_x = spec_x
    shown_langs = langs[:7]
    total_pct = sum(l["pct"] for l in shown_langs) or 100.0
    leg_x = 28.0
    for li, lang in enumerate(shown_langs):
        sw = max(4.0, (lang["pct"] / total_pct) * (spec_w - max(0, len(shown_langs) - 1) * 2.0))
        if li == len(shown_langs) - 1:
            sw = max(4.0, spec_x + spec_w - cur_x)
        elif cur_x + sw > spec_x + spec_w:
            sw = max(2.0, spec_x + spec_w - cur_x)
        seg_svg.append(f'<rect x="{cur_x:.1f}" y="{spec_y}" width="{sw:.1f}" height="9" rx="3.5" fill="{lang["color"]}"/>')
        cur_x += sw + 2.0

        lbl = f'{lang["name"]} {lang["pct"]:.1f}%'
        leg_svg.append(
            f'<circle cx="{leg_x+4:.1f}" cy="422" r="3.3" fill="{lang["color"]}"/>'
            f'<text x="{leg_x+12:.1f}" y="425.5" font-family="{FONT_MONO}" font-size="9.2" fill="#8B9EB7">{esc(lbl)}</text>'
        )
        leg_x += 22 + len(lbl) * 6.05

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Live GitHub Metrics and 3D Isometric Calendar">
  <defs>
    <linearGradient id="mbg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#060A12"/>
      <stop offset="100%" stop-color="#0B111E"/>
    </linearGradient>
    <pattern id="mgrid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#101B2D" stroke-width="0.75"/>
    </pattern>
  </defs>
  <style>
    @keyframes pulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.45; }} }}
    @keyframes vGlow {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.72; }} }}
    .m-led {{ animation: pulse 2.2s ease-in-out infinite; }}
    .voxel-peak {{ animation: vGlow 2.4s ease-in-out infinite; }}
  </style>

  <rect width="{W}" height="{H}" rx="12" fill="url(#mbg)"/>
  <rect width="{W}" height="{H}" rx="12" fill="url(#mgrid)" opacity="0.5"/>

  <!-- Header -->
  <circle cx="32" cy="24" r="3.5" fill="#38BDF8" class="m-led"/>
  <text x="45" y="28" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="#E6EEF8" letter-spacing="1.8">TELEMETRY // LIVE GITHUB METRICS &amp; CODING HABITS</text>
  <text x="726" y="28" font-family="{FONT_MONO}" font-size="9" fill="#647892" text-anchor="end">LAST 12D</text>
  {''.join(led12)}
  <line x1="24" y1="42" x2="876" y2="42" stroke="#182436" stroke-width="1"/>

  <!-- Top-Left: Operator Telemetry Stats -->
  <rect x="24" y="54" width="414" height="158" rx="10" fill="#0A101C" stroke="#19263A" stroke-width="1"/>
  <text x="40" y="77" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="#38BDF8" letter-spacing="1.4">ACCOUNT &amp; ACTIVITY OVERVIEW</text>
  <text x="424" y="77" font-family="{FONT_MONO}" font-size="8.5" fill="#5D728E" text-anchor="end">SYNCED {esc(stats["updated_utc"])}</text>
  {''.join(stats_svg)}

  <!-- Top-Right: 3D Isometric Contribution Calendar -->
  <rect x="450" y="54" width="426" height="158" rx="10" fill="#0A101C" stroke="#19263A" stroke-width="1"/>
  <text x="466" y="77" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="#39D353" letter-spacing="1.4">3D ISOMETRIC CONTRIBUTIONS</text>
  <text x="860" y="77" font-family="{FONT_MONO}" font-size="8.5" fill="#7D91AA" text-anchor="end">20 WEEKS  ·  STREAK {stats["current_streak"]}D</text>
  <g>{''.join(iso_svg)}</g>
  <!-- Legend -->
  <text x="466" y="199" font-family="{FONT_MONO}" font-size="8" fill="#5D728E">Less</text>
  <rect x="491" y="192" width="8" height="8" rx="1.8" fill="#152033"/>
  <rect x="502" y="192" width="8" height="8" rx="1.8" fill="#196C2E"/>
  <rect x="513" y="192" width="8" height="8" rx="1.8" fill="#2EA043"/>
  <rect x="524" y="192" width="8" height="8" rx="1.8" fill="#39D353"/>
  <rect x="535" y="192" width="8" height="8" rx="1.8" fill="#6EE7B7"/>
  <text x="549" y="199" font-family="{FONT_MONO}" font-size="8" fill="#5D728E">More</text>

  <!-- Bottom-Left: Hourly (IST) + Day-of-Week Coding Habits -->
  <rect x="24" y="224" width="492" height="154" rx="10" fill="#0A101C" stroke="#19263A" stroke-width="1"/>
  <text x="42" y="246" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="#39D353" letter-spacing="1.2">COMMIT ACTIVITY / HOUR (IST)</text>
  <text x="336" y="246" font-family="{FONT_MONO}" font-size="8.5" fill="#7D91AA" text-anchor="end">PEAK {peak_hr:02d}:00 IST</text>
  <line x1="40" y1="352.5" x2="338" y2="352.5" stroke="#1A273B" stroke-width="1"/>
  {''.join(hr_svg)}

  <line x1="349" y1="238" x2="349" y2="366" stroke="#172336" stroke-width="1"/>
  <text x="362" y="246" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="#38BDF8" letter-spacing="1.2">BY WEEKDAY</text>
  <line x1="360" y1="352.5" x2="500" y2="352.5" stroke="#1A273B" stroke-width="1"/>
  {''.join(wd_svg)}

  <!-- Bottom-Right: Top Languages Breakdown -->
  <rect x="528" y="224" width="348" height="154" rx="10" fill="#0A101C" stroke="#19263A" stroke-width="1"/>
  <text x="544" y="246" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="#38BDF8" letter-spacing="1.4">LANGUAGE ACTIVITY</text>
  <text x="862" y="246" font-family="{FONT_MONO}" font-size="8.5" fill="#5D728E" text-anchor="end">PUBLIC REPOS</text>
  {''.join(lang_bars_svg)}

  <!-- Bottom Full-Width Spectrum Bar -->
  <text x="28" y="391" font-family="{FONT_MONO}" font-size="8.5" font-weight="600" fill="#647892" letter-spacing="1.4">MOST USED LANGUAGES SPECTRUM</text>
  {''.join(seg_svg)}
  {''.join(leg_svg)}

  <rect x="0.75" y="0.75" width="{W-1.5}" height="{H-1.5}" rx="11.5" fill="none" stroke="#1C2B42" stroke-width="1.5"/>
</svg>'''


# ---------------------------------------------------------------------------
# 4. CLICKABLE PROJECT DOSSIER CARDS (Flagship 440x154 + Compact 440x98)
# ---------------------------------------------------------------------------
def build_project_card_svg(op_code: str, category: str, title: str, lines: list[str], tags: list[str], accent: str, lang: str, compact: bool = False) -> str:
    W = 440
    H = 102 if compact else 156

    pills_svg = []
    px = 20.0
    py = H - 32.0
    for t in tags:
        p_svg, pw = pill(px, py, t, accent, bg_op=0.10, font_size=8.6, dot=False)
        pills_svg.append(p_svg)
        px += pw + 6.5

    desc_svg = []
    for idx, ln in enumerate(lines):
        dy = (62 if compact else 79) + idx * 17.5
        desc_svg.append(
            f'<text x="20" y="{dy}" font-family="{FONT_SANS}" font-size="11.5" fill="#93A6BF">{esc(ln)}</text>'
        )

    title_y = 44 if compact else 56

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)}">
  <defs>
    <linearGradient id="cbg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#070C15"/>
      <stop offset="100%" stop-color="#0C1322"/>
    </linearGradient>
  </defs>
  <style>
    @keyframes cled {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
    .c-led {{ animation: cled 2.6s ease-in-out infinite; }}
  </style>

  <rect width="{W}" height="{H}" rx="11" fill="url(#cbg)"/>
  <!-- Left accent rail -->
  <rect x="0" y="14" width="3.5" height="{H-28}" rx="1.75" fill="{accent}"/>

  <!-- Mission header -->
  <circle cx="23" cy="22" r="3" fill="{accent}" class="c-led"/>
  <text x="33" y="25.5" font-family="{FONT_MONO}" font-size="9" font-weight="700" fill="{accent}" letter-spacing="1.2">{esc(op_code)} // {esc(category)}</text>

  <!-- Right language & open arrow -->
  <text x="{W-20}" y="25.5" font-family="{FONT_MONO}" font-size="9" fill="#6D829E" text-anchor="end">{esc(lang)}  <tspan fill="{accent}" font-weight="700">↗</tspan></text>

  <!-- Title & description -->
  <text x="20" y="{title_y}" font-family="{FONT_SANS}" font-size="{15.5 if compact else 17}" font-weight="700" fill="#F0F6FC">{esc(title)}</text>
  {''.join(desc_svg)}

  <!-- Tech stack pills -->
  {''.join(pills_svg)}

  <rect x="0.75" y="0.75" width="{W-1.5}" height="{H-1.5}" rx="10.5" fill="none" stroke="#1C2B42" stroke-width="1.3"/>
</svg>'''


# ---------------------------------------------------------------------------
# 5. CYBER ARSENAL & MASTERED CAPABILITIES MATRIX (900x284)
# ---------------------------------------------------------------------------
def build_arsenal_svg() -> str:
    W, H = 900, 334
    domains = [
        (
            "01 // OFFENSIVE & RECON", "#FF3358",
            ["Subfinder", "dnsx", "httpx", "Naabu", "Nmap", "Nikto", "Gobuster", "wafw00f", "Katana", "WhatWeb", "MITRE ATT&CK", "OWASP · PTES"],
        ),
        (
            "02 // NETWORKS & HARDENING", "#38BDF8",
            ["Kali & Ubuntu", "TCP/IP · DNS", "Cloudflare Tunnels", "WebRTC · E2EE", "AES-256-GCM", "WebAuthn · 2FA", "Docker", "TrueNAS SCALE"],
        ),
        (
            "03 // LANGUAGES & BACKEND", "#39D353",
            ["Python", "JavaScript", "TypeScript", "Java", "C / C++", "SQL", "Bash / Shell", "React", "Node.js", "FastAPI", "SQLite"],
        ),
        (
            "04 // CLOUD, AI & CREDENTIALS", "#A78BFA",
            ["Local LLMs (Gemma)", "AWS Bedrock", "CF Workers", "Firebase", "PyTorch", "DVWA · TryHackMe", "HackerRank 5★", "DeepCytes DC-311"],
        ),
    ]

    panels = []
    coords = [(24, 54), (456, 54), (24, 192), (456, 192)]
    pw_box, ph_box = 420, 124

    for (title, col, items), (bx, by) in zip(domains, coords):
        chips = []
        cx = bx + 14.0
        cy = by + 34.0
        max_x = bx + pw_box - 12.0
        for item in items:
            est_w = 16.0 + len(item) * 5.7 + 10.0
            if cx + est_w > max_x:
                cx = bx + 14.0
                cy += 28.0
            c_svg, cw = pill(cx, cy, item, col, bg_op=0.10, font_size=8.8, dot=True)
            chips.append(c_svg)
            cx += cw + 6.0

        panels.append(
            f'<g>'
            f'<rect x="{bx}" y="{by}" width="{pw_box}" height="{ph_box}" rx="10" fill="#0A101C" stroke="#19263A" stroke-width="1"/>'
            f'<rect x="{bx}" y="{by}" width="{pw_box}" height="2.4" rx="1.2" fill="{col}" opacity="0.85"/>'
            f'<text x="{bx+14}" y="{by+22}" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" fill="{col}" letter-spacing="1.4">{esc(title)}</text>'
            f'{"".join(chips)}'
            f'</g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Cyber Arsenal and Mastered Stack">
  <defs>
    <linearGradient id="abg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#060A12"/>
      <stop offset="100%" stop-color="#0B111E"/>
    </linearGradient>
    <pattern id="agrid" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#101B2D" stroke-width="0.75"/>
    </pattern>
  </defs>
  <style>
    @keyframes aled {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
    .a-led {{ animation: aled 2.4s ease-in-out infinite; }}
  </style>

  <rect width="{W}" height="{H}" rx="12" fill="url(#abg)"/>
  <rect width="{W}" height="{H}" rx="12" fill="url(#agrid)" opacity="0.5"/>

  <circle cx="32" cy="24" r="3.5" fill="#A78BFA" class="a-led"/>
  <text x="45" y="28" font-family="{FONT_MONO}" font-size="10.5" font-weight="700" fill="#E6EEF8" letter-spacing="1.8">ARSENAL // MASTERED TOOLS, FRAMEWORKS &amp; STACK</text>
  <text x="872" y="28" font-family="{FONT_MONO}" font-size="9" fill="#647892" text-anchor="end">CGPA 9.67 · MCKINSEY FORWARD · AWS AI PHASE 2</text>
  <line x1="24" y1="42" x2="876" y2="42" stroke="#182436" stroke-width="1"/>

  {''.join(panels)}

  <rect x="0.75" y="0.75" width="{W-1.5}" height="{H-1.5}" rx="11.5" fill="none" stroke="#1C2B42" stroke-width="1.5"/>
</svg>'''


# ---------------------------------------------------------------------------
# 6. CLICKABLE FIELD NOTES / SECURITY WRITEUP CARDS (440x72)
# ---------------------------------------------------------------------------
def build_note_card_svg(num: str, date_str: str, title1: str, title2: str, accent: str) -> str:
    W, H = 440, 74
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title1)}">
  <rect width="{W}" height="{H}" rx="9" fill="#080D17" stroke="#1A273C" stroke-width="1.2"/>
  <rect x="0" y="12" width="3" height="{H-24}" rx="1.5" fill="{accent}"/>
  <text x="16" y="21" font-family="{FONT_MONO}" font-size="8.5" font-weight="700" fill="{accent}" letter-spacing="1.1">NOTE {esc(num)}  ·  {esc(date_str)}</text>
  <text x="{W-16}" y="21" font-family="{FONT_MONO}" font-size="8.5" fill="#647892" text-anchor="end">READ WRITEUP <tspan fill="{accent}">↗</tspan></text>
  <text x="16" y="42" font-family="{FONT_SANS}" font-size="12.2" font-weight="600" fill="#E6EEF8">{esc(title1)}</text>
  <text x="16" y="59" font-family="{FONT_SANS}" font-size="11.5" fill="#8EA3BF">{esc(title2)}</text>
</svg>'''


# ---------------------------------------------------------------------------
# 7. TACTICAL SECTION DIVIDER BAR (900x34)
# ---------------------------------------------------------------------------
def build_divider_svg(num: str, title: str, right_hint: str, accent: str) -> str:
    W, H = 900, 34
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(title)}">
  <defs>
    <linearGradient id="dg" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.8"/>
      <stop offset="45%" stop-color="#1D2C44" stop-opacity="0.7"/>
      <stop offset="100%" stop-color="#0D1117" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect x="2" y="10" width="5" height="14" rx="2" fill="{accent}"/>
  <text x="16" y="21" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{accent}" letter-spacing="1.8">{esc(num)} //</text>
  <text x="66" y="21" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="#E6EEF8" letter-spacing="1.6">{esc(title)}</text>
  <line x1="2" y1="31" x2="898" y2="31" stroke="url(#dg)" stroke-width="1.2"/>
  <text x="896" y="21" font-family="{FONT_MONO}" font-size="9" fill="#5D728E" text-anchor="end" letter-spacing="1">{esc(right_hint)}</text>
</svg>'''


# ---------------------------------------------------------------------------
# 8. CLICKABLE COMMS BUTTON PILLS (170x42) & ANIMATED SIGNAL FOOTER (900x68)
# ---------------------------------------------------------------------------
def build_comms_btn_svg(label: str, sub: str, accent: str) -> str:
    W, H = 172, 46
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(label)}">
  <rect width="{W}" height="{H}" rx="8" fill="#080D17" stroke="#1D2D45" stroke-width="1.2"/>
  <rect x="0" y="0" width="{W}" height="2.2" rx="1.1" fill="{accent}" opacity="0.85"/>
  <circle cx="15" cy="18" r="2.8" fill="{accent}"/>
  <text x="25" y="21.5" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" fill="#F0F6FC" letter-spacing="0.6">{esc(label)}</text>
  <text x="{W-12}" y="21.5" font-family="{FONT_MONO}" font-size="10" font-weight="700" fill="{accent}" text-anchor="end">↗</text>
  <text x="14" y="36.5" font-family="{FONT_MONO}" font-size="8.2" fill="#768BA6">{esc(sub)}</text>
</svg>'''


def build_footer_svg() -> str:
    W, H = 900, 68
    # Cyber oscilloscope / packet heartbeat path across bottom
    wave = (
        "M 24 22 L 150 22 L 162 22 L 170 11 L 178 33 L 186 7 L 194 29 L 202 22 "
        "L 420 22 L 432 22 L 440 13 L 448 31 L 456 9 L 464 28 L 472 22 "
        "L 695 22 L 707 22 L 715 12 L 723 32 L 731 8 L 739 28 L 747 22 L 876 22"
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Cyber Signal Footer">
  <defs>
    <linearGradient id="fbg" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#060A12"/>
      <stop offset="50%" stop-color="#0A1120"/>
      <stop offset="100%" stop-color="#060A12"/>
    </linearGradient>
    <linearGradient id="wgrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#FF3358"/>
      <stop offset="50%" stop-color="#38BDF8"/>
      <stop offset="100%" stop-color="#39D353"/>
    </linearGradient>
  </defs>
  <style>
    @keyframes sig {{ from {{ stroke-dashoffset: 320; }} to {{ stroke-dashoffset: 0; }} }}
    .sig-pulse {{ animation: sig 3.8s linear infinite; }}
  </style>
  <rect width="{W}" height="{H}" rx="10" fill="url(#fbg)" stroke="#19263A" stroke-width="1.2"/>
  <path d="{wave}" fill="none" stroke="#162235" stroke-width="1.6"/>
  <path d="{wave}" fill="none" stroke="url(#wgrad)" stroke-width="1.9" stroke-dasharray="90 230" class="sig-pulse"/>
  <text x="450" y="52" font-family="{FONT_MONO}" font-size="9.2" fill="#7D91AA" text-anchor="middle" letter-spacing="1.4">
    CLEAR SKIES &amp; CLEAN LOGS  <tspan fill="#FF3358">//</tspan>  ALL SECURITY TESTING STRICTLY WITHIN AUTHORIZED SCOPE  <tspan fill="#38BDF8">//</tspan>  PUNE, INDIA
  </text>
</svg>'''


def write_svg(name: str, content: str):
    path = os.path.join(ASSETS_DIR, name)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def main():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    stats = fetch_github_stats(token)

    # Core dynamic HUD modules
    write_svg("hero-identity.svg", build_hero_svg(stats))
    write_svg("recon-pipeline.svg", build_recon_svg())
    write_svg("metrics-telemetry.svg", build_metrics_svg(stats))
    write_svg("tech-arsenal.svg", build_arsenal_svg())

    # Section dividers
    write_svg("divider-ops.svg", build_divider_svg("01", "DEPLOYED SYSTEMS & SECURITY BUILDS", "CLICK ANY DOSSIER CARD TO INSPECT", "#FF3358"))
    write_svg("divider-arsenal.svg", build_divider_svg("02", "CYBER ARSENAL & CAPABILITIES", "OFFENSIVE · NETWORKS · ENGINEERING", "#A78BFA"))
    write_svg("divider-notes.svg", build_divider_svg("03", "FIELD NOTES & SECURITY WRITEUPS", "PUBLISHED @ SARTHAKDEODHAR.IN", "#38BDF8"))
    write_svg("divider-comms.svg", build_divider_svg("04", "DIRECT COMMS & DISCOVERY CHANNELS", "OPEN TO CYBERSECURITY INTERNSHIPS", "#39D353"))

    # Project Dossier Cards (6 flagship + 2 compact)
    projects = [
        (
            "card-vanillawarp.svg", "OP-01", "ZERO-TRUST P2P", "VanillaWarp",
            [
                "Browser-to-browser encrypted file & folder transfer over WebRTC",
                "with ephemeral ECDH P-256, 8-word SAS verification & Java signaling.",
            ],
            ["WebRTC", "ECDH + AES-GCM", "Java", "CodeQL"], "#FF3358", "JavaScript · Java", False,
        ),
        (
            "card-ghost.svg", "OP-02", "STEGANOGRAPHY", "Project Ghost",
            [
                "Modular Python desktop & CLI steganography engine hiding",
                "authenticated AES-256-GCM + scrypt encrypted payloads in PNGs.",
            ],
            ["Python", "AES-256-GCM", "scrypt", "PNG LSB"], "#A78BFA", "Python", False,
        ),
        (
            "card-dotcalm.svg", "OP-03", "ZERO-PORT CLOUD", "DOTCALM Self-Hosted Cloud",
            [
                "Defense-in-depth Ubuntu cloud behind Cloudflare Tunnel (0 open",
                "ports) with WebAuthn passkeys, TOTP 2FA, ClamAV & Telegram alerts.",
            ],
            ["CF Tunnel", "WebAuthn", "ClamAV", "Node / SQLite"], "#38BDF8", "Case Study", False,
        ),
        (
            "card-citadel.svg", "OP-04", "OFFLINE MESH · GSC '26", "Project Citadel",
            [
                "Offline-first disaster response & crisis coordination platform with",
                "in-browser triage fallback, local Gemma inference & Firestore RBAC.",
            ],
            ["TypeScript", "React", "Gemma Local", "Firebase"], "#39D353", "TypeScript", False,
        ),
        (
            "card-osworkbench.svg", "OP-05", "SYSTEMS LAB · DEMO", "OS Lab Workbench",
            [
                "Interactive browser simulator for CPU scheduling Gantt charts,",
                "Page Replacement (Belady's Anomaly) & a virtual POSIX shell.",
            ],
            ["JavaScript", "OS Internals", "POSIX Shell", "GH Pages"], "#F59E0B", "JavaScript", False,
        ),
        (
            "card-traffic.svg", "OP-06", "RL ENV · OPENENV", "Indian Traffic Signal Control",
            [
                "Reinforcement learning environment modeling a chaotic 4-way Indian",
                "intersection with monsoons, potholes, ambulances & red-light runners.",
            ],
            ["Python", "PyTorch", "FastAPI", "Docker"], "#22D3EE", "Python", False,
        ),
        (
            "card-algo.svg", "OP-07", "IBM HACKATHON", "Algorithmic Debugging Coach",
            ["Microservices code analyzer flagging bugs & optimal refactors."],
            ["Python", "Docker", "watsonx.ai"], "#F59E0B", "Python", True,
        ),
        (
            "card-docintel.svg", "OP-08", "OFFLINE PRIVACY AI", "Document Intelligence System",
            ["100% offline desktop tool querying PDFs & CSV/Excel in English."],
            ["Python", "Pandas", "Zero Cloud"], "#39D353", "Python", True,
        ),
    ]
    for fn, op, cat, title, lines, tags, acc, lang, compact in projects:
        write_svg(fn, build_project_card_svg(op, cat, title, lines, tags, acc, lang, compact=compact))

    # Field Notes (6 real writeups from sarthakdeodhar.in)
    notes = [
        ("card-note-1.svg", "01", "DEC 2026", "Hardening sarthakdeodhar.in on Cloudflare Workers", "Zero-third-party contact pipeline, Email Service & Turnstile", "#38BDF8"),
        ("card-note-2.svg", "02", "DEC 2026", "Securing Airport & Aviation Ground Systems", "IT/OT boundaries, ADS-B trust & attack surface discipline", "#FF3358"),
        ("card-note-3.svg", "03", "DEC 2026", "Why XOR Isn't Enough: Upgrading Project Ghost", "Migrating PNG steganography to AES-256-GCM + scrypt", "#A78BFA"),
        ("card-note-4.svg", "04", "NOV 2026", "Defense-in-Depth Behind Cloudflare Tunnels", "Hardening a self-hosted home cloud with 0 inbound ports", "#39D353"),
        ("card-note-5.svg", "05", "AUG 2026", "Passive Recon Without Tripping Rate Limits", "Attack-surface mapping & -rate 150 discipline at DeepCytes", "#F59E0B"),
        ("card-note-6.svg", "06", "JUL 2026", "Web App Security Testing SOP (OWASP & MITRE)", "Pre-engagement to reporting aligned with PTES & ATT&CK", "#22D3EE"),
    ]
    for fn, num, dstr, t1, t2, acc in notes:
        write_svg(fn, build_note_card_svg(num, dstr, t1, t2, acc))

    # Comms Buttons + Animated Signal Footer
    comms = [
        ("btn-portfolio.svg", "PORTFOLIO", "sarthakdeodhar.in", "#FF3358"),
        ("btn-linkedin.svg", "LINKEDIN", "/in/sarthak-deodhar", "#38BDF8"),
        ("btn-hackerrank.svg", "HACKERRANK", "5★ C++ & Problem Solving", "#39D353"),
        ("btn-security.svg", "SECURITY.TXT", "/.well-known/security.txt", "#A78BFA"),
        ("btn-email.svg", "DIRECT PING", "ping@sarthakdeodhar.in", "#F59E0B"),
    ]
    for fn, lbl, sub, acc in comms:
        write_svg(fn, build_comms_btn_svg(lbl, sub, acc))

    write_svg("footer-signal.svg", build_footer_svg())
    print(f"Successfully generated all profile SVGs in {ASSETS_DIR} (synced {stats['updated_utc']})")


if __name__ == "__main__":
    main()
