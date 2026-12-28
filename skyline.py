"""Draw the last 30 days of GitHub contributions. Run with python3 -B skyline.py."""

import json
import subprocess
from datetime import UTC, date, datetime, timedelta
from pathlib import Path


def month(days, end):
    dates = [end - timedelta(days=i) for i in reversed(range(30))]
    if not all(d in days for d in dates):
        raise ValueError("Incomplete contribution calendar")
    return {d: days[d] for d in dates}


def stamp(day):
    return f"{day:%b} {day.day}"


def summary(days, year):
    total = sum(days.values())
    active = sum(v > 0 for v in days.values())
    peak = max(days.values())
    return (
        f"{min(days):%b %d, %Y} to {max(days):%b %d, %Y}: "
        f"{total:,} contribution{'s' if total != 1 else ''} over {active} active "
        f"day{'s' if active != 1 else ''}. Daily high: {peak:,}. Past year: {year:,}."
    )


def building(day, n, peak, x, bottom, width):
    label = f'<g data-day="{day}" data-count="{n}"><title>{day}: {n}</title>'
    if not n:
        return label + f'<path d="M{x},{bottom}h{width}" stroke="#908caa" stroke-width="2"/></g>'
    # Square-root scaling keeps one-contribution days visible next to big pushes.
    height = max(3, round(84 * (n / peak) ** 0.5))
    y = bottom - height
    color = "#f6c177" if n == peak else ("#ebbcba" if n * 2 >= peak else "#c4a7e7")
    windows = []
    for row in range(5, height - 1, 5):
        for col in range(3, width - 2, 4):
            if (row * 3 + col * 7 + day.day) % 11 < 7:
                windows.append(f"M{col},{row}h2v2h-2z")
    return (
        f'{label}<g class="tower" transform="translate({x} {y})">'
        f'<rect width="{width}" height="{height}" fill="{color}"/>'
        f'<path d="M{width - 3},2h3v{height - 2}h-3z" fill="#191724" opacity=".24"/>'
        f'<path d="{"".join(windows)}" fill="#26233a"/></g></g>'
    )


def render(days, year, compact=False):
    width, height, step = (392, 284, 12) if compact else (784, 216, 24)
    bottom = height - 40
    peak = max(days.values())
    stats = (
        ("Last 30 days", sum(days.values()), "#c4a7e7"),
        ("Active days", sum(n > 0 for n in days.values()), "#9ccfd8"),
        ("Daily high", peak, "#f6c177"),
        ("Past year", year, "#ebbcba"),
    )
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<title>GitHub contribution skyline</title>',
        f'<desc>{summary(days, year)}</desc>',
        '<rect width="100%" height="100%" rx="12" fill="#191724"/>',
        '<g font-family="ui-monospace, SFMono-Regular, Consolas, monospace" font-size="16" fill="#e0def4">',
    ]
    columns = 2 if compact else 4
    for i, (label, value, color) in enumerate(stats):
        x = width // columns * (i % columns) + 98
        y = (i // columns) * 68 + 28
        lines.append(
            f'<g text-anchor="middle"><text x="{x}" y="{y}">{label}</text>'
            f'<text x="{x}" y="{y + 36}" fill="{color}" font-size="32" font-weight="700">{value:,}</text></g>'
        )
    left = (width - step * len(days)) // 2
    for i, (day, n) in enumerate(days.items()):
        x = left + i * step + 1
        lines.append(building(day, n, peak, x, bottom, step - (2 if compact else 4)))
    for day, x, anchor in [(min(days), left, "start"), (max(days), width - left, "end")]:
        lines.append(f'<text x="{x}" y="{height - 13}" text-anchor="{anchor}">{stamp(day)}</text>')
    lines.append('</g></svg>')
    return "\n".join(lines) + "\n"


def update_readme(text, alt):
    start, stop = "<!-- skyline -->", "<!-- /skyline -->"
    if text.count(start) != 1 or text.count(stop) != 1 or text.index(start) > text.index(stop):
        raise ValueError("Expected one skyline section in README.md")
    return (
        text.split(start)[0] + start + '\n<p><picture>\n'
        '  <source media="(max-width: 650px), (min-width: 768px) and (max-width: 960px)" srcset="assets/skyline-small.svg">\n'
        f'  <img src="assets/skyline.svg" width="100%" alt="{alt}">\n'
        '</picture></p>\n' + stop + text.split(stop)[1]
    )


def validate(days, total, today):
    if (not 365 <= len(days) <= 367
            or max(days) not in (today, today - timedelta(days=1))
            or (max(days) - min(days)).days + 1 != len(days)
            or any(type(n) is not int or n < 0 for n in days.values())
            or sum(days.values()) != total):
        raise ValueError("Invalid, incomplete or stale GitHub calendar")


def main():
    query = """query {
      user(login: "Katchowski") {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks { contributionDays { date contributionCount } }
          }
        }
      }
    }"""
    data = subprocess.check_output(
        ["gh", "api", "graphql", "-f", f"query={query}"], timeout=45
    )
    calendar = json.loads(data)["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = {
        date.fromisoformat(day["date"]): day["contributionCount"]
        for week in calendar["weeks"] for day in week["contributionDays"]
    }
    yearly = calendar["totalContributions"]
    validate(days, yearly, datetime.now(UTC).date())
    recent = month(days, max(days))
    alt = summary(recent, yearly)
    readme = Path("README.md")
    updated = update_readme(readme.read_text(encoding="utf-8"), alt)
    assets = Path("assets")
    assets.mkdir(exist_ok=True)
    for filename, compact in [("skyline.svg", False), ("skyline-small.svg", True)]:
        (assets / filename).write_text(render(recent, yearly, compact), encoding="utf-8")
    readme.write_text(updated, encoding="utf-8")
    print(alt)


if __name__ == "__main__":
    main()
