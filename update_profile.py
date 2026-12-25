"""Draw dark_mode.svg and light_mode.svg from live GitHub stats. Standard library only.

Local run: ACCESS_TOKEN=$(gh auth token) python3 update_profile.py
"""
import json
import os
import urllib.request
from calendar import monthrange
from datetime import date
from html import escape
from pathlib import Path

HERE = Path(__file__).parent
WIDTH = 56  # characters in the right-hand column

THEMES = {
    "dark": dict(bg="#0d1117", border="#30363d", art="#8b949e", head="#58a6ff", key="#ffa657",
                 text="#c9d1d9", dim="#484f58"),
    "light": dict(bg="#ffffff", border="#d0d7de", art="#57606a", head="#0969da", key="#953800",
                  text="#24292f", dim="#afb8c1"),
}

STATS = """query($id: ID!) { viewer {
  createdAt followers { totalCount }
  repositories(first: 100, ownerAffiliations: OWNER) { totalCount nodes {
    isFork isPrivate stargazerCount
    defaultBranchRef { target { ... on Commit { history(author: {id: $id}) { totalCount } } } }
  } }
  repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, PULL_REQUEST, REPOSITORY]) { totalCount }
} }"""


def query(text, **variables):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": text, "variables": variables}).encode(),
        {"Authorization": f"Bearer {os.environ['ACCESS_TOKEN']}"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        body = json.load(response)
    if body.get("errors"):
        raise RuntimeError(body["errors"])
    return body["data"]


def fetch():
    me = query(STATS, id=query("{ viewer { id } }")["viewer"]["id"])["viewer"]
    # shortcut: first 100 repos only, page the repositories query once the account passes 100
    repos = me["repositories"]["nodes"]
    if not any(r["isPrivate"] for r in repos):
        raise SystemExit("ACCESS_TOKEN sees no private repos, so the stats would be wrong. Give it access to all repositories.")
    return dict(
        joined=date.fromisoformat(me["createdAt"][:10]), repos=me["repositories"]["totalCount"],
        contributed=me["repositoriesContributedTo"]["totalCount"], followers=me["followers"]["totalCount"],
        stars=sum(r["stargazerCount"] for r in repos),
        commits=sum(r["defaultBranchRef"]["target"]["history"]["totalCount"]
                    for r in repos if not r["isFork"] and r["defaultBranchRef"]),  # empty repos have no branch
    )


def elapsed(start, end):
    months = (end.year - start.year) * 12 + end.month - start.month - (end.day < start.day)
    year, month = divmod(start.year * 12 + start.month - 1 + months, 12)
    anniversary = date(year, month + 1, min(start.day, monthrange(year, month + 1)[1]))
    parts = (months // 12, "year"), (months % 12, "month"), ((end - anniversary).days, "day")
    return ", ".join(f"{n} {unit}{'s' * (n != 1)}" for n, unit in parts if n) or "0 days"


def row(key, value, width=WIDTH):
    dots = "." * (width - len(key) - len(value) - 3)
    return [("key", f"{key}: "), ("dim", f"{dots} "), ("text", value)]


def heading(label):
    return [("head", label + " "), ("dim", "─" * (WIDTH - len(label) - 1))]


def card(s):
    pair = lambda a, b: row(*a, 30) + [("dim", " | ")] + row(*b, 23)
    return [
        heading("manfred@github"),
        [],
        row("OS", "macOS"),
        row("Uptime", elapsed(s["joined"], date.today()) + " on GitHub"),
        row("Host", "Pura Vida AI Labs (pre-launch)"),
        row("Kernel", "Senior Program & Project Manager"),
        row("IDE", "Claude Code, Codex, Cursor"),
        [],
        row("Languages.Programming", "TypeScript, Swift, Python"),
        row("Languages.Real", "English, Spanish, Portuguese"),
        row("Focus", "Incident response, AI operations"),
        [],
        heading("─ Contact"),
        row("LinkedIn", "in/manfred-johanningv"),
        [],
        heading("─ GitHub Stats"),
        pair(("Repos", f"{s['repos']} {{Contributed: {s['contributed']}}}"), ("Stars", f"{s['stars']:,}")),
        pair(("Commits", f"{s['commits']:,}"), ("Followers", f"{s['followers']:,}")),
    ]


def svg(theme, lines, portrait):
    art = "\n".join(
        f'<text x="25" y="{40 + 15 * i}" fill="{theme["art"]}" xml:space="preserve">{escape(line)}</text>'
        for i, line in enumerate(portrait))
    info = "\n".join(
        f'<text x="390" y="{45 + 21 * i}" xml:space="preserve">'
        + "".join(f'<tspan fill="{theme[color]}">{escape(text)}</tspan>' for color, text in line) + "</text>"
        for i, line in enumerate(lines) if line)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="840" height="500" viewBox="0 0 840 500" font-family="Consolas, Menlo, monospace" font-size="13px">
<rect x="0.5" y="0.5" width="839" height="499" rx="10" fill="{theme['bg']}" stroke="{theme['border']}"/>
{art}
{info}
</svg>
"""


def selfcheck(lines, portrait):
    assert elapsed(date(2026, 7, 12), date(2026, 12, 24)) == "5 months, 12 days"
    assert elapsed(date(2024, 1, 31), date(2025, 3, 1)) == "1 year, 1 month, 1 day"
    assert elapsed(date(2024, 2, 29), date(2024, 2, 29)) == "0 days"
    for line in lines:  # every row is justified to the full column
        assert not line or sum(len(text) for _, text in line) == WIDTH, line
    assert len(portrait) <= 30 and max(map(len, portrait)) <= 45, "portrait overflows its panel"


if __name__ == "__main__":
    stats = fetch()
    print(stats)
    lines, portrait = card(stats), (HERE / "portrait.txt").read_text().splitlines()
    selfcheck(lines, portrait)
    for name, theme in THEMES.items():
        (HERE / f"{name}_mode.svg").write_text(svg(theme, lines, portrait), encoding="utf-8")
