"""SVG charts, shields.io badge files and the data branch README, from the summary built by ``ghcr_stats``.

Every chart comes in a light and a dark file with a transparent background: GitHub chooses with ``<picture>``, MkDocs
Material with the ``#only-light`` / ``#only-dark`` suffixes. The series colours pass the colour-blindness check on
white and on GitHub's dark surface. Loaded as images the charts have no hover; the ``<title>`` elements serve whoever
opens the file, and the data branch README carries the same numbers as a table.
"""

from __future__ import annotations

import json
import math
from datetime import date, timedelta
from xml.sax.saxutils import escape

THEMES = {
    "light": {"text": "#1f2328", "muted": "#59636e", "grid": "#d8dee4", "axis": "#8c959f", "blue": "#257de0", "orange": "#f47230", "violet": "#6a4ce2"},
    "dark": {"text": "#f0f6fc", "muted": "#9198a1", "grid": "#2f353d", "axis": "#656c76", "blue": "#338ced", "orange": "#e76624", "violet": "#9887ef"},
}
FONT = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
WIDTH = 760
#: The README shows two charts side by side, each about 405px wide on GitHub: drawn 480 wide, their 11px text stays
#: above 9px. The compact charts leave out the release dates of the version chart and break the subtitles in two.
COMPACT_WIDTH = 480


def _text(x: float, y: float, value: str, fill: str, *, size: int = 12, anchor: str = "start", weight: int = 400) -> str:
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{fill}">{escape(value)}</text>'


def _line(x1: float, y1: float, x2: float, y2: float, stroke: str) -> str:
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="1"/>'


def _document(height: int, title: str, body: list[str], width: int = WIDTH) -> str:
    head = f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}" font-family="{FONT}">'
    return "\n".join([head, f"<title>{escape(title)}</title>", *body, "</svg>"]) + "\n"


def _ticks(maximum: float, count: int = 4) -> list[int]:
    """Round, integer ticks from zero to at least ``maximum``."""
    raw = max(maximum, 1) / count
    power = 10 ** math.floor(math.log10(raw)) if raw >= 1 else 1
    step = max(1, int(next(factor * power for factor in (1, 2, 2.5, 5, 10) if factor * power >= raw)))
    return list(range(0, step * math.ceil(max(maximum, 1) / step) + 1, step))


def _bar(x: float, y: float, width: float, height: float, fill: str, *, end: str | None, opacity: float = 1, title: str = "") -> str:
    """A bar square at the baseline; ``end`` rounds its data end (``"right"`` or ``"top"``)."""
    radius = min(4.0, width / 2, height / 2)
    if end == "right":
        path = f"M{x:.1f},{y:.1f}h{width - radius:.1f}q{radius:.1f},0 {radius:.1f},{radius:.1f}v{height - 2 * radius:.1f}q0,{radius:.1f} -{radius:.1f},{radius:.1f}h-{width - radius:.1f}z"
    elif end == "top":
        path = f"M{x:.1f},{y + height:.1f}v-{height - radius:.1f}q0,-{radius:.1f} {radius:.1f},-{radius:.1f}h{width - 2 * radius:.1f}q{radius:.1f},0 {radius:.1f},{radius:.1f}v{height - radius:.1f}z"
    else:
        path = f"M{x:.1f},{y:.1f}h{width:.1f}v{height:.1f}h-{width:.1f}z"
    hover = f"<title>{escape(title)}</title>" if title else ""
    return f'<path d="{path}" fill="{fill}" fill-opacity="{opacity}">{hover}</path>'


def _day(value: str, year: bool = False) -> str:
    return date.fromisoformat(value).strftime("%d %b %Y" if year else "%d %b")


def _axis_day(value: str, span: int) -> str:
    """Axis label: past a year, «05 Nov» would name two different days, so the month carries its year."""
    return date.fromisoformat(value).strftime("%b %Y") if span > 365 else _day(value)


#: Ink for a number drawn on a coloured bar, besides white: GitHub's dark surface, so both themes share it.
INK = "#0d1117"
#: Width of one character, in ems, of the semibold sans-serif fonts of ``FONT``; a little wide, so a number judged to
#: fit a bar does. No font is measured: the file is drawn without a browser, and the reader's font decides.
_CHAR_EMS = {",": 0.32, ".": 0.32, " ": 0.3}
_DIGIT_EMS = 0.62


def text_width(value: str, size: float) -> float:
    """Upper estimate of the drawn width of ``value`` at ``size`` px."""
    return sum(_CHAR_EMS.get(char, _DIGIT_EMS) for char in value) * size


def _luminance(colour: str) -> float:
    channels = [int(colour[index : index + 2], 16) / 255 for index in (1, 3, 5)]
    red, green, blue = (value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in channels)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(first: str, second: str) -> float:
    """WCAG contrast ratio of two ``#rrggbb`` colours."""
    light, dark = sorted((_luminance(first), _luminance(second)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


def ink_on(fill: str) -> str:
    """White or ``INK``, whichever reads better on ``fill``."""
    return max(("#ffffff", INK), key=lambda ink: contrast(fill, ink))


LABEL_SIZE, LABEL_PAD = 11, 5


def fits_inside(value: int, width: float) -> bool:
    """A segment ``width`` px wide holds its number, with ``LABEL_PAD`` on either side."""
    return text_width(f"{value:,}", LABEL_SIZE) + 2 * LABEL_PAD <= width


def _segments(band: dict) -> list[tuple[int, str, str]]:
    return [segment for segment in ((band["release_image"], "blue", "release image"), (band["nightly_and_other"], "orange", "nightly and other")) if segment[0] > 0]


def _drawn(segments: list[tuple[int, str, str]], scale: float) -> list[float]:
    """Drawn width of each segment: a 2px surface gap follows every segment but the last."""
    return [max(1.0, value * scale - (0 if position == len(segments) - 1 else 2)) for position, (value, _, _) in enumerate(segments)]


def _beside(band: dict, scale: float) -> tuple[str, list[bool]]:
    """What a bar shows to its right: its total, then the number of each segment too narrow to hold it.

    Returns the total and, per segment, whether its number goes beside. A bar of one segment shows its number once,
    beside: the total is that number.
    """
    segments = _segments(band)
    if len(segments) < 2:
        return f"{band['downloads']:,}", [False] * len(segments)
    return f"{band['downloads']:,}", [not fits_inside(value, width) for (value, _, _), width in zip(segments, _drawn(segments, scale), strict=True)]


def _beside_width(band: dict, total: str, narrow: list[bool]) -> float:
    # the total, then for each narrow segment a 10px gap, an 8px swatch, 3px and its number
    return text_width(total, 12) + sum(21 + text_width(f"{value:,}", LABEL_SIZE) for (value, _, _), out in zip(_segments(band), narrow, strict=True) if out)


def version_scale(rows: list[dict], left: float, room: float, width: int = WIDTH) -> float:
    """Pixels per download: the longest bar fills ``room``, unless what some bar shows beside it would pass ``width``.

    A smaller scale can push a number out of its segment and lengthen what is beside, so it is settled in a few rounds.
    """
    scale = room / max(1, max(band["downloads"] for band in rows))
    for _ in range(8):
        needed = min(((width - left - 8 - _beside_width(band, *_beside(band, scale))) / band["downloads"] for band in rows if band["downloads"]), default=scale)
        if needed >= scale:
            break
        scale = needed
    return scale


def by_version_height(bands: list[dict], compact: bool = False) -> int:
    return (100 if compact else 84) + 32 * len(bands) + 4


def by_version_svg(bands: list[dict], as_of: str, theme: str, *, compact: bool = False, height: int = 0) -> str:
    """``compact``: ``COMPACT_WIDTH`` wide, no release dates; ``height``, if taller than the bars need, leaves room below."""
    colour = THEMES[theme]
    rows = list(reversed(bands))  # newest release on top
    width = COMPACT_WIDTH if compact else WIDTH
    left, right, top, step, thick = (110 if compact else 150), 70, (100 if compact else 84), 32, 18
    height = max(height, by_version_height(rows, compact))
    scale = version_scale(rows, left, width - left - right, width)
    total = sum(band["downloads"] for band in rows)
    title = f"Container image downloads by version, as of {_day(as_of, True)}"
    lines = [f"{total:,} downloads as of {_day(as_of, True)}.", "A version keeps everything published until the next one."]
    body = [_text(0, 18, "Downloads by version", colour["text"], size=16, weight=600)]
    body += [_text(0, 38 + 16 * index, line, colour["muted"]) for index, line in enumerate(lines)] if compact else [_text(0, 38, " ".join(lines), colour["muted"])]
    legend_x, legend_y = 0, top - 32
    for label, key, advance in (("Release image", "blue", 130), ("Nightly and other", "orange", 0)):
        body.append(f'<rect x="{legend_x}" y="{legend_y}" width="10" height="10" rx="2" fill="{colour[key]}"/>')
        body.append(_text(legend_x + 16, legend_y + 9, label, colour["muted"]))
        legend_x += advance
    for index, band in enumerate(rows):
        y = top + step * index
        body.append(_text(left - 10, y + 13, band["band"], colour["text"], anchor="end", weight=600))
        if band["released"] and not compact:
            body.append(_text(0, y + 13, _day(band["released"], True), colour["muted"], size=11))
        segments = _segments(band)
        shown, narrow = _beside(band, scale)
        x = float(left)
        for position, ((value, key, label), drawn, out) in enumerate(zip(segments, _drawn(segments, scale), narrow, strict=True)):
            last = position == len(segments) - 1
            body.append(_bar(x, y, drawn, thick, colour[key], end="right" if last else None, title=f"{band['band']} · {label}: {value:,}"))
            if len(segments) > 1 and not out:
                body.append(_text(x + drawn / 2, y + 13, f"{value:,}", ink_on(colour[key]), size=LABEL_SIZE, anchor="middle", weight=600))
            x += value * scale
        x = max(x, left) + 8
        body.append(_text(x, y + 13, shown, colour["text"]))
        x += text_width(shown, 12)
        for (value, key, _), out in zip(segments, narrow, strict=True):
            if out:
                body.append(f'<rect x="{x + 10:.1f}" y="{y + 5}" width="8" height="8" rx="2" fill="{colour[key]}"/>')
                body.append(_text(x + 21, y + 13, f"{value:,}", colour["muted"], size=LABEL_SIZE))
                x += 21 + text_width(f"{value:,}", LABEL_SIZE)
    body.append(_line(left, top - 6, left, top + step * len(rows) - 8, colour["axis"]))
    return _document(height, title, body, width)


def _release_days(releases: dict[str, dict]) -> dict[str, str]:
    days: dict[str, str] = {}
    for release in releases.values():
        published = release["published_at"][:10]
        days[release["version"]] = min(published, days.get(release["version"], published))
    return days


def daily_svg(daily: list[dict], releases: dict[str, dict], theme: str, *, compact: bool = False, height: int = 300) -> str:
    """``compact``: ``COMPACT_WIDTH`` wide, subtitle on two lines; ``height`` lets it match the version chart beside it."""
    colour = THEMES[theme]
    rows = daily  # the whole history: no threshold until it gets hard to read
    first, last = date.fromisoformat(rows[0]["date"]), date.fromisoformat(rows[-1]["date"])
    count = (last - first).days + 1  # a missed stretch stays an empty gap
    width = COMPACT_WIDTH if compact else WIDTH
    left, right, top, bottom = 40, 6, (100 if compact else 84), 28
    plot_w, plot_h = width - left - right, height - top - bottom
    ticks = _ticks(max(int(row["downloads"]) for row in rows))
    base = top + plot_h
    slot = plot_w / count
    thick = max(1.0, min(24.0, slot - 2))

    def centre(day: str) -> float:
        return left + ((date.fromisoformat(day) - first).days + 0.5) * slot

    title = f"Container image downloads per day, {_day(rows[0]['date'], True)} to {_day(rows[-1]['date'], True)}"
    note = "The lighter last bar is the day still open." if rows[-1]["complete"] != "yes" else ""
    span = f"{_day(rows[0]['date'], True)} – {_day(rows[-1]['date'], True)}."
    body = [_text(0, 18, "Downloads per day", colour["text"], size=16, weight=600)]
    if compact:
        body.append(_text(0, 38, span, colour["muted"]))
        body.append(_text(0, 54, "Vertical lines: releases." + (" Lighter last bar: the day still open." if note else ""), colour["muted"]))
    else:
        body.append(_text(0, 38, f"{span} Vertical lines mark releases. {note}", colour["muted"]))
    for tick in ticks:
        y = base - tick / ticks[-1] * plot_h
        body.append(_line(left, y, width - right, y, colour["axis"] if tick == 0 else colour["grid"]))
        body.append(_text(left - 6, y + 4, f"{tick:,}", colour["muted"], size=11, anchor="end"))

    previous_x, level = -1000.0, 0
    for version, day in sorted(_release_days(releases).items(), key=lambda item: item[1]):
        if not first <= date.fromisoformat(day) <= last:
            continue
        x = centre(day) - slot / 2
        level = 1 - level if x - previous_x < 44 else 0
        previous_x = x
        label_y = top - 22 + 13 * level
        body.append(_line(x, label_y + 3, x, base, colour["axis"]))
        body.append(_text(x + 4, label_y, version, colour["text"], size=11))

    complete = [row for row in rows if row["complete"] == "yes"]
    labelled = {max(complete, key=lambda row: int(row["downloads"]))["date"], complete[-1]["date"]} if complete else set()
    for row in rows:
        value = int(row["downloads"])
        bar_h = value / ticks[-1] * plot_h
        x = centre(row["date"]) - thick / 2
        open_day = row["complete"] != "yes"
        if value:
            body.append(_bar(x, base - bar_h, thick, bar_h, colour["blue"], end="top", opacity=0.45 if open_day else 1, title=f"{_day(row['date'], True)}: {value:,}{' (day still open)' if open_day else ''}"))
        if row["date"] in labelled:
            body.append(_text(min(centre(row["date"]), width - 16), base - bar_h - 5, f"{value:,}", colour["text"], size=11, anchor="middle"))

    every = max(1, math.ceil(count / (5 if compact else 8)))
    for offset in range(count - 1, -1, -every):
        day = (first + timedelta(days=offset)).isoformat()
        body.append(_text(min(centre(day), width - 20), height - 10, _axis_day(day, count), colour["muted"], size=11, anchor="middle"))
    return _document(height, title, body, width)


def cumulative_downloads(daily: list[dict], total: int) -> list[tuple[str, int]]:
    """Walk back from today's total through the daily counts, as far as the days are contiguous."""
    points, running, following = [], total, None
    for row in reversed(daily):
        day = date.fromisoformat(row["date"])
        if following is not None and (following - day).days != 1:
            break
        points.append((row["date"], running))
        running -= int(row["downloads"])
        following = day
    return list(reversed(points))


def stars_and_downloads_svg(daily: list[dict], total: int, stars: list[dict], theme: str) -> str:
    """Two panels on one time axis: stars and downloads have different scales, so never two axes on one plot."""
    colour = THEMES[theme]
    downloads = cumulative_downloads(daily, total)
    days = [day for day, _ in downloads]
    starred, running = {row["date"]: int(row["cumulative"]) for row in stars}, 0
    for row in stars:
        if row["date"] < days[0]:
            running = int(row["cumulative"])
    star_points = []
    for day in days:
        running = starred.get(day, running)
        star_points.append((day, running))

    left, right, panel, height = 40, 52, 96, 340
    plot_w = WIDTH - left - right
    title = f"GitHub stars and image downloads, {_day(days[0], True)} to {_day(days[-1], True)}"
    body = [_text(0, 18, "Stars and downloads", colour["text"], size=16, weight=600), _text(0, 38, f"Cumulative, {_day(days[0], True)} – {_day(days[-1], True)}. Each panel has its own scale.", colour["muted"])]

    def x_of(position: int) -> float:
        return left + (plot_w * position / (len(days) - 1) if len(days) > 1 else plot_w / 2)

    for heading, points, key, top in (("GitHub stars", star_points, "violet", 72), ("Image downloads", downloads, "blue", 208)):
        base = top + panel
        ticks = _ticks(max(value for _, value in points), 3)
        body.append(_text(0, top - 10, heading, colour["text"], weight=600))
        for tick in ticks:
            y = base - tick / ticks[-1] * panel
            body.append(_line(left, y, WIDTH - right, y, colour["axis"] if tick == 0 else colour["grid"]))
            body.append(_text(left - 6, y + 4, f"{tick:,}", colour["muted"], size=11, anchor="end"))
        coordinates = [(x_of(position), base - value / ticks[-1] * panel) for position, (_, value) in enumerate(points)]
        trace = " ".join(f"{x:.1f},{y:.1f}" for x, y in coordinates)
        body.append(f'<polygon points="{coordinates[0][0]:.1f},{base} {trace} {coordinates[-1][0]:.1f},{base}" fill="{colour[key]}" fill-opacity="0.1"/>')
        body.append(f'<polyline points="{trace}" fill="none" stroke="{colour[key]}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
        end_x, end_y = coordinates[-1]
        body.append(f'<circle cx="{end_x:.1f}" cy="{end_y:.1f}" r="4" fill="{colour[key]}"><title>{escape(heading)}: {points[-1][1]:,}</title></circle>')
        body.append(_text(end_x + 9, end_y + 4, f"{points[-1][1]:,}", colour["text"], weight=600))

    every = max(1, math.ceil(len(days) / 8))
    for position in range(len(days) - 1, -1, -every):
        body.append(_text(x_of(position), height - 12, _axis_day(days[position], len(days)), colour["muted"], size=11, anchor="middle"))
    return _document(height, title, body)


def compact(value: int) -> str:
    """4200 -> «4.2k», rounded down so a badge never overstates."""
    if value < 1000:
        return str(value)
    for size, suffix in ((1_000_000, "M"), (1000, "k")):
        if value >= size:
            return f"{math.floor(value / size * 10) / 10:g}{suffix}"
    return str(value)


def badge_json(label: str, message: str) -> str:
    """shields.io «endpoint» schema: https://shields.io/badges/endpoint-badge"""
    payload = {"schemaVersion": 1, "label": label, "message": message, "color": "257de0", "namedLogo": "docker", "logoColor": "white", "cacheSeconds": 3600}
    return json.dumps(payload, indent=2) + "\n"


def _picture(name: str, alt: str) -> str:
    return f'<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="svg/{name}-dark.svg">\n  <img alt="{alt}" src="svg/{name}-light.svg">\n</picture>\n'


def data_readme(summary: dict) -> str:
    lines = [
        "# LibreFolio download statistics",
        "",
        "Generated by `scripts/download_stats/` on the code branches. This branch holds data only: do not edit it by hand.",
        "",
        f"Reading of **{summary['date']}**: **{summary['total']:,}** downloads of `ghcr.io/librefolio/librefolio`.",
        "Downloads are the ones GitHub counts.",
        "",
        _picture("downloads-by-version", "Downloads by version"),
        _picture("downloads-daily", "Downloads per day"),
    ]
    if summary["stars"]:
        lines.append(_picture("stars-and-downloads", "Stars and downloads"))
    lines += ["| Version | Released | Downloads | Release image | Nightly and other |", "|---|---|---:|---:|---:|"]
    for band in reversed(summary["bands"]):
        lines.append(f"| {band['band']} | {band['released'] or '–'} | {band['downloads']:,} | {band['release_image']:,} | {band['nightly_and_other']:,} |")
    lines += ["", "Files: `data/daily.csv` (per day), `data/by_tag.csv` (per reading and tag), `data/by_band.csv` (per reading and version), `data/versions.csv` (last counter of every manifest)."]
    return "\n".join(lines) + "\n"


def all_outputs(summary: dict) -> dict[str, str]:
    last_30 = sum(int(row["downloads"]) for row in summary["daily"] if row["date"] > (date.fromisoformat(summary["date"]) - timedelta(days=30)).isoformat())
    files = {
        "badge-downloads.json": badge_json("image downloads", compact(summary["total"])),
        "badge-downloads-30d.json": badge_json("image downloads", f"{compact(last_30)}/month"),
        "README.md": data_readme(summary),
    }
    for theme in THEMES:
        files[f"svg/downloads-by-version-{theme}.svg"] = by_version_svg(summary["bands"], summary["date"], theme)
        files[f"svg/downloads-daily-{theme}.svg"] = daily_svg(summary["daily"], summary["releases"], theme)
        # side by side in the project README, one height for both: the version chart's, between 300 and 480
        beside = min(480, max(300, by_version_height(summary["bands"], compact=True)))
        files[f"svg/downloads-by-version-compact-{theme}.svg"] = by_version_svg(summary["bands"], summary["date"], theme, compact=True, height=beside)
        files[f"svg/downloads-daily-compact-{theme}.svg"] = daily_svg(summary["daily"], summary["releases"], theme, compact=True, height=beside)
        if summary["stars"]:
            files[f"svg/stars-and-downloads-{theme}.svg"] = stars_and_downloads_svg(summary["daily"], summary["total"], summary["stars"], theme)
    return files
