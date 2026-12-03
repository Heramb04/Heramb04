"""Fetch GitHub stats with the GraphQL API and draw assets/stats.svg.

Runs daily in .github/workflows/profile.yml. Locally:
    GH_TOKEN=<token> python scripts/update_stats.py
    python scripts/update_stats.py --from-json sample.json   # no network

Only uses the standard library, so the workflow needs no installs.
"""
import argparse
import datetime as dt
import json
import os
import urllib.request
from collections import Counter
from pathlib import Path
from xml.sax.saxutils import escape

from theme import DUNE, DUSK, NEON, RULE, ROSE, SAND, window

ROOT = Path(__file__).resolve().parent.parent
LOGIN = os.environ.get("PROFILE_LOGIN", "Heramb04")
HIDE_LANGUAGES = {"Jupyter Notebook"}   # languages to leave out of the bars
TOP_LANGUAGES = 6

QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    pullRequests { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges { size node { name } }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch(token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload:
        raise SystemExit(f"GraphQL error: {payload['errors']}")
    return payload["data"]["user"]


def summarise(user: dict) -> dict:
    cc = user["contributionsCollection"]
    days = [d for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])

    longest = run = 0
    for d in days:
        run = run + 1 if d["contributionCount"] > 0 else 0
        longest = max(longest, run)
    current = 0
    tail = days[:-1] if days and days[-1]["contributionCount"] == 0 else days  # today may be empty so far
    for d in reversed(tail):
        if d["contributionCount"] == 0:
            break
        current += 1

    langs = Counter()
    stars = 0
    for repo in user["repositories"]["nodes"]:
        stars += repo["stargazerCount"]
        for e in repo["languages"]["edges"]:
            if e["node"]["name"] not in HIDE_LANGUAGES:
                langs[e["node"]["name"]] += e["size"]
    total = sum(langs.values()) or 1
    top = [(name, size / total) for name, size in langs.most_common(TOP_LANGUAGES)]

    weeks = [sum(d["contributionCount"] for d in w["contributionDays"])
             for w in cc["contributionCalendar"]["weeks"]]
    week_starts = [w["contributionDays"][0]["date"] for w in cc["contributionCalendar"]["weeks"]]
    return {
        "contributions": cc["contributionCalendar"]["totalContributions"],
        "commits": cc["totalCommitContributions"] + cc["restrictedContributionsCount"],
        "prs": user["pullRequests"]["totalCount"],
        "stars": stars,
        "repos": user["repositories"]["totalCount"],
        "followers": user["followers"]["totalCount"],
        "current_streak": current,
        "longest_streak": longest,
        "since": user["createdAt"][:4],
        "languages": top,
        "weeks": weeks,
        "week_starts": week_starts,
    }


def ts(text: str, color: str, bold: bool = False) -> str:
    weight = ' font-weight="700"' if bold else ""
    return f'<tspan fill="{color}"{weight}>{escape(text)}</tspan>'


def draw(s: dict) -> str:
    W, H = 1000, 372
    fs, lh = 14.5, 25
    cw = fs * 0.6
    body = []
    prompt = ts("~ ", DUSK) + ts("$ ", NEON)

    # Left: the numbers.
    lx, y = 34, 74
    body.append(f'<text x="{lx}" y="{y}" font-size="{fs}">{prompt}{ts("git log --since=1.year --stat", SAND)}</text>')
    rows = [
        ("contributions", f"{s['contributions']:,}", "in the last year"),
        ("commits", f"{s['commits']:,}", ""),
        ("pull requests", f"{s['prs']:,}", ""),
        ("current streak", f"{s['current_streak']}", "days" if s["current_streak"] != 1 else "day"),
        ("longest streak", f"{s['longest_streak']}", "days" if s["longest_streak"] != 1 else "day"),
        ("public repos", f"{s['repos']}", f"{s['stars']} star" + ("" if s["stars"] == 1 else "s")),
    ]
    for i, (k, v, note) in enumerate(rows):
        yy = y + 34 + i * lh
        body.append(
            f'<text x="{lx}" y="{yy}" font-size="{fs}">{ts(k.ljust(16), NEON)}'
            f'{ts(v.rjust(6), SAND, True)}{ts("  " + note if note else "", DUSK)}</text>'
        )

    # Right: languages as ASCII bars.
    rx = 548
    body.append(f'<text x="{rx}" y="{y}" font-size="{fs}">{prompt}{ts("languages --top", SAND)}</text>')
    bar_cells = 24
    for i, (name, share) in enumerate(s["languages"]):
        yy = y + 34 + i * lh
        bar_x, bar_w = rx + 13 * cw, bar_cells * cw
        body.append(f'<text x="{rx}" y="{yy}" font-size="{fs}">{ts(name[:12].ljust(13), NEON)}</text>')
        body.append(f'<rect x="{bar_x:.1f}" y="{yy - 11}" width="{bar_w:.1f}" height="12" rx="2" fill="{RULE}" opacity="0.55"/>')
        body.append(f'<rect x="{bar_x:.1f}" y="{yy - 11}" width="{bar_w * share:.1f}" height="12" rx="2" fill="{SAND}"/>')
        body.append(f'<text x="{bar_x + bar_w + 12:.1f}" y="{yy}" font-size="{fs}" fill="{DUSK}">{share * 100:.1f}%</text>')

    # Bottom: one block glyph per week, a skyline of the year.
    weeks = s["weeks"]
    top = max(weeks) or 1
    blocks = " ▁▂▃▄▅▆▇█"
    by = H - 56
    span = W - 2 * lx
    step = span / max(len(weeks), 1)
    body.append(f'<line x1="{lx}" y1="{by - 46}" x2="{W - lx}" y2="{by - 46}" stroke="{RULE}" stroke-dasharray="2 5"/>')
    glyphs = []
    for i, n in enumerate(weeks):
        level = 0 if n == 0 else 1 + round((len(blocks) - 2) * n / top)
        ch = blocks[level] if level else "▁"
        color = RULE if n == 0 else (NEON if level >= 7 else SAND if level >= 3 else DUNE)
        x = lx + i * step + (step - cw * 1.6) / 2
        glyphs.append(f'<tspan x="{x:.1f}" fill="{color}">{ch}</tspan>')
    body.append(f'<text y="{by}" font-size="{fs * 1.6:.1f}">{"".join(glyphs)}</text>')
    # Month labels under the first week of each month.
    last, last_x = None, -99.0
    for i, start in enumerate(s["week_starts"]):
        month = dt.date.fromisoformat(start).strftime("%b")
        x = lx + i * step
        if month != last and x - last_x > 40:
            body.append(f'<text x="{x:.1f}" y="{by + 22}" font-size="11" fill="{DUSK}">{month}</text>')
            last_x = x
        last = month
    body.append(f'<text x="{W - lx}" y="{by - 56}" font-size="11" fill="{DUSK}" text-anchor="end">'
                f'one bar per week, busiest: {top}</text>')
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y")
    body.append(f'<text x="{W - lx}" y="{y}" font-size="11" fill="{DUSK}" text-anchor="end">'
                f'updated {stamp}</text>')

    return window(W, H, "heramb@dubai: ~/stats", "".join(body),
                  label=f"GitHub stats for {LOGIN}: {s['contributions']} contributions in the last year")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-json", type=Path, help="raw GraphQL user object, for offline runs")
    ap.add_argument("--out", type=Path, default=ROOT / "assets" / "stats.svg")
    ap.add_argument("--placeholder", action="store_true", help="draw the card shown before the first run")
    args = ap.parse_args()
    if args.placeholder:
        msg = ts("~ ", DUSK) + ts("$ ", NEON) + ts("fetching stats... the daily workflow fills this in", SAND)
        args.out.write_text(window(1000, 140, "heramb@dubai: ~/stats",
                                   f'<text x="34" y="92" font-size="14.5">{msg}</text>',
                                   label="GitHub stats, waiting for the first workflow run"), encoding="utf-8")
        print(f"Wrote placeholder {args.out}")
        return
    if args.from_json:
        user = json.loads(args.from_json.read_text())
    else:
        token = os.environ.get("GH_TOKEN")
        if not token:
            raise SystemExit("Set GH_TOKEN (a GitHub token) or pass --from-json")
        user = fetch(token)
    args.out.write_text(draw(summarise(user)), encoding="utf-8")
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
