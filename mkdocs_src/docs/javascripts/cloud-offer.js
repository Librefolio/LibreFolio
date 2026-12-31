/**
 * The box «installing it yourself, or not» at the top of the installation page: on the public site only, and only while
 * the switch is on.
 *
 * One build of the guide goes both on the public site and inside every installed app, so the page always carries the box,
 * `hidden`, and this script decides in the browser. It shows the box when the page is on the public site (the address
 * overrides/main.html writes in every page) and `demo/demo/links.json`, published beside the public demo, names an
 * https address in `cloud`: the switch the bar of the demo reads too, turned on and off without building anything
 * (`./dev.py mkdocs demo-publish --links-only`). The address is only the switch: the link of the box is in the page.
 *
 * Anywhere else nothing is asked. Without JavaScript, without an answer or with one that is not understood, the box stays
 * hidden: not drawn, not read aloud, and `data-search-exclude` keeps it out of the search.
 */
(function () {
    'use strict';

    var SWITCH = 'demo/demo/links.json';
    var KEPT = 'lf-cloud-offer';

    /** The public site's own address when this page is one of its pages, else null. */
    function publicSite() {
        try {
            var site = new URL(String(window.LF_GALLERY_FALLBACK_BASE || '').replace(/\/*$/, '/'));
            return location.protocol === 'https:' && location.origin === site.origin && location.pathname.indexOf(site.pathname) === 0 ? site : null;
        } catch (err) {
            return null;
        }
    }

    /** For the tab's next pages: the box is there at once, and the page does not move. */
    function kept() {
        try {
            return sessionStorage.getItem(KEPT) === 'on';
        } catch (err) {
            return false;
        }
    }

    function keep() {
        try {
            sessionStorage.setItem(KEPT, 'on');
        } catch (err) {
            // a browser that keeps nothing: the next page asks again
        }
    }

    function isOn(links) {
        try {
            return typeof links.cloud === 'string' && new URL(links.cloud).protocol === 'https:';
        } catch (err) {
            return false;
        }
    }

    function run() {
        var box = document.querySelector('.lf-cloud-offer[hidden]');
        var site = box && publicSite();
        if (!site) return;
        if (kept()) {
            box.hidden = false;
            return;
        }
        fetch(new URL(SWITCH, site).href, { cache: 'no-cache', credentials: 'omit' })
            .then(function (answer) {
                return answer.ok ? answer.json() : null;
            })
            .then(function (links) {
                if (!isOn(links)) return;
                keep();
                box.hidden = false;
            })
            .catch(function () {
                // no file, or no network: the box stays hidden
            });
    }

    // Material tells of every page it shows, the first one too. Without it, once the page is there.
    if (typeof document$ !== 'undefined') {
        document$.subscribe(run);
    } else if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', run);
    } else {
        run();
    }
})();
