"""Read the numbers from GitHub and draw the live part of the README.

Runs once a day in GitHub Actions (see .github/workflows/profile.yml):

    python scripts/stats.py --user het2576 --out dist

Needs GITHUB_TOKEN in the environment.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import board  # noqa: E402


def gql(query: str, variables: dict, token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = json.load(resp)
    if payload.get("errors"):
        raise RuntimeError(json.dumps(payload["errors"], indent=2))
    return payload["data"]


def views(user: str) -> int:
    """Visits counted so far. The counting is done by an invisible image at
    the end of the README, which counts a visit and then rests for half an
    hour, so refreshing the page adds nothing. Here the number is only read.
    If the counter can't be reached, the last number that was drawn stays."""
    seen = [0]
    for url, read in ((f"https://abacus.jasoncameron.dev/get/{user}/profile", lambda t: json.loads(t)["value"]),
                      (f"https://raw.githubusercontent.com/{user}/{user}/output/views.txt", int)):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "profile-stats"}), timeout=30) as resp:
                seen.append(int(read(resp.read().decode())))
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"no number from {url}: {e}", file=sys.stderr)
    return max(seen)


PROFILE_Q = """
query($login: String!, $after: String) {
  user(login: $login) {
    pullRequests { totalCount }
    contributionsCollection { contributionYears }
    repositories(first: 100, after: $after, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        languages(first: 12, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
  }
}"""


LEVELS = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]


def snake_route(svg: Path) -> list[tuple[int, int]]:
    """The way of the snake's head, square by square, as (week, weekday), read
    from the picture that github.com/Platane/snk draws. Empty if there is none."""
    if not svg.is_file():
        return []
    block = re.search(r"@keyframes s0\{(.*?\})\}", svg.read_text())
    stops = [(float(p), round(float(x) / 16), round(float(y) / 16))
             for ps, x, y in re.findall(r"([\d.%,]+)\{transform:translate\((-?[\d.]+)(?:px)?,(-?[\d.]+)(?:px)?\)\}", block.group(1) if block else "")
             for p in ps.replace("%", "").split(",")]
    route = []
    for _, x, y in sorted(stops, key=lambda s: s[0]):          # only the corners are given
        while route and route[-1] != (x, y):
            a, b = route[-1]
            route.append((a + (x > a) - (x < a), b) if x != a else (a, b + (y > b) - (y < b)))
        route = route or [(x, y)]
    return route


def fetch(user: str, token: str) -> dict:
    repos, after, base = [], None, None
    while True:
        data = gql(PROFILE_Q, {"login": user, "after": after}, token)["user"]
        base = base or data
        repos += data["repositories"]["nodes"]
        page = data["repositories"]["pageInfo"]
        if not page["hasNextPage"]:
            break
        after = page["endCursor"]

    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    years = sorted(base["contributionsCollection"]["contributionYears"])
    part = ("contributionCalendar { totalContributions weeks { contributionDays "
            "{ date contributionCount contributionLevel } } }")
    fields = [f'y{y}: contributionsCollection(from: "{y}-01-01T00:00:00Z", to: "{min(f"{y}-12-31T23:59:59Z", now)}") {{ {part} }}'
              for y in years]
    # the default range is the last 12 months, like the number on the profile page
    cal = gql("query($login: String!) { user(login: $login) { last: contributionsCollection { " + part + " } "
              + " ".join(fields) + " } }", {"login": user}, token)["user"]

    days = {}
    for y in years:
        weeks = cal[f"y{y}"]["contributionCalendar"]["weeks"]
        days.update({d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]})
    langs: dict[str, int] = {}
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
    today = dt.datetime.now(dt.timezone.utc).date()
    cur, best = streaks(days, today)
    # the shade of every day in the graph, exactly as GitHub grades it on the profile page
    levels = {d["date"]: LEVELS.index(d["contributionLevel"]) for w in cal["last"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]}
    return {"today": today, "streak": cur, "longest": best, "year": cal["last"]["contributionCalendar"]["totalContributions"],
            "all": sum(cal[f"y{y}"]["contributionCalendar"]["totalContributions"] for y in years),
            "prs": base["pullRequests"]["totalCount"], "stars": sum(r["stargazerCount"] for r in repos),
            "languages": langs, "levels": levels}


def streaks(days: dict[str, int], today: dt.date) -> tuple[int, int]:
    """Current and longest run of days with contributions. A quiet *today*
    does not end the current run until the day is over."""
    counts = {dt.date.fromisoformat(k): v for k, v in days.items()}
    one = dt.timedelta(days=1)
    cur, d = 0, today if counts.get(today, 0) else today - one
    while counts.get(d, 0) > 0:
        cur, d = cur + 1, d - one
    best = run = 0
    prev = None
    for day in sorted(counts):
        if counts[day] > 0:
            run = run + 1 if prev is not None and day - prev == one else 1
            best = max(best, run)
            prev = day
        else:
            prev = None
    return cur, max(best, cur)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", default=os.environ.get("GITHUB_REPOSITORY_OWNER", "het2576"))
    ap.add_argument("--out", default="dist")
    ap.add_argument("--snake", default="snake.svg", help="picture by Platane/snk, for the way of the snake")
    args = ap.parse_args()
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("GITHUB_TOKEN is not set", file=sys.stderr)
        return 1
    data = fetch(args.user, token)
    data["views"] = views(args.user)
    data["route"] = snake_route(Path(args.snake))
    board.draw(data, Path(args.out))
    (Path(args.out) / "views.txt").write_text(str(data["views"]))
    print(f'streak {data["streak"]} (longest {data["longest"]}), {data["year"]} contributions in the last year', file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
