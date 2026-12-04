#!/usr/bin/env python3
"""Daily download statistics of the LibreFolio container image on GHCR.

GitHub has no API for the download count of a container package: the numbers exist only in the HTML of the public
package pages. This script reads them anonymously, once a day, and keeps the history that GitHub does not:

* the package page: the total, and the downloads of each of the last 30 days;
* the version pages: one cumulative counter per manifest digest (not per tag);
* the page of each release image, once: its publication time and the digest of every platform;
* the repository star history, from the public REST API (optional).

A "download" is whatever GitHub counts on a manifest: it is not an install, and CI jobs, update checkers and bots are
in it. See NOTA-statistiche-download.md.

Standard library only, so the workflow runs it without installing anything. Nothing is written unless the whole
reading is parsed and consistent.

    python3 scripts/download_stats/ghcr_stats.py --out /tmp/stats
"""

from __future__ import annotations

import argparse
import csv
import html
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path

import render

OWNER = "Librefolio"
REPOSITORY = "LibreFolio"
PACKAGE = "librefolio"
PACKAGE_URL = f"https://github.com/{OWNER}/{REPOSITORY}/pkgs/container/{PACKAGE}"
API_HOST = "api.github.com"
STAR_HISTORY_URL = f"https://{API_HOST}/repos/{OWNER}/{REPOSITORY}/stargazers/history?per_page=100"
USER_AGENT = "ghcr-download-stats/1.0"

RELEASE_TAG = re.compile(r"^v?(\d+\.\d+\.\d+)(-light)?$")
ATTESTATION_TAG = re.compile(r"^sha256-[0-9a-f]{64}")
OTHER_MANIFESTS = "(other manifests)"
MAX_PAGES = 1000

# Kinds of a manifest inside its version band. The first three are the release image itself.
KIND_INDEX = "release-index"
KIND_PLATFORM = "release-platform"
KIND_EXTRA = "release-extra"
KIND_OTHER = "other"
RELEASE_KINDS = (KIND_INDEX, KIND_PLATFORM, KIND_EXTRA)


class StatsError(Exception):
    """A page that cannot be fetched or no longer looks as expected."""


# ---------------------------------------------------------------------------
# Fetching
# ---------------------------------------------------------------------------


class Fetcher:
    """Anonymous GETs, politely spaced. ``save_dir`` keeps the pages, ``replay_dir`` reads them back offline."""

    def __init__(self, delay: float = 1.0, save_dir: Path | None = None, replay_dir: Path | None = None):
        self.delay = delay
        self.save_dir = save_dir
        self.replay_dir = replay_dir
        self.requests = 0
        self.use_token = True

    @staticmethod
    def file_name(url: str) -> str:
        return re.sub(r"[^A-Za-z0-9]+", "_", url.split("://", 1)[-1]).strip("_")[-150:] + ".txt"

    def get(self, url: str) -> tuple[str, str]:
        """Return ``(body, link_header)``."""
        if self.replay_dir is not None:
            return self._replay(url)
        body, link_header = self._download(url)
        if self.save_dir is not None:
            self._save(url, body, link_header)
        return body, link_header

    def _replay(self, url: str) -> tuple[str, str]:
        path = self.replay_dir / self.file_name(url)
        if not path.is_file():
            raise StatsError(f"no saved page for {url}")
        link = path.with_name(path.name + ".link")
        return path.read_text(encoding="utf-8"), link.read_text(encoding="utf-8") if link.is_file() else ""

    def _save(self, url: str, body: str, link_header: str) -> None:
        self.save_dir.mkdir(parents=True, exist_ok=True)
        path = self.save_dir / self.file_name(url)
        path.write_text(body, encoding="utf-8")
        if link_header:
            path.with_name(path.name + ".link").write_text(link_header, encoding="utf-8")

    def headers(self, url: str) -> dict[str, str]:
        headers = {"User-Agent": USER_AGENT}
        if urllib.parse.urlsplit(url).hostname == API_HOST:
            headers["Accept"] = "application/vnd.github+json"
            headers["X-GitHub-Api-Version"] = "2026-03-10"
            # Only the REST API ever sees a token (the workflow's own); the HTML pages are always read anonymously.
            if self.use_token and (token := os.environ.get("GITHUB_TOKEN")):
                headers["Authorization"] = f"Bearer {token}"
        return headers

    def _download(self, url: str) -> tuple[str, str]:
        for attempt in range(1, 5):
            if self.requests:
                time.sleep(self.delay)
            self.requests += 1
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=self.headers(url)), timeout=30) as response:
                    return response.read().decode("utf-8", errors="replace"), response.headers.get("Link", "")
            except urllib.error.HTTPError as exc:
                if exc.code not in (429, 500, 502, 503, 504) or attempt == 4:
                    raise StatsError(f"HTTP {exc.code} for {url}") from exc
                retry_after = exc.headers.get("Retry-After", "")
                time.sleep(min(int(retry_after) if retry_after.isdigit() else 15 * attempt, 120))
            except (urllib.error.URLError, TimeoutError) as exc:
                if attempt == 4:
                    raise StatsError(f"cannot reach {url}: {exc}") from exc
                time.sleep(15 * attempt)
        raise StatsError(f"cannot read {url}")


# ---------------------------------------------------------------------------
# Parsing (the only code that knows GitHub's HTML)
# ---------------------------------------------------------------------------


def _without_noise(page: str) -> str:
    return re.sub(r"<(script|style|svg)\b.*?</\1>", " ", page, flags=re.S)


def parse_count(text: str) -> int | None:
    """``"1,685"`` -> 1685; ``None`` for an abbreviated value such as ``"1.7K"``."""
    plain = text.replace(",", "").strip()
    return int(plain) if plain.isdigit() else None


def parse_package_page(page: str) -> tuple[int, dict[str, int]]:
    """Return the all-time total and the downloads of each day of the page's 30-day sparkline."""
    total_match = re.search(r'Total downloads</span>\s*<h3[^>]*\btitle="([\d,]+)"', page)
    if not total_match or (total := parse_count(total_match.group(1))) is None:
        raise StatsError("package page: «Total downloads» not found")
    daily: dict[str, int] = {}
    for element in re.findall(r"<rect\b[^>]*\bdata-merge-count=[^>]*>", page):
        count = re.search(r'data-merge-count="(\d+)"', element)
        day = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', element)
        if count and day:
            daily[day.group(1)] = int(count.group(1))
    if not daily:
        raise StatsError("package page: the 30-day sparkline has no readable bar")
    return total, daily


def parse_versions_page(page: str) -> tuple[list[dict], bool]:
    """Return the version rows of one page and whether another page follows."""
    clean = _without_noise(page)
    rows = []
    for chunk in re.split(r'<li\b[^>]*\bclass="Box-row[^"]*"[^>]*>', clean)[1:]:
        if "Version downloads" not in chunk:
            continue
        version = re.search(rf'href="[^"]*/container/{PACKAGE}/(\d+)', chunk)
        digest = re.search(r'value="(sha256:[0-9a-f]{64})"', chunk) or re.search(r">\s*(sha256:[0-9a-f]{64})\s*</a>", chunk)
        count = re.search(r'(\d[\d.,]*[KkMm]?)\s*<span class="sr-only">\s*Version downloads', chunk)
        if not (version and digest and count):
            raise StatsError("version page: a row without id, digest or counter")
        tags = re.findall(rf'href="[^"]*/container/{PACKAGE}/\d+\?tag=([^"&]+)"', chunk)
        rows.append(
            {
                "version_id": int(version.group(1)),
                "digest": digest.group(1),
                "tags": sorted({urllib.parse.unquote(html.unescape(tag)) for tag in tags}),
                "downloads": parse_count(count.group(1)),
            }
        )
    if len(rows) != clean.count("Version downloads"):
        raise StatsError(f"version page: {len(rows)} rows read, {clean.count('Version downloads')} counters present")
    return rows, bool(re.search(r'<a\b[^>]*\brel="next"', clean))


def parse_version_detail(page: str) -> dict:
    """Return publication time, exact total and ``{digest: platform}`` of one version page."""
    published = re.search(r'<relative-time datetime="([0-9T:\-]+Z)"', page)
    total = re.search(r"Total downloads</span>\s*<span[^>]*>\s*([\d,]+)\s*</span>", page)
    platforms = {}
    for block in re.split(r"<small>", page)[1:]:
        match = re.match(r'([a-z0-9]+/[a-z0-9]+(?:/v\d+)?)</small>.*?value="docker pull [^"]*@(sha256:[0-9a-f]{64})"', block, flags=re.S)
        if match:
            platforms[match.group(2)] = match.group(1)
    return {
        "published_at": published.group(1) if published else None,
        "total": parse_count(total.group(1)) if total else None,
        "platforms": platforms,
    }


def parse_star_history(weeks: list[dict], until: str) -> list[dict]:
    """Turn GitHub's weekly star buckets (``days`` starts on Sunday) into one row per day, up to ``until``."""
    new_by_day: dict[str, int] = {}
    for week in weeks:
        first = datetime.fromtimestamp(int(week["week"]), UTC).date()
        for offset, new in enumerate(week["days"]):
            new_by_day[(first + timedelta(days=offset)).isoformat()] = int(new)
    rows, running = [], 0
    for day in sorted(new_by_day):
        running += new_by_day[day]
        if day <= until:
            rows.append({"date": day, "new": new_by_day[day], "cumulative": running})
    while rows and rows[0]["cumulative"] == 0:
        rows.pop(0)
    return rows


# ---------------------------------------------------------------------------
# Reading GitHub
# ---------------------------------------------------------------------------


def detail_url(row: dict) -> str:
    query = f"?tag={urllib.parse.quote(row['tags'][0])}" if row["tags"] else ""
    return f"{PACKAGE_URL}/{row['version_id']}{query}"


def read_versions(fetcher: Fetcher) -> dict[int, dict]:
    versions: dict[int, dict] = {}
    for number in range(1, MAX_PAGES + 1):
        rows, has_next = parse_versions_page(fetcher.get(f"{PACKAGE_URL}/versions?page={number}")[0])
        if not rows:
            raise StatsError(f"version page {number} has no rows")
        # A version pushed while paging shifts rows down: the same id can show twice, none is skipped.
        for row in rows:
            versions[row["version_id"]] = row
        if not has_next:
            break
    else:
        raise StatsError(f"more than {MAX_PAGES} version pages")
    for row in versions.values():
        if row["downloads"] is None:  # abbreviated in the list: the version page has the exact number
            row["downloads"] = parse_version_detail(fetcher.get(detail_url(row))[0])["total"]
            if row["downloads"] is None:
                raise StatsError(f"version {row['version_id']}: no exact counter")
    return versions


def read_releases(fetcher: Fetcher, versions: dict[int, dict], known: dict[str, dict]) -> dict[str, dict]:
    """Add every release image not seen before. A release is immutable, so its page is read once."""
    releases = dict(known)
    for row in sorted(versions.values(), key=lambda item: item["version_id"]):
        matches = [match for tag in row["tags"] if (match := RELEASE_TAG.match(tag))]
        if not matches or str(row["version_id"]) in releases:
            continue
        tag = matches[0].group(0)
        detail = parse_version_detail(fetcher.get(detail_url({**row, "tags": [tag]}))[0])
        if not detail["platforms"] or not detail["published_at"]:
            raise StatsError(f"release {tag}: platforms or publication time not found on its page")
        releases[str(row["version_id"])] = {
            "version": matches[0].group(1),
            "tag": tag,
            "digest": row["digest"],
            "published_at": detail["published_at"],
            "platforms": detail["platforms"],
        }
    return releases


def read_stars(fetcher: Fetcher, until: str) -> list[dict]:
    """The history is public: if the workflow's token is refused, ask again without it."""
    try:
        return _read_star_pages(fetcher, until)
    except StatsError:
        if not fetcher.use_token:
            raise
        fetcher.use_token = False
        return _read_star_pages(fetcher, until)


def _read_star_pages(fetcher: Fetcher, until: str) -> list[dict]:
    weeks, url = [], STAR_HISTORY_URL
    for _ in range(50):
        body, link = fetcher.get(url)
        weeks.extend(json.loads(body))
        following = re.search(r'<([^>]+)>;\s*rel="next"', link)
        if not following or urllib.parse.urlsplit(following.group(1)).hostname != API_HOST:
            break
        url = following.group(1)
    return parse_star_history(weeks, until)


# ---------------------------------------------------------------------------
# Version bands
# ---------------------------------------------------------------------------


def release_members(versions: dict[int, dict], releases: dict[str, dict]) -> dict[int, tuple[str, str]]:
    """``{version id: (release, kind)}`` for every manifest that is part of a release image."""
    id_by_digest = {row["digest"]: version_id for version_id, row in versions.items()}
    members: dict[int, tuple[str, str]] = {}
    for key, release in releases.items():
        index_id = int(key)
        children = []
        for digest, platform in release["platforms"].items():
            if digest in id_by_digest:
                kind = KIND_EXTRA if platform.startswith("unknown/") else KIND_PLATFORM
                members[id_by_digest[digest]] = (release["version"], kind)
                children.append(id_by_digest[digest])
        members[index_id] = (release["version"], KIND_INDEX)
        # The release page lists one entry per platform label, so of the two «unknown/unknown» attestation manifests of
        # a two-platform build only one is named. The other sits between the listed children and the index.
        for version_id, row in versions.items():
            if children and min(children) < version_id < index_id and not row["tags"] and version_id not in members:
                members[version_id] = (release["version"], KIND_EXTRA)
    return members


def band_totals(name: str, versions: dict[int, dict], releases: dict[str, dict]) -> dict | None:
    rows = [row for row in versions.values() if row["band"] == name]
    if not rows:
        return None
    published = [release["published_at"][:10] for release in releases.values() if release["version"] == name]
    total = sum(row["downloads"] for row in rows)
    own = sum(row["downloads"] for row in rows if row["kind"] in RELEASE_KINDS)
    return {
        "band": name,
        "released": min(published) if published else "",
        "downloads": total,
        "release_image": own,
        "nightly_and_other": total - own,
        "platform_pulls": sum(row["downloads"] for row in rows if row["kind"] == KIND_PLATFORM),
    }


def assign_bands(versions: dict[int, dict], releases: dict[str, dict]) -> list[dict]:
    """Group every manifest under the release published before it, and set ``band`` and ``kind`` on each row.

    A band starts at the oldest manifest of a release: the platform manifests are pushed *before* the tagged index, so
    starting at the tag would hand most of a release's pulls to the previous one. Everything pushed after it (nightly
    builds, attestations, untagged leftovers) belongs to that release until the next one starts. Version ids grow with
    publication, so they give the order without asking GitHub for 600 timestamps.
    """
    members = release_members(versions, releases)
    starts: dict[str, int] = {}
    for version_id, (name, _) in members.items():
        starts[name] = min(version_id, starts.get(name, version_id))
    if not starts:
        raise StatsError("no release image found: bands cannot be built")
    ordered = sorted(starts, key=starts.get)
    earliest = f"before {ordered[0]}"

    for version_id, row in versions.items():
        if version_id in members:
            row["band"], row["kind"] = members[version_id]
            continue
        earlier = [name for name in ordered if starts[name] <= version_id]
        row["band"], row["kind"] = (earlier[-1] if earlier else earliest), KIND_OTHER

    return [band for name in [earliest, *ordered] if (band := band_totals(name, versions, releases))]


# ---------------------------------------------------------------------------
# Data files
# ---------------------------------------------------------------------------

VERSION_FIELDS = ["version_id", "digest", "tags", "band", "kind", "downloads", "first_seen", "last_seen"]
BAND_FIELDS = ["date", "band", "released", "downloads", "new_downloads", "release_image", "nightly_and_other", "platform_pulls"]
TAG_FIELDS = ["date", "tag", "band", "version_id", "digest", "downloads"]
DAILY_FIELDS = ["date", "downloads", "complete"]
TOTAL_FIELDS = ["date", "read_at_utc", "total", "sum_of_versions", "versions", "stars"]
STAR_FIELDS = ["date", "new", "cumulative"]


def read_csv(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def to_csv(fields: list[str], rows: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def replace_day(history: list[dict], day: str, rows: list[dict]) -> list[dict]:
    """A second reading of the same day replaces the first."""
    return sorted([row for row in history if row["date"] != day] + rows, key=lambda row: row["date"])


def merge_versions(previous: list[dict], current: dict[int, dict], day: str) -> dict[int, dict]:
    """Keep the last known counter of a deleted version: its downloads happened."""
    merged = {int(row["version_id"]): {**row, "version_id": int(row["version_id"]), "tags": row["tags"].split(), "downloads": int(row["downloads"])} for row in previous}
    for version_id, row in current.items():
        merged[version_id] = {**row, "first_seen": merged.get(version_id, {}).get("first_seen", day), "last_seen": day}
    return merged


def band_rows(history: list[dict], bands: list[dict], day: str) -> list[dict]:
    """The day's rows, with what each band gained since the previous reading (empty on the first one)."""
    earlier = [row for row in history if row["date"] < day]
    if not earlier:
        return [{"date": day, **band, "new_downloads": ""} for band in bands]
    latest = max(row["date"] for row in earlier)
    before = {row["band"]: int(row["downloads"]) for row in earlier if row["date"] == latest}
    return [{"date": day, **band, "new_downloads": band["downloads"] - before.get(band["band"], 0)} for band in bands]


def tag_rows(versions: dict[int, dict], day: str) -> list[dict]:
    """One row per human tag, plus one per band for every other manifest.

    A day's rows add up to every counter known that day: GitHub's total, plus whatever deleted versions had reached.
    """
    rows, rest = [], {}
    for version_id in sorted(versions):
        row = versions[version_id]
        names = [tag for tag in row["tags"] if not ATTESTATION_TAG.match(tag)]
        if names:
            # Two tags on one digest share one counter: they go in one row, never counted twice.
            rows.append({"date": day, "tag": " ".join(names), "band": row["band"], "version_id": version_id, "digest": row["digest"], "downloads": row["downloads"]})
        else:
            rest[row["band"]] = rest.get(row["band"], 0) + row["downloads"]
    rows.extend({"date": day, "tag": OTHER_MANIFESTS, "band": band, "version_id": "", "digest": "", "downloads": count} for band, count in rest.items())
    return rows


def check_consistency(total: int, versions: dict[int, dict]) -> int:
    seen = sum(row["downloads"] for row in versions.values())
    # The counters move while the pages are read: a small gap is normal, a large one means the parsing is wrong.
    if abs(seen - total) > max(25, total // 100):
        raise StatsError(f"the versions add up to {seen}, the package total is {total}")
    return seen


def collect(fetcher: Fetcher, out: Path, *, with_stars: bool = True, allow_mismatch: bool = False, now: datetime | None = None) -> tuple[dict[str, str], dict]:
    """Read GitHub, merge with the history in ``out`` and return ``({relative path: content}, summary)``."""
    now = now or datetime.now(UTC)
    data = out / "data"
    total, sparkline = parse_package_page(fetcher.get(PACKAGE_URL)[0])
    day = max(sparkline)  # the day as GitHub dates it, not as the runner's clock does

    current = read_versions(fetcher)
    try:
        seen = check_consistency(total, current)
    except StatsError as exc:
        if not allow_mismatch:
            raise
        print(f"warning: {exc} (accepted)", file=sys.stderr)
        seen = sum(row["downloads"] for row in current.values())

    releases_path = data / "releases.json"
    known = json.loads(releases_path.read_text(encoding="utf-8")) if releases_path.is_file() else {}
    releases = read_releases(fetcher, current, known)

    versions = merge_versions(read_csv(data / "versions.csv"), current, day)
    bands = assign_bands(versions, releases)

    daily = {row["date"]: row for row in read_csv(data / "daily.csv")}
    for sample, count in sparkline.items():
        # The whole window is rewritten at each reading: it fills the days a run was missed and closes the last one.
        daily[sample] = {"date": sample, "downloads": count, "complete": "no" if sample == day else "yes"}
    daily_rows = [daily[key] for key in sorted(daily)]

    stars = read_csv(data / "stars.csv")
    if with_stars:
        try:
            stars = read_stars(fetcher, day) or stars
        except (StatsError, ValueError, KeyError, TypeError) as exc:
            print(f"warning: star history not updated: {exc}", file=sys.stderr)

    band_history = read_csv(data / "by_band.csv")
    by_band = replace_day(band_history, day, band_rows(band_history, bands, day))
    by_tag = replace_day(read_csv(data / "by_tag.csv"), day, tag_rows(versions, day))
    totals = replace_day(
        read_csv(data / "totals.csv"),
        day,
        [
            {
                "date": day,
                "read_at_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "total": total,
                "sum_of_versions": seen,
                "versions": len(current),
                "stars": stars[-1]["cumulative"] if stars else "",
            }
        ],
    )

    files = {
        "data/releases.json": json.dumps(releases, indent=2, sort_keys=True) + "\n",
        "data/versions.csv": to_csv(VERSION_FIELDS, [{**row, "tags": " ".join(row["tags"])} for _, row in sorted(versions.items())]),
        "data/by_band.csv": to_csv(BAND_FIELDS, by_band),
        "data/by_tag.csv": to_csv(TAG_FIELDS, by_tag),
        "data/daily.csv": to_csv(DAILY_FIELDS, daily_rows),
        "data/totals.csv": to_csv(TOTAL_FIELDS, totals),
    }
    if stars:
        files["data/stars.csv"] = to_csv(STAR_FIELDS, stars)
    summary = {"date": day, "total": total, "sum_of_versions": seen, "versions": len(current), "bands": bands, "daily": daily_rows, "releases": releases, "stars": stars}
    files.update(render.all_outputs(summary))
    return files, summary


def write_files(out: Path, files: dict[str, str]) -> None:
    for relative, content in files.items():
        path = out / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(content, encoding="utf-8")
        temporary.replace(path)


def print_summary(summary: dict, requests: int) -> None:
    print(f"reading of {summary['date']}: {summary['total']} downloads, {summary['versions']} versions (sum {summary['sum_of_versions']}), {requests} requests")
    print(f"\n{'band':<14}{'released':<12}{'downloads':>10}{'release image':>15}{'nightly+other':>15}{'platform pulls':>16}")
    for band in reversed(summary["bands"]):
        print(f"{band['band']:<14}{band['released'] or '-':<12}{band['downloads']:>10}{band['release_image']:>15}{band['nightly_and_other']:>15}{band['platform_pulls']:>16}")
    print("\nlast 10 days (the newest is still open):")
    for row in summary["daily"][-10:]:
        print(f"  {row['date']}  {int(row['downloads']):>5}{'' if row['complete'] == 'yes' else '  (partial)'}")
    if summary["stars"]:
        print(f"\nstars: {summary['stars'][-1]['cumulative']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--out", type=Path, required=True, help="data directory (the checkout of the stats branch)")
    parser.add_argument("--delay", type=float, default=1.0, help="seconds between two requests (default 1)")
    parser.add_argument("--save-pages", type=Path, help="keep every fetched page in this directory")
    parser.add_argument("--replay", type=Path, help="read the pages saved by --save-pages instead of the network")
    parser.add_argument("--no-stars", action="store_true", help="skip the star history")
    parser.add_argument("--allow-mismatch", action="store_true", help="accept versions that do not add up to the total (after deleting versions)")
    args = parser.parse_args(argv)

    fetcher = Fetcher(delay=args.delay, save_dir=args.save_pages, replay_dir=args.replay)
    try:
        files, summary = collect(fetcher, args.out, with_stars=not args.no_stars, allow_mismatch=args.allow_mismatch)
    except StatsError as exc:
        print(f"error: {exc}\nnothing was written", file=sys.stderr)
        return 1
    write_files(args.out, files)
    print_summary(summary, fetcher.requests)
    return 0


if __name__ == "__main__":
    sys.exit(main())
