"""Draws assets/hero.svg: a portrait made of code characters + live contribution calendar."""
import datetime as dt
import json
import pathlib
import re
import sys
import urllib.request

USER = "ompandeyco"
ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"
LIME, INK = "#c5eb35", "#121814"
LEVELS = ["#26302a", "#4f6120", "#7b9727", "#a3c52e", LIME]
W, H, FLOOR = 1200, 828, 560  # FLOOR: where the lime half meets the dark half


def fetch_days():
    """The same public calendar shown on the profile page: [(date, count, level)]."""
    req = urllib.request.Request(
        f"https://github.com/users/{USER}/contributions", headers={"User-Agent": "readme-hero"}
    )
    html = urllib.request.urlopen(req, timeout=30).read().decode()
    cells = {}
    for tag in re.findall(r"<td[^>]*data-date=[^>]*>", html):
        attr = dict(re.findall(r'([\w-]+)="([^"]*)"', tag))
        cells[attr["id"]] = (dt.date.fromisoformat(attr["data-date"]), int(attr["data-level"]))
    days = []
    for target, text in re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>([^<]*)', html):
        if target in cells:
            n = re.match(r"\s*([\d,]+) contribution", text)
            day, level = cells[target]
            days.append((day, int(n[1].replace(",", "")) if n else 0, level))
    days.sort()
    # Stop rather than publish a broken graph if GitHub changes the page.
    if len(days) < 360 or not any(n for _, n, _ in days):
        sys.exit(f"Unexpected calendar data ({len(days)} days); keeping the old image.")
    return days


FONTS = json.loads((ASSETS / "glyphs.json").read_text())


def text(s, x, y, size, font="sans", fill=INK, anchor="start"):
    """Text as outlines, because images on GitHub cannot load web fonts."""
    f = FONTS[font]
    k = size / f["upem"]
    width = sum(f["glyphs"][c][0] for c in s) * k
    x -= {"start": 0, "middle": width / 2, "end": width}[anchor]
    out = []
    for c in s:
        adv, path = f["glyphs"][c]
        if path:
            out.append(f'<path transform="translate({x:.1f} {y}) scale({k:.4f} {-k:.4f})" d="{path}"/>')
        x += adv * k
    return f'<g fill="{fill}">{"".join(out)}</g>'


def longest_streak(days):
    best = run = 0
    for _, n, _ in days:
        run = run + 1 if n else 0
        best = max(best, run)
    return best


def render(days):
    total = sum(n for _, n, _ in days)
    active = sum(1 for _, n, _ in days if n)
    streak = longest_streak(days)
    peak = max(n for _, n, _ in days)
    portrait = (ASSETS / "portrait.txt").read_text(encoding="utf-8")

    left, top, pitch, cell = 42, 620, 21.1, 17
    first_sunday = days[0][0] - dt.timedelta(days=(days[0][0].weekday() + 1) % 7)
    grid, months, seen = [], [], None
    for day, _, level in days:
        col, row = divmod((day - first_sunday).days, 7)
        x = left + col * pitch
        grid.append(
            f'<rect x="{x:.1f}" y="{top + row * pitch:.1f}" width="{cell}" height="{cell}" rx="4" fill="{LEVELS[level]}"/>'
        )
        if row == 0 and day.month != seen:
            if months and x - months[-1][1] < 45:
                months.pop()  # a partial first month would collide with the next label
            if col < 52:
                months.append((day.strftime("%b"), x))
            seen = day.month

    label = f"Om Pandey, AI/ML engineer. {total:,} GitHub contributions in the last year."
    stats = f"{active} active days   /   {streak}-day longest streak   /   {peak} on the busiest day"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{label}">
<title>{label}</title>
<clipPath id="card"><rect width="{W}" height="{H}" rx="28"/></clipPath>
<g clip-path="url(#card)">
<rect width="{W}" height="{FLOOR}" fill="{LIME}"/>
<g transform="translate(560 0)">{portrait}</g>
<rect y="{FLOOR}" width="{W}" height="{H - FLOOR}" fill="{INK}"/>
{text("Om Pandey, AI/ML engineer", 42, 66, 25)}
{text(f"{total:,}", 34, 390, 250, "serif")}
{text("contributions in the last year", 42, 486, 50, "serif")}
{"".join(text(name, x, top - 14, 15, fill="#8f9b92") for name, x in months)}
{"".join(grid)}
{text(stats, 42, 800, 19, fill="#dfe6dc")}
</g>
</svg>
"""


if __name__ == "__main__":
    (ASSETS / "hero.svg").write_text(render(fetch_days()), encoding="utf-8")
