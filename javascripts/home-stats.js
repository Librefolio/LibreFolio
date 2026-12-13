/**
 * Live numbers in the «Stay updated» box of the home page: Docker image downloads and GitHub's Watch and Star counts.
 *
 * Downloads come from two small CSV files of the `stats` data branch (written daily by
 * .github/workflows/download-stats.yml), the counts from the GitHub API. Both are read only when the box comes near
 * the screen, on the public site and inside a self-hosted instance alike (developer decision, 09/12/2026).
 *
 * Nothing is ever invented: every number starts hidden and is shown only once it was read and checked. Offline, a
 * blocked request, an error, a changed CSV or a reading older than STALE_DAYS leave the box as it is without them.
 *
 * Downloads by version come from a third file of the same branch, `data/by_band.csv`: the rows of the reading's day,
 * newest release first, the six newest one row each and the rest in one «older» row. They show only when their sum is
 * the reading's total; otherwise the strip shows without them.
 *
 * When the box is half on screen the counters rise and the bars grow, once; with
 * `prefers-reduced-motion: reduce` the final numbers show at once. Text comes from the page's markup (one per
 * language); numbers and dates are formatted in the page's language.
 */
(function () {
    'use strict';

    var STATS_BASE = 'https://raw.githubusercontent.com/Librefolio/LibreFolio/stats/';
    var REPO_API = 'https://api.github.com/repos/Librefolio/LibreFolio';
    var TIMEOUT_MS = 6000;
    var DURATION_MS = 1100;
    var STALE_DAYS = 14;
    var DAY_MS = 86400000;

    function get(url, signal, type) {
        return fetch(url, { signal: signal, credentials: 'omit', referrerPolicy: 'no-referrer' }).then(function (response) {
            if (!response.ok) throw new Error('HTTP ' + response.status + ' from ' + url);
            return type === 'json' ? response.json() : response.text();
        });
    }

    function withTimeout(read) {
        var abort = new AbortController();
        var timer = setTimeout(function () { abort.abort(); }, TIMEOUT_MS);
        return read(abort.signal).finally(function () { clearTimeout(timer); });
    }

    /** Rows of a CSV with a header, keeping the named columns: an error when one is missing. */
    function parseCsv(text, columns) {
        var lines = text.trim().split('\n');
        var head = lines.shift().trim().split(',');
        var index = columns.map(function (name) { return head.indexOf(name); });
        if (index.indexOf(-1) !== -1) throw new Error('unexpected columns: ' + head.join(','));
        return lines.map(function (line) {
            var cells = line.trim().split(',');
            var row = {};
            columns.forEach(function (name, i) { row[name] = cells[index[i]]; });
            return row;
        });
    }

    function count(value) {
        if (!/^\d+$/.test(String(value))) throw new Error('not a count: ' + value);
        return Number(value);
    }

    function utcDay(value) {
        if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) throw new Error('not a day: ' + value);
        return new Date(value + 'T00:00:00Z');
    }

    function readDownloads() {
        return withTimeout(function (signal) {
            return Promise.all([
                get(STATS_BASE + 'data/totals.csv', signal),
                get(STATS_BASE + 'data/daily.csv', signal),
                get(STATS_BASE + 'data/by_band.csv', signal).catch(function () { return null; }),
            ]);
        }).then(function (texts) {
            var totals = parseCsv(texts[0], ['date', 'total']);
            var last = totals[totals.length - 1];
            if (!last) throw new Error('no reading');
            var asOf = utcDay(last.date);
            // the daily job stopped: an old number shown as today's would mislead
            if (Date.now() - asOf.getTime() > STALE_DAYS * DAY_MS) throw new Error('reading of ' + last.date + ' is too old');
            var days = parseCsv(texts[1], ['date', 'downloads', 'complete']).map(function (row) {
                return { date: utcDay(row.date), downloads: count(row.downloads), complete: row.complete === 'yes' };
            });
            // the day still open is neither drawn nor added up
            var closed = days.filter(function (day) { return day.complete; }).slice(-30);
            if (!closed.length) throw new Error('no closed day');
            var total = count(last.total);
            var versions = null;
            try {
                versions = texts[2] === null ? null : readVersions(texts[2], last.date, total);
            } catch (err) {
                console.info('Downloads by version not shown:', err.message);
            }
            return {
                asOf: asOf,
                total: total,
                versions: versions,
                month: closed.reduce(function (sum, day) { return sum + day.downloads; }, 0),
                days: closed,
            };
        });
    }

    var NEWEST_SHOWN = 6;

    function release(value) {
        var match = /^(\d+)\.(\d+)\.(\d+)$/.exec(value);
        return match ? match.slice(1).map(Number) : null;
    }

    /**
     * The reading's day of `by_band.csv`, newest release first: { name, released, downloads, older }. A band is a
     * release `X.Y.Z` or `before X.Y.Z`; anything else, or a sum that is not the total, is an error.
     */
    function readVersions(text, date, total) {
        var rows = parseCsv(text, ['date', 'band', 'released', 'downloads']).filter(function (row) { return row.date === date; });
        var releases = [];
        var before = 0;
        rows.forEach(function (row) {
            var downloads = count(row.downloads);
            var parts = release(row.band);
            if (parts) releases.push({ name: row.band, parts: parts, released: row.released ? utcDay(row.released) : null, downloads: downloads });
            else if (/^before \d+\.\d+\.\d+$/.test(row.band)) before += downloads;
            else throw new Error('unexpected band: ' + row.band);
        });
        var sum = releases.reduce(function (acc, r) { return acc + r.downloads; }, before);
        if (sum !== total) throw new Error('versions add up to ' + sum + ', not ' + total);
        releases.sort(function (a, b) { return b.parts[0] - a.parts[0] || b.parts[1] - a.parts[1] || b.parts[2] - a.parts[2]; });
        var shown = releases.slice(0, NEWEST_SHOWN);
        var older = releases.slice(NEWEST_SHOWN).reduce(function (acc, r) { return acc + r.downloads; }, before);
        if (older > 0) shown.push({ name: null, released: null, downloads: older, older: true });
        return shown.length ? shown : null;
    }

    function el(name, className, text) {
        var node = document.createElement(name);
        if (className) node.className = className;
        if (text !== undefined) node.textContent = text;
        return node;
    }

    /** One row per version: name and release day, a bar as long as its share of the most downloaded, the count. */
    function fillVersions(strip, versions, format, day) {
        var box = strip.querySelector('.lf-dl-versions');
        if (!box || !versions) return;
        var list = box.querySelector('ol');
        var peak = Math.max.apply(null, versions.map(function (v) { return v.downloads; })) || 1;
        versions.forEach(function (v, i) {
            var item = el('li', i === 0 && !v.older ? 'is-newest' : '');
            var name = el('span', 'lf-dl-versions__name');
            name.appendChild(el('b', '', v.older ? box.dataset.older : v.name));
            if (v.released) name.appendChild(el('small', '', day.format(v.released)));
            var track = el('span', 'lf-dl-versions__track');
            track.setAttribute('aria-hidden', 'true');
            var bar = el('span', 'lf-dl-versions__bar');
            bar.style.width = Math.max(1, (v.downloads / peak) * 100) + '%';
            bar.style.transitionDelay = 150 + i * 60 + 'ms';
            track.appendChild(bar);
            var number = el('span', 'lf-dl-versions__count', format.format(0));
            number.dataset.target = v.downloads;
            item.appendChild(name);
            item.appendChild(track);
            item.appendChild(number);
            list.appendChild(item);
        });
        box.hidden = false;
    }

    function svg(name, attributes) {
        var node = document.createElementNS('http://www.w3.org/2000/svg', name);
        Object.keys(attributes).forEach(function (key) { node.setAttribute(key, attributes[key]); });
        return node;
    }

    /** Fills the strip, counters at zero and bars flat, and shows it. */
    function fill(strip, stats, format, day) {
        strip.querySelectorAll('[data-count]').forEach(function (node) {
            node.dataset.target = stats[node.dataset.count];
            node.textContent = format.format(0);
        });
        var asOf = strip.querySelector('[data-as-of]');
        asOf.textContent = asOf.dataset.asOf.replace('{date}', day.format(stats.asOf));

        var peak = Math.max.apply(null, stats.days.map(function (d) { return d.downloads; })) || 1;
        var chart = svg('svg', { viewBox: '0 0 ' + stats.days.length * 6 + ' 40', preserveAspectRatio: 'none', 'aria-hidden': 'true' });
        stats.days.forEach(function (d, i) {
            var height = Math.max(1, (d.downloads / peak) * 38);
            var bar = svg('rect', { x: i * 6, y: 40 - height, width: 4, height: height, rx: 1 });
            bar.style.transitionDelay = i * 22 + 'ms';
            var tip = svg('title', {});
            tip.textContent = day.format(d.date) + ': ' + format.format(d.downloads);
            bar.appendChild(tip);
            chart.appendChild(bar);
        });
        strip.querySelector('.lf-dl-stats__chart').appendChild(chart);
        fillVersions(strip, stats.versions, format, day);
        strip.hidden = false;
    }

    function play(strip, format) {
        var counters = strip.querySelectorAll('[data-target]');
        function show(progress) {
            counters.forEach(function (node) { node.textContent = format.format(Math.round(Number(node.dataset.target) * progress)); });
        }
        if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
            strip.classList.add('is-drawn');
            show(1);
            return;
        }
        // the strip may have been shown in this same task: lay its bars out flat first, so that they grow
        void strip.offsetHeight;
        requestAnimationFrame(function () { strip.classList.add('is-drawn'); });
        var start = null;
        requestAnimationFrame(function frame(now) {
            if (start === null) start = now;
            var t = Math.min(1, (now - start) / DURATION_MS);
            show(1 - Math.pow(1 - t, 3));
            if (t < 1) requestAnimationFrame(frame);
        });
    }

    /** Watch and Star counts: shown only once read. */
    function readCounts(box, format) {
        var watch = box.querySelectorAll('.lf-watch-count');
        var star = box.querySelectorAll('.lf-star-count');
        if (!watch.length && !star.length) return;
        withTimeout(function (signal) { return get(REPO_API, signal, 'json'); })
            .then(function (repo) {
                [[watch, repo.subscribers_count], [star, repo.stargazers_count]].forEach(function (pair) {
                    var value = count(pair[1]);
                    pair[0].forEach(function (node) {
                        node.textContent = format.format(value);
                        node.hidden = false;
                    });
                });
            })
            .catch(function (err) { console.info('GitHub counts not shown:', err.message); });
    }

    function start(box) {
        var lang = document.documentElement.lang || 'en';
        var format = new Intl.NumberFormat(lang);
        var day = new Intl.DateTimeFormat(lang, { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
        var strip = box.querySelector('.lf-dl-stats');
        var loaded = null;

        function load() {
            if (!loaded) {
                readCounts(box, format);
                loaded = strip
                    ? readDownloads().then(function (stats) { fill(strip, stats, format, day); })
                    : Promise.reject(new Error('no strip'));
                loaded.catch(function (err) { if (strip) console.info('Download statistics not shown:', err.message); });
            }
            return loaded;
        }

        // the strip stays hidden until its numbers are read, so the box says where it is
        var near = new IntersectionObserver(function (entries) {
            if (entries.some(function (e) { return e.isIntersecting; })) { near.disconnect(); load(); }
        }, { rootMargin: '600px 0px' });
        var seen = new IntersectionObserver(function (entries) {
            if (!entries.some(function (e) { return e.isIntersecting; })) return;
            seen.disconnect();
            load().then(function () { play(strip, format); }, function () {});
        }, { threshold: 0.5 });
        near.observe(box);
        seen.observe(box);
    }

    function init() {
        if (!('IntersectionObserver' in window) || !window.fetch) return;
        document.querySelectorAll('.lf-quick-install-update').forEach(start);
    }

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
})();
