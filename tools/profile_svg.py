"""Render the debugger-styled SVGs used by the profile README.

    python tools/profile_svg.py header --out assets      # static hexdump banner
    python tools/profile_svg.py stats --user 0xLaileb --out dist
    python tools/profile_svg.py icons --out assets/icons/dark  # dark-page icon tiles
    python tools/profile_svg.py all --out dist             # every live card
    python tools/profile_svg.py all --out <dir> --demo     # same, offline sample data

`stats` and `activity` read GitHub GraphQL with GITHUB_TOKEN (or GH_TOKEN). With
the default Actions token only public repositories count toward languages and
stars; a token that can read private repositories adds them to the language map.
Contribution totals include private contributions whenever the profile shows them.
The call stack excludes the profile, forks and archived or private repositories.
Download counts come from public NuGet and GitHub Releases endpoints.

`icons` copies every icon from --src whose tile is the stock skill-icons #242938
with a lighter tile: on GitHub's dark canvas the stock one barely stands out.
"""

import argparse
import datetime as dt
import json
import os
import pathlib
import random
import sys
import urllib.parse
import urllib.request
from http.client import HTTPException
from urllib.error import HTTPError
from xml.sax.saxutils import escape

W = 820
MOBILE = 332
FONT = "ui-monospace,SFMono-Regular,'Cascadia Mono',Consolas,'Liberation Mono',Menlo,monospace"

THEMES = {
    "dark": dict(
        bg="#0d1117", panel="#161b22", bar="#1c2128", border="#30363d", text="#c9d1d9",
        muted="#8b949e", dim="#484f58", accent="#bc8cff", ascii="#7ee787", addr="#79c0ff",
        warn="#d29922", sel="#bc8cff", tile="#343a46",
    ),
    "light": dict(
        bg="#ffffff", panel="#f6f8fa", bar="#eaeef2", border="#d0d7de", text="#1f2328",
        muted="#656d76", dim="#8c959f", accent="#8250df", ascii="#1a7f37", addr="#0969da",
        warn="#9a6700", sel="#8250df", tile="#242938",
    ),
}

# GitHub rewrites a source's entire media query when it contains a color scheme.
# Choose mobile by width alone in README, then inherit the page theme inside the SVG.
MOBILE_COLORS = {key: f"var(--{key},{color})" for key, color in THEMES["light"].items()}
MOBILE_CSS = ("@media(prefers-color-scheme:dark){:root{"
              + ";".join(f"--{key}:{color}" for key, color in THEMES["dark"].items()) + "}}")


# Every row is exactly 16 bytes: one line of a memory dump.
ROWS = [
    b"0xLaileb" + b"\x00" * 8,
    b"C#/.NET/C++/SQL\x00",
    b"backend/realtime",
    b"vpn/xray/proxies",
    b"trading & crypto",
    b"AI & indie games",
    b"without a trace.",
]
BASE = 0x00007FF60A11EB00  # 0A11EB reads as "0AILEB"
ROW_H = 20

REDUCED = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def t(x, y, s, cls="", extra=""):
    c = f' class="{cls}"' if cls else ""
    return f'<text x="{x:g}" y="{y:g}"{c}{extra}>{escape(s)}</text>'


END = ' text-anchor="end"'


def frame(c, h, title, right, width=W):
    """Single compact title bar shared by both layouts."""
    return [
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{h - 1}" rx="10" fill="{c["panel"]}" stroke="{c["border"]}"/>',
        f'<path d="M1 32V11a10 10 0 0 1 10-10h{width - 22}a10 10 0 0 1 10 10v21z" fill="{c["bar"]}"/>',
        f'<line x1="1" y1="32.5" x2="{width - 1}" y2="32.5" stroke="{c["border"]}"/>',
        t(14, 21, title, "b"), t(width - 14, 21, right, "ac b", END),
    ]


def attr(s):
    return escape(s, {'"': "&quot;"})


def svg(c, h, label, body, css, width=W):
    if c is MOBILE_COLORS:
        css += MOBILE_CSS
    style = (
        f"text{{font-family:{FONT};font-size:{15 if width == MOBILE else 13}px;fill:{c['text']};white-space:pre}}"
        f".m{{fill:{c['muted']}}}.d{{fill:{c['dim']}}}.ac{{fill:{c['accent']}}}.ad{{fill:{c['addr']}}}"
        f".as{{fill:{c['ascii']}}}.b{{font-weight:600}}" + css + REDUCED
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{h}" viewBox="0 0 {width} {h}" role="img" aria-label="{attr(label)}">'
        f"<title>{escape(label)}</title><style>{style}</style>" + "".join(body) + "</svg>"
    )


def render_header(c, mobile=False):
    if mobile:
        # Keep the ASCII and offsets legible even when GitHub gives us only 300px.
        body = frame(c, 146, "0xLaileb.exe", "▶ Bug Hunt · 20s", MOBILE)
        body.append(f'<rect x="7" y="37" width="{MOBILE - 14}" height="20" rx="3" fill="{c["sel"]}" fill-opacity=".12"/>')
        for i, row in enumerate(ROWS[1:-1], 1):
            y = 52 + (i - 1) * 20
            body += [t(14, y, f"+{i * 16:04X}", "ad"),
                     t(80, y, row.rstrip(b"\0").decode(), "as"),
                     t(MOBILE - 14, y, row[:3].hex(" ").upper(), "m", END)]
        return svg(c, 146, "0xLaileb.exe · Play Bug Hunt", body, "", MOBILE)

    top, hex_x, ascii_x = 60, 196, 636
    rows_end = top + ROW_H * len(ROWS)
    h = rows_end + 40
    last = len(ROWS) - 1

    n = len(ROWS)
    css = (
        f"@keyframes bin{{0%{{opacity:.4;fill:{c['accent']}}}35%{{opacity:1;fill:{c['accent']}}}100%{{opacity:1}}}}"
        "@keyframes ain{0%{opacity:.7}100%{opacity:1}}"
        f"@keyframes sel{{from{{transform:translateY(0)}}to{{transform:translateY({ROW_H * n}px)}}}}"
        "@keyframes gone{0%,55%{opacity:1}58%{opacity:.25}60%{opacity:1}63%{opacity:.15}70%,90%{opacity:0}100%{opacity:1}}"
        "@keyframes ghost{0%,63%{opacity:0}70%,90%{opacity:1}100%{opacity:0}}"
        ".x{animation:bin .6s ease-out both}.y{animation:ain .12s linear both}"
        f".sel{{animation:sel {1.6 * n:g}s steps({n},end) 5s infinite}}"
        ".gone{animation:gone 8s ease-in-out 5.5s infinite}.ghost{opacity:0;animation:ghost 8s ease-in-out 5.5s infinite}"
    )

    body = frame(c, h, "0xLaileb.exe  ·  PID 1337  ·  Thread: Main", "Memory Dump")
    body += [
        t(20, top - 12, "Address", "m"), t(hex_x, top - 12, "Hex", "m"), t(ascii_x, top - 12, "ASCII", "m"),
        f'<line x1="1" y1="{top - 6.5}" x2="{W - 1}" y2="{top - 6.5}" stroke="{c["border"]}"/>',
        f'<line x1="{hex_x - 12.5}" y1="{top - 28}" x2="{hex_x - 12.5}" y2="{rows_end}" stroke="{c["border"]}"/>',
        f'<line x1="{ascii_x - 12.5}" y1="{top - 28}" x2="{ascii_x - 12.5}" y2="{rows_end}" stroke="{c["border"]}"/>',
        f'<rect class="sel" x="8" y="{top - 4}" width="{W - 16}" height="{ROW_H}" rx="3" fill="{c["sel"]}" fill-opacity=".13"/>',
    ]

    for r, data in enumerate(ROWS):
        y = top + 12 + r * ROW_H
        start = 0.5 + r * 0.55
        name_row = r == 0
        addr = f"{BASE + r * 16:016X}"
        row = [t(20, y, f"{addr[:8]}`{addr[8:]}", "ad")]
        for i, byte in enumerate(data):
            x = hex_x + i * 25.5 + (8 if i >= 8 else 0)
            cls = "x b ac" if name_row and byte else ("x d" if byte == 0 else "x")
            row.append(t(x, y, f"{byte:02X}", cls, f' style="animation-delay:{start + i * 0.025:.3f}s"'))
        for i, byte in enumerate(data):
            ch = chr(byte) if 32 <= byte < 127 else "."
            cls = "y b ac" if name_row and byte else ("y d" if byte == 0 else "y as")
            row.append(t(ascii_x + i * 9.8, y, ch, cls, f' style="animation-delay:{start + 0.35 + i * 0.02:.3f}s"'))
        if r == last:
            body.append('<g class="gone">' + "".join(row) + "</g>")
            ghost = [t(hex_x + i * 25.5 + (8 if i >= 8 else 0), y, "??", "d") for i in range(16)]
            ghost += [t(ascii_x + i * 9.8, y, "?", "d") for i in range(16)]
            body.append('<g class="ghost">' + "".join(ghost) + "</g>")
        else:
            body += row

    sy = rows_end + 6
    body += [
        f'<line x1="1" y1="{sy - 0.5}" x2="{W - 1}" y2="{sy - 0.5}" stroke="{c["border"]}"/>',
        f'<rect x="12" y="{sy + 7}" width="62" height="20" rx="4" fill="{c["warn"]}" fill-opacity=".18" stroke="{c["warn"]}" stroke-opacity=".6"/>',
        t(21, sy + 21, "Paused", "b", f' style="fill:{c["warn"]}"'),
        t(86, sy + 21, f"INT3 breakpoint at <0xlaileb.main> ({BASE:016X})!", "m"),
        t(W - 16, sy + 21, "▶ Play Bug Hunt  ·  20s", "b ac", ' text-anchor="end"'),
    ]
    return svg(c, h, "0xLaileb: C#/.NET/C++/SQL, backend/realtime, vpn/xray/proxies, trading & crypto, AI & indie games", body, css)


QUERY = """
query($login: String!, $cursor: String, $first: Boolean!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    contributionsCollection @include(if: $first) {
      restrictedContributionsCount
      commitContributionsByRepository(maxRepositories: 100) { repository { isPrivate } contributions { totalCount } }
      issueContributionsByRepository(maxRepositories: 100) { repository { isPrivate } contributions { totalCount } }
      pullRequestContributionsByRepository(maxRepositories: 100) { repository { isPrivate } contributions { totalCount } }
      pullRequestReviewContributionsByRepository(maxRepositories: 100) { repository { isPrivate } contributions { totalCount } }
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
    repositories(ownerAffiliations: OWNER, first: 100, after: $cursor) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name pushedAt isFork isPrivate isArchived stargazerCount
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name color } }
        }
      }
    }
  }
}
"""


LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def demo():
    """Deterministic sample data so every card can be rendered and inspected offline."""
    rnd = random.Random(1337)
    today = dt.date.today()
    day = today - dt.timedelta(days=364 + (today.weekday() + 1) % 7)  # a Sunday
    weeks = []
    while day <= today:
        week = []
        for _ in range(7):
            if day > today:
                break
            count = rnd.choice([0, 0, 0, 1, 2, 3, 5, 8, 13]) if day.weekday() < 5 else rnd.choice([0, 0, 1])
            week.append({"date": day.isoformat(), "count": count, "level": min(4, (count + 2) // 3)})
            day += dt.timedelta(days=1)
        weeks.append(week)
    return {
        "weeks": weeks,
        "repos": [
            {"name": "sample-service", "branch": "main", "release": "v1.2.0", "stars": 42, "pushed": today.isoformat()},
            {"name": "sample-tooling", "branch": "master", "release": "2.0", "stars": 7,
             "pushed": (today - dt.timedelta(days=9)).isoformat()},
            {"name": "sample-native", "branch": "dev", "release": "", "stars": 0,
             "pushed": (today - dt.timedelta(days=80)).isoformat()},
        ],
        "contributions": sum(d["count"] for w in weeks for d in w), "private": 512, "current": 4, "longest": 21,
        "stars": 49, "public": 12, "followers": 33, "years": 8,
        "langs": [("C#", (700_000, "#178600")), ("Python", (200_000, "#3572A5")), ("C++", (90_000, "#f34b7d"))],
        "updated": "demo data", "nuget": 1382, "maya": 48,
    }


def graphql(token, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-svg"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    if not payload["data"]["user"]:
        raise RuntimeError(f"GitHub user {variables['login']!r} not found")
    return payload["data"]["user"]


def get_json(url):
    """Public metrics never receive the GraphQL token."""
    req = urllib.request.Request(url, headers={"User-Agent": "profile-svg"})
    with urllib.request.urlopen(req, timeout=12) as response:
        return json.load(response)


def download_count(value):
    if type(value) is not int or value < 0:
        raise ValueError("Invalid download count")
    return value


# A failed public counter must neither look like zero nor block the profile and game.
METRIC_ERRORS = (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError, IndexError)


def nuget_downloads():
    """Sum exact package IDs across versions using NuGet's service index."""
    try:
        index = get_json("https://api.nuget.org/v3/index.json")
        endpoints = {r["@id"] for r in index["resources"] if r["@type"] == "SearchQueryService"}
        for url in sorted(endpoints):
            parsed = urllib.parse.urlsplit(url)
            if parsed.scheme != "https" or not (parsed.hostname or "").endswith(".nuget.org"):
                continue
            try:
                total = 0
                for package in ("WinForms.FC_UI", "Laileb.IniFile"):
                    query = f"?q=packageid:{package}&take=1&prerelease=true&semVerLevel=2.0.0"
                    item = get_json(url + query)["data"][0]
                    owners = item["owners"]
                    if isinstance(owners, str):
                        owners = [owners]
                    if item["id"].lower() != package.lower() or "0xlaileb" not in [o.lower() for o in owners]:
                        raise ValueError("Unexpected package")
                    total += download_count(item["totalDownloads"])
                return total
            except METRIC_ERRORS:
                continue  # Another region may still be available.
    except METRIC_ERRORS:
        pass
    print("NuGet downloads unavailable", file=sys.stderr)
    return None


def maya_downloads():
    """Count the published MayaX-Battery ZIPs, including earlier stable versions."""
    total = 0
    page = 1
    try:
        while True:
            batch = get_json("https://api.github.com/repos/0xLaileb/Lamzu.MayaX-Battery/releases"
                             f"?per_page=100&page={page}")
            if not isinstance(batch, list):
                raise ValueError("Expected releases")
            for release in batch:
                if release["draft"] or release["prerelease"]:
                    continue
                for asset in release["assets"]:
                    if asset["state"] == "uploaded" and asset["name"].lower().endswith(".zip"):
                        total += download_count(asset["download_count"])
            if len(batch) < 100:
                return total
            page += 1
    except METRIC_ERRORS:
        print("Maya X downloads unavailable", file=sys.stderr)
        return None


def project_details(login, name):
    """Fetch metadata only for public frames, independently of private stats permissions."""
    base = f"https://api.github.com/repos/{urllib.parse.quote(login, safe='')}/{urllib.parse.quote(name, safe='')}"
    branch = release = ""
    try:
        branch = get_json(base)["default_branch"] or ""
    except METRIC_ERRORS:
        print(f"Default branch unavailable for {name}", file=sys.stderr)
    try:
        release = get_json(base + "/releases/latest")["tag_name"] or ""
    except HTTPError as exc:
        if exc.code != 404:  # Projects without a release are normal.
            print(f"Release unavailable for {name}", file=sys.stderr)
    except METRIC_ERRORS:
        print(f"Release unavailable for {name}", file=sys.stderr)
    return branch, release


def recent_repos(repos, login):
    active = (r for r in repos if r["pushedAt"] and not r["isFork"] and not r["isPrivate"]
              and not r["isArchived"] and r["name"].lower() != login.lower())
    recent = []
    for repo in sorted(active, key=lambda r: r["pushedAt"], reverse=True)[:5]:
        branch, release = project_details(login, repo["name"])
        recent.append({"name": repo["name"], "branch": branch, "release": release,
                       "stars": repo["stargazerCount"], "pushed": repo["pushedAt"][:10]})
    return recent


def collect(login, token):
    user, repos, cursor = None, [], None
    while True:
        page = graphql(token, {"login": login, "cursor": cursor, "first": user is None})
        user = user or page
        repos += page["repositories"]["nodes"]
        info = page["repositories"]["pageInfo"]
        if not info["hasNextPage"]:
            break
        cursor = info["endCursor"]

    days = [d for w in user["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])
    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] else 0
        longest = max(longest, run)
    current = 0
    tail = days[:-1] if days and not days[-1]["contributionCount"] else days  # today may still be empty
    for d in reversed(tail):
        if not d["contributionCount"]:
            break
        current += 1

    langs = {}
    for repo in repos:
        if repo["isFork"]:
            continue
        for e in repo["languages"]["edges"]:
            name = e["node"]["name"]
            size, color = langs.get(name, (0, e["node"]["color"]))
            langs[name] = (size + e["size"], color or "#8b949e")

    public = [r for r in repos if not r["isPrivate"]]
    created = dt.date.fromisoformat(user["createdAt"][:10])
    cal = user["contributionsCollection"]
    # Restricted contributions are the private ones the token cannot see; the ones it
    # can see (a token of the profile owner) only show up per repository.
    private = cal["restrictedContributionsCount"] + sum(
        r["contributions"]["totalCount"]
        for kind in ("commit", "issue", "pullRequest", "pullRequestReview")
        for r in cal[f"{kind}ContributionsByRepository"]
        if r["repository"]["isPrivate"]
    )
    today = dt.datetime.now(dt.timezone.utc).date()
    return {
        "weeks": [
            [{"date": d["date"], "count": d["contributionCount"], "level": LEVELS.get(d["contributionLevel"], 0)}
             for d in w["contributionDays"]]
            for w in cal["contributionCalendar"]["weeks"]
        ],
        "repos": recent_repos(repos, login),
        "nuget": nuget_downloads(),
        "maya": maya_downloads(),
        "contributions": cal["contributionCalendar"]["totalContributions"],
        "private": private,
        "current": current,
        "longest": longest,
        "stars": sum(r["stargazerCount"] for r in public),
        "public": len(public),
        "followers": user["followers"]["totalCount"],
        "years": today.year - created.year - ((today.month, today.day) < (created.month, created.day)),
        "langs": sorted(langs.items(), key=lambda kv: -kv[1][0]),
        "updated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }


def human(n):
    for unit in ("B", "KB", "MB"):
        if n < 1024 or unit == "MB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def luminance(color):
    r, g, b = (int(color[i:i + 2], 16) / 255 for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def number(value):
    return "—" if value is None else f"{value:,}"


def shorten(text, limit):
    return text if len(text) <= limit else text[:limit - 1] + "…"


def render_stats(c, s, mobile=False):
    regs = [
        ("RAX", s["nuget"], "NuGet downloads"),
        ("RBX", s["maya"], "MayaX-Battery downloads"),
        ("RCX", s["stars"], "GitHub stars"),
        ("RDX", s["contributions"], "Contributions (1y)"),
        ("RSI", s["private"], "In private repos"),
        ("RDI", s["current"], "Streak, days"),
        ("R8", s["longest"], "Best streak (1y), days"),
        ("R9", s["public"], "Public repos"),
        ("R10", s["followers"], "Followers"),
    ]
    label = (f"NuGet downloads: {number(s['nuget'])}, Maya X downloads: {number(s['maya'])}, "
             f"{s['contributions']} contributions in the last year, {s['stars']} stars")
    if mobile:
        body = frame(c, 191, "Registers", "0xLaileb.exe", MOBILE)
        for i, (reg, value, note) in enumerate(regs[:6]):
            y = 55 + i * 21
            body += [t(14, y, reg, "ad"), t(60, y, note),
                     t(MOBILE - 14, y, number(value), "b as" if i < 2 else "b ac", END)]
        languages = " · ".join(name for name, _ in s["langs"][:3])
        body.append(t(14, 181, shorten(languages, 32), "m"))
        return svg(c, 191, label, body, "", MOBILE)

    top = 43
    h = top + ROW_H * len(regs) + 32
    split = 452

    css = (
        "@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
        ".bar{transform-box:fill-box;transform-origin:left;animation:grow 1.2s cubic-bezier(.2,.7,.2,1) both}"
    )
    body = frame(c, h, "0xLaileb.exe  ·  CPU registers", "Memory Map  /  Languages")
    body.append(f'<line x1="{split}" y1="33" x2="{split}" y2="{h - 32}" stroke="{c["border"]}"/>')
    for i, (reg, value, note) in enumerate(regs):
        y = top + 12 + i * ROW_H
        body += [
            t(20, y, reg, "b"),
            t(58, y, f"{value:016X}" if value is not None else "—", "ad"),
            t(204, y, note, "" if i < 2 else "m"),
            t(split - 14, y, number(value), "b as" if i < 2 else "b ac", END),
        ]

    shown = s["langs"][:7]
    rest = sum(size for _, (size, _) in s["langs"][7:])
    if rest:
        shown.append(("Other", (rest, c["dim"])))
    total = sum(size for _, (size, _) in s["langs"]) or 1
    # Some linguist colors (PowerShell #012456) vanish on the dark panel.
    shown = [(n, (size, color if luminance(color) > 0.2 or c is THEMES["light"] else c["muted"]))
             for n, (size, color) in shown]
    bar_x, bar_w = split + 138, 76
    for i, (name, (size, color)) in enumerate(shown):
        y = top + 12 + i * ROW_H
        share = size / total
        body += [
            f'<rect x="{split + 16}" y="{y - 9}" width="10" height="10" rx="2" fill="{color}"/>',
            t(split + 34, y, shorten(name, 12)),
            f'<rect x="{bar_x}" y="{y - 9}" width="{bar_w}" height="10" rx="2" fill="{c["bar"]}"/>',
            f'<rect class="bar" x="{bar_x}" y="{y - 9}" width="{max(bar_w * share, 2):.1f}" height="10" rx="2" fill="{color}" style="animation-delay:{0.2 + i * 0.1:.1f}s"/>',
            t(W - 16, y, f"{share * 100:5.1f}% {human(size):>8}", "m", ' text-anchor="end"'),
        ]

    sy = h - 32
    body += [
        f'<line x1="1" y1="{sy}" x2="{W - 1}" y2="{sy}" stroke="{c["border"]}"/>',
        t(16, sy + 21, f"{s['years']} years on GitHub  ·  NuGet packages and stable ZIPs", "m"),
        t(W - 16, sy + 21, f"Updated {s['updated']}", "m", END),
    ]
    return svg(c, h, label, body, css)


def ago(day):
    n = (dt.datetime.now(dt.timezone.utc).date() - dt.date.fromisoformat(day)).days
    for size, unit in ((365, "y"), (30, "mo"), (7, "w"), (1, "d")):
        if n >= size:
            return f"{n // size}{unit} ago"
    return "today"


def render_activity(c, s, mobile=False):
    """Render the full year on desktop and a recent window on narrow screens."""
    width, cell, pitch, gx = (MOBILE, 9, 11, 13) if mobile else (W, 12, 14, 46)
    weeks = s["weeks"][-(28 if mobile else 53):]
    repos = s["repos"]
    gy = 43 if mobile else 59
    stack_y = gy + 7 * pitch + 8
    sy = stack_y + 34 + ROW_H * max(len(repos), 1)
    h = sy if mobile else sy + 32
    css = "@keyframes ain{0%{opacity:.5}100%{opacity:1}}.w{animation:ain .5s ease-out both}"
    body = frame(c, h, "Memory Map", f"{len(weeks)} weeks", width)
    shade = [f'fill="{c["bar"]}"'] + [f'fill="{c["accent"]}" fill-opacity="{o}"' for o in (".3", ".5", ".75", "1")]
    if not mobile:
        body.append(t(514, 21, "Less", "m"))
        for level, fill in enumerate(shade):
            body.append(f'<rect x="{556 + level * pitch}" y="10" width="{cell}" height="{cell}" rx="2" {fill}/>')
        body.append(t(633, 21, "More", "m"))
        for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
            body.append(t(16, gy + row * pitch + 10, name, "m", ' style="font-size:11px"'))

    label_x = -100
    for w, week in enumerate(weeks):
        x = gx + w * pitch
        first = dt.date.fromisoformat(week[0]["date"])
        if not mobile and first.day <= 7 and x - label_x > 40 and x <= W - 30:
            body.append(t(x, gy - 7, first.strftime("%b"), "m", ' style="font-size:11px"'))
            label_x = x
        cells = []
        for d in week:
            row = (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7
            cells.append(f'<rect x="{x}" y="{gy + row * pitch}" width="{cell}" height="{cell}" rx="2" {shade[d["level"]]}/>')
        body.append(f'<g class="w" style="animation-delay:{0.2 + w * 0.02:.2f}s">' + "".join(cells) + "</g>")

    body += [
        f'<rect x="1" y="{stack_y}" width="{width - 2}" height="25" fill="{c["bar"]}"/>',
        t(14, stack_y + 17, "Call Stack", "b"),
        t(width - 14 if mobile else 558, stack_y + 17, "Release", "m", END),
    ]
    if not mobile:
        body += [t(188, stack_y + 17, "Repository ! branch", "m"),
                 t(691, stack_y + 17, "Stars", "m", END), t(W - 14, stack_y + 17, "Pushed", "m", END)]
    if not repos:
        body.append(t(14, stack_y + 42, "<no public frames>", "m"))
    for i, repo in enumerate(repos):
        y = stack_y + 42 + i * ROW_H
        name = repo["name"]
        if repo["branch"]:
            name += "!" + repo["branch"]
        if mobile:
            body += [t(14, y, shorten(name, 24), "ad"),
                     t(width - 14, y, shorten(repo["release"], 8) or "—", "b as", END)]
            continue
        addr = f"{BASE + 0x1000 * (i + 1):016X}"
        body += [
            t(14, y, f"#{i}", "m"), t(42, y, f"{addr[:8]}`{addr[8:]}", "ad"),
            t(188, y, shorten(name, 30), "b" if i == 0 else ""),
            t(558, y, shorten(repo["release"], 14) or "—", "b as", END),
            t(691, y, f"★ {repo['stars']:,}", "m", END),
            t(W - 14, y, ago(repo["pushed"]), "m", END),
        ]

    if not mobile:
        days = [d for week in weeks for d in week]
        busiest = max(days, key=lambda d: d["count"]) if days else {"date": "?", "count": 0}
        body += [
            f'<line x1="1" y1="{sy}" x2="{W - 1}" y2="{sy}" stroke="{c["border"]}"/>',
            t(14, sy + 21, f"{len(days)} days mapped  ·  busiest {busiest['date']} ({busiest['count']})", "m"),
            t(W - 14, sy + 21, "Recent public projects", "m", END),
        ]
    label = (f"Contribution calendar of the last {len(weeks)} weeks and recently pushed repositories: "
             f"{', '.join(r['name'] for r in repos) or 'none'}")
    return svg(c, h, label, body, css, width)


def render_icons(src, out):
    """Re-tile the dark-tiled icons for GitHub's dark theme; colored tiles are fine as they are."""
    stock, tile = THEMES["light"]["tile"], THEMES["dark"]["tile"]
    for icon in sorted(src.glob("*.svg")):
        doc = icon.read_text(encoding="utf-8")
        if doc.count(stock) != 1:
            continue
        (out / icon.name).write_text(doc.replace(stock, tile), encoding="utf-8")
        print(out / icon.name)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("what", choices=["header", "stats", "activity", "all", "icons"])
    p.add_argument("--out", required=True)
    p.add_argument("--user", default="0xLaileb")
    p.add_argument("--src", default="assets/icons", help="icons: directory with the stock icons")
    p.add_argument("--demo", action="store_true", help="render the live cards from built-in sample data")
    a = p.parse_args()

    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if a.what == "icons":
        return render_icons(pathlib.Path(a.src), out)

    cards = ["stats", "activity"] if a.what == "all" else [a.what]
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    data = {}
    if a.demo:
        data = demo()
    elif a.what != "header":
        if not token:
            raise SystemExit("GITHUB_TOKEN or GH_TOKEN is required")
        data = collect(a.user, token)

    render = {"header": lambda c, _, mobile: render_header(c, mobile), "stats": render_stats, "activity": render_activity}
    for card in cards:
        for name, colors in {**THEMES, "mobile": MOBILE_COLORS}.items():
            path = out / f"{card}-{name}.svg"
            path.write_text(render[card](colors, data, name == "mobile"), encoding="utf-8")
            print(path)


if __name__ == "__main__":
    main()
