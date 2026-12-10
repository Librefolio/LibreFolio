"""Offline checks of the download statistics, on small synthetic pages shaped like GitHub's.

    python3 scripts/download_stats/selftest.py

It proves the logic, not that GitHub's HTML is still the same: that is what a failing daily run tells.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import tempfile
import unittest
import xml.dom.minidom
from datetime import date, timedelta
from pathlib import Path

import ghcr_stats as stats
import render


def digest(name: str) -> str:
    return "sha256:" + hashlib.sha256(name.encode()).hexdigest()


def package_page(total: int, bars: dict[str, int]) -> str:
    rects = "".join(f'<rect\n x="1"\n data-merge-count="{count}"\n data-date="{day}"\n fill="#0f0"></rect>' for day, count in bars.items())
    return f'<span class="d-block">Total downloads</span>\n <h3 title="{total}">x</h3><svg>{rects}</svg>'


def version_row(version_id: int, name: str, count: int | str, *tags: str) -> str:
    if tags:
        links = "".join(f'<a class="Label" href="/orgs/o/packages/container/librefolio/{version_id}?tag={tag}">{tag}</a>' for tag in tags)
        links += f'<clipboard-copy value="{digest(name)}">'
    else:
        links = f'<a href="/orgs/o/packages/container/librefolio/{version_id}">{digest(name)}</a>'
    shown = f"{count:,}" if isinstance(count, int) else count
    return f'<li data-view-component="true" class="Box-row">{links}</clipboard-copy><span><svg></svg>\n {shown}\n <span class="sr-only">Version downloads</span></span></li>'


def detail_page(published: str, total: int, platforms: dict[str, str]) -> str:
    blocks = "".join(f'<small>{platform}</small><clipboard-copy value="docker pull ghcr.io/o/librefolio:t@{digest(name)}">' for name, platform in platforms.items())
    return f'<relative-time datetime="{published}">x</relative-time><span>Total downloads</span>\n <span class="b">{total:,}</span>{blocks}'


class FakeGitHub(stats.Fetcher):
    """Serves the pages of a small package: two releases, a nightly, an attestation."""

    def __init__(self, counts: dict[int, int | str], bars: dict[str, int], total: int):
        super().__init__(delay=0)
        # id, name, tags. Platform manifests have lower ids than their tagged index, as on GitHub.
        layout = [
            (10, "old", ()),
            (20, "a-amd", ()),
            (21, "a-att", ()),
            (22, "a-index", ("1.0.0",)),
            (23, "a-sig", ("sha256-" + "0" * 64,)),
            (30, "night", ("nightly",)),
            (40, "b-amd", ()),
            (41, "b-arm", ()),
            (42, "b-att1", ()),
            (43, "b-att2", ()),  # the second attestation manifest, not named on the release page
            (44, "b-index", ("1.1.0-light", "latest")),
        ]
        rows = [version_row(version_id, name, counts[version_id], *tags) for version_id, name, tags in reversed(layout) if version_id in counts]
        self.pages = {
            stats.PACKAGE_URL: package_page(total, bars),
            f"{stats.PACKAGE_URL}/versions?page=1": "".join(rows[:5]) + '<a class="next_page" rel="next" href="?page=2">',
            f"{stats.PACKAGE_URL}/versions?page=2": "".join(rows[5:]),
            f"{stats.PACKAGE_URL}/22?tag=1.0.0": detail_page("2026-01-10T10:00:00Z", 100, {"a-amd": "linux/amd64", "a-att": "unknown/unknown"}),
            f"{stats.PACKAGE_URL}/44?tag=1.1.0-light": detail_page("2026-02-01T10:00:00Z", 50, {"b-amd": "linux/amd64", "b-arm": "linux/arm64", "b-att1": "unknown/unknown"}),
        }

    def get(self, url):
        self.requests += 1
        if url not in self.pages:
            raise stats.StatsError(f"unexpected request {url}")
        return self.pages[url], ""


COUNTS = {10: 1, 20: 7, 21: 2, 22: 100, 23: 0, 30: 5, 40: 9, 41: 3, 42: 1, 43: 1, 44: 50}


def run(out: Path, counts=COUNTS, bars=None, total=None, **kwargs):
    bars = bars or {"2026-02-02": 30, "2026-02-03": 4}
    total = sum(value for value in counts.values() if isinstance(value, int)) if total is None else total
    files, summary = stats.collect(FakeGitHub(counts, bars, total), out, with_stars=False, **kwargs)
    stats.write_files(out, files)
    return files, summary


def rows(files: dict[str, str], name: str) -> list[dict]:
    return list(csv.DictReader(io.StringIO(files[name])))


class DownloadStatsTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.out = Path(self.directory.name)

    def test_bands_start_at_the_release_children_not_at_its_tag(self):
        _, summary = run(self.out)
        bands = {band["band"]: band for band in summary["bands"]}
        self.assertEqual(list(bands), ["before 1.0.0", "1.0.0", "1.1.0"])
        self.assertEqual(bands["before 1.0.0"]["downloads"], 1)
        # 1.0.0 keeps its image (7+2+100) and everything published before 1.1.0 (signature 0, nightly 5).
        self.assertEqual((bands["1.0.0"]["downloads"], bands["1.0.0"]["release_image"], bands["1.0.0"]["platform_pulls"]), (114, 109, 7))
        # The platform manifests of 1.1.0, older than its tag, and the unnamed attestation belong to it.
        self.assertEqual((bands["1.1.0"]["downloads"], bands["1.1.0"]["release_image"], bands["1.1.0"]["platform_pulls"]), (64, 64, 12))

    def test_a_days_tag_rows_add_up_to_the_total(self):
        files, summary = run(self.out)
        self.assertEqual(sum(int(row["downloads"]) for row in rows(files, "data/by_tag.csv")), summary["total"])
        self.assertIn("1.1.0-light latest", [row["tag"] for row in rows(files, "data/by_tag.csv")])

    def test_second_reading_of_a_day_replaces_the_first(self):
        first, _ = run(self.out)
        second, _ = run(self.out)
        for name in ("data/by_band.csv", "data/by_tag.csv", "data/daily.csv", "data/versions.csv", "data/releases.json"):
            self.assertEqual(first[name], second[name], name)

    def test_next_day_closes_yesterday_and_counts_the_gain(self):
        run(self.out)
        files, _ = run(self.out, counts={**COUNTS, 44: 80, 30: 6}, bars={"2026-02-03": 40, "2026-02-04": 2})
        daily = {row["date"]: row for row in rows(files, "data/daily.csv")}
        self.assertEqual((daily["2026-02-02"]["downloads"], daily["2026-02-03"]["downloads"], daily["2026-02-03"]["complete"]), ("30", "40", "yes"))
        self.assertEqual(daily["2026-02-04"]["complete"], "no")
        gain = {row["band"]: row["new_downloads"] for row in rows(files, "data/by_band.csv") if row["date"] == "2026-02-04"}
        self.assertEqual(gain, {"before 1.0.0": "0", "1.0.0": "1", "1.1.0": "30"})

    def test_a_deleted_version_keeps_its_last_counter(self):
        run(self.out)
        remaining = {key: value for key, value in COUNTS.items() if key != 30}
        files, summary = run(self.out, counts=remaining, bars={"2026-02-04": 1})
        kept = {row["version_id"]: row for row in rows(files, "data/versions.csv")}["30"]
        self.assertEqual((kept["downloads"], kept["last_seen"]), ("5", "2026-02-03"))
        self.assertEqual({band["band"]: band["downloads"] for band in summary["bands"]}["1.0.0"], 114)

    def test_a_total_that_does_not_add_up_writes_nothing(self):
        with self.assertRaisesRegex(stats.StatsError, "add up"):
            run(self.out, total=5000)
        self.assertEqual(list(self.out.iterdir()), [])
        run(self.out, total=5000, allow_mismatch=True)

    def test_changed_html_is_an_error_not_a_zero(self):
        with self.assertRaises(stats.StatsError):
            stats.parse_package_page("<h3>4.2K</h3>")
        with self.assertRaises(stats.StatsError):  # the row markup changed: counters present, no row read
            stats.parse_versions_page(version_row(1, "x", 3).replace("Box-row", "Row"))
        with self.assertRaises(stats.StatsError):  # a row without id, digest or counter
            stats.parse_versions_page('<li class="Box-row">Version downloads</li>')

    def test_an_abbreviated_counter_is_not_guessed(self):
        parsed, _ = stats.parse_versions_page(version_row(1, "x", "1.7K"))
        self.assertIsNone(parsed[0]["downloads"])
        self.assertEqual(stats.parse_versions_page(version_row(1, "x", 1685))[0][0]["downloads"], 1685)

    def test_star_weeks_become_days(self):
        sunday = 1767484800  # 2026-01-04
        parsed = stats.parse_star_history([{"week": sunday, "total": 3, "days": [0, 2, 0, 1, 0, 0, 0]}], "2026-01-07")
        self.assertEqual([(row["date"], row["cumulative"]) for row in parsed], [("2026-01-05", 2), ("2026-01-06", 2), ("2026-01-07", 3)])

    def test_a_refused_token_falls_back_to_an_anonymous_star_read(self):
        class Refusing(stats.Fetcher):
            def get(self, url):
                if self.use_token:
                    raise stats.StatsError("HTTP 403")
                return json.dumps([{"week": 1767484800, "days": [1, 0, 0, 0, 0, 0, 0]}]), ""

        self.assertEqual(stats.read_stars(Refusing(delay=0), "2026-01-04")[-1]["cumulative"], 1)

    def test_cumulative_downloads_stop_at_a_gap(self):
        daily = [{"date": day, "downloads": count} for day, count in (("2026-01-01", 5), ("2026-03-01", 10), ("2026-03-02", 3))]
        self.assertEqual(render.cumulative_downloads(daily, 100), [("2026-03-01", 97), ("2026-03-02", 100)])

    def test_charts_keep_the_whole_history(self):
        days = [(date(2026, 1, 1) + timedelta(days=offset)).isoformat() for offset in range(500)]
        daily = [{"date": day, "downloads": 3, "complete": "yes"} for day in days]
        self.assertEqual(len(render.cumulative_downloads(daily, 5000)), 500)
        chart = render.daily_svg(daily, {}, "light")
        xml.dom.minidom.parseString(chart)
        self.assertEqual(chart.count("<path "), 500)
        self.assertIn("01 Jan 2026", chart)
        self.assertIn(">May 2027</text>", chart)  # the last axis label names its year

    def test_a_bar_shows_its_numbers_inside_when_they_fit_beside_when_not(self):
        def band(name, release, other):
            return {"band": name, "released": None, "downloads": release + other, "release_image": release, "nightly_and_other": other}

        # the longest bar holds both numbers; 1.1.0 holds its release number only; 1.0.0 neither; 0.9.0 is one segment
        bands = [band("0.9.0", 0, 4), band("1.0.0", 30, 12), band("1.1.0", 900, 40), band("1.2.0", 4000, 600)]
        scale = render.version_scale(list(reversed(bands)), 150, render.WIDTH - 150 - 70)
        self.assertEqual(render._beside(bands[3], scale), ("4,600", [False, False]))
        self.assertEqual(render._beside(bands[2], scale), ("940", [False, True]))
        self.assertEqual(render._beside(bands[1], scale), ("42", [True, True]))
        self.assertEqual(render._beside(bands[0], scale), ("4", [False]))  # one segment: its number once, beside
        chart = render.by_version_svg(bands, "2026-03-01", "light")
        texts = {node.firstChild.data: node for node in xml.dom.minidom.parseString(chart).getElementsByTagName("text")}
        self.assertEqual(texts["4,000"].getAttribute("text-anchor"), "middle")  # inside, centred on its segment
        self.assertEqual(texts["4,000"].getAttribute("fill"), render.ink_on(render.THEMES["light"]["blue"]))
        self.assertEqual(texts["40"].getAttribute("fill"), render.THEMES["light"]["muted"])  # beside, after the total
        self.assertGreater(float(texts["40"].getAttribute("x")), float(texts["940"].getAttribute("x")))
        self.assertNotIn("4,600", [text for text, node in texts.items() if node.getAttribute("text-anchor") == "middle"])

    def test_what_is_beside_the_longest_bar_stays_in_the_picture(self):
        # the longest bar has a segment too narrow for its number: the scale shrinks so the label still fits
        bands = [{"band": "1.0.0", "released": None, "downloads": 100_003, "release_image": 100_000, "nightly_and_other": 3}]
        scale = render.version_scale(bands, 150, render.WIDTH - 150 - 70)
        end = 150 + 100_003 * scale + 8 + render._beside_width(bands[0], *render._beside(bands[0], scale))
        self.assertLessEqual(end, render.WIDTH)
        self.assertEqual(render._beside(bands[0], scale)[1], [False, True])

    def test_a_number_on_a_bar_is_readable_in_both_themes(self):
        for theme, colours in render.THEMES.items():
            for key in ("blue", "orange"):
                self.assertGreaterEqual(render.contrast(colours[key], render.ink_on(colours[key])), 4.5, f"{theme} {key}")

    def test_compact_charts_fit_side_by_side(self):
        files, summary = run(self.out)
        files.update(render.all_outputs(summary))
        sizes = {}
        for name in ("downloads-daily-compact", "downloads-by-version-compact"):
            for theme in render.THEMES:
                root = xml.dom.minidom.parseString(files[f"svg/{name}-{theme}.svg"]).documentElement
                sizes[name] = (root.getAttribute("width"), root.getAttribute("height"))
                for text in root.getElementsByTagName("text"):  # rough right edge of every label
                    end = float(text.getAttribute("x")) + (0 if text.getAttribute("text-anchor") == "end" else render.text_width(text.firstChild.data, 12) * 0.85)
                    self.assertLessEqual(end, render.COMPACT_WIDTH, f"{name}: {text.firstChild.data}")
        self.assertEqual(sizes["downloads-daily-compact"][0], str(render.COMPACT_WIDTH))
        self.assertEqual(sizes["downloads-daily-compact"], sizes["downloads-by-version-compact"])  # same height beside each other
        self.assertNotIn("Jan 2026<", files["svg/downloads-by-version-compact-light.svg"])  # no release dates

    def test_outputs_are_well_formed(self):
        files, summary = run(self.out)
        summary["stars"] = [{"date": "2026-02-03", "new": 1, "cumulative": 9}]
        files.update(render.all_outputs(summary))
        charts = [name for name in files if name.endswith(".svg")]
        self.assertEqual(len(charts), 10)  # 3 charts and 2 compact ones, light and dark
        for name in charts:
            xml.dom.minidom.parseString(files[name])
        self.assertEqual(json.loads(files["badge-downloads.json"])["message"], "179")
        self.assertEqual((render.compact(4200), render.compact(4999), render.compact(12000)), ("4.2k", "4.9k", "12k"))


if __name__ == "__main__":
    unittest.main()
