/**
 * Logo fallback
 *
 * The guide shows its own copy of each bank, broker and data-source logo (`hooks/guide_logos.py`). When an image does
 * not load, the next address of `data-lf-fallbacks` is tried: the public guide's copy, then the real site. After the
 * last one the image is hidden, and the name beside it stays.
 */
(function () {
    'use strict';

    function tryNext(img) {
        var rest = (img.getAttribute('data-lf-fallbacks') || '').split(' ').filter(Boolean);
        if (!rest.length) {
            img.style.display = 'none';
            return;
        }
        img.setAttribute('data-lf-fallbacks', rest.slice(1).join(' '));
        img.src = rest[0];
    }

    // An image's error event does not bubble: it is caught on the way down.
    document.addEventListener('error', function (event) {
        var img = event.target;
        if (img instanceof HTMLImageElement && img.hasAttribute('data-lf-fallbacks')) tryNext(img);
    }, true);

    // Images that failed before this script ran sent their event to nobody.
    function sweep() {
        document.querySelectorAll('img[data-lf-fallbacks]').forEach(function (img) {
            if (!img.complete || img.naturalWidth > 0) return;
            var tried = img.getAttribute('src');
            // An SVG without a size of its own has no natural width either: only `decode` tells it from a broken image.
            img.decode().catch(function () {
                if (img.getAttribute('src') === tried) tryNext(img);
            });
        });
    }

    sweep();

    // Material's instant loading replaces the page without loading this script again.
    if (typeof document$ !== 'undefined') {
        document$.subscribe(sweep);
    }
})();
