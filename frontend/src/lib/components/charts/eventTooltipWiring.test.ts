/**
 * What the pages hand the price chart for its event tooltip (L10): each event marker carries the emoji of its type, written
 * by the backend's type table (`getEventTypeEmoji`), and the quote base of its asset, so the tooltip can say «per N units».
 * The chart is a primitive and never imports a feature, so the pages write both on the marker; the type table is fetched on
 * the page itself (`ensureTypesLoaded`), otherwise a direct visit shows the 📌 fallback until the transactions page was opened.
 *
 * Source-reading pins, as the pages are too big to mount: the markers are built by `buildChartEventMarkers` (asset page) and
 * `fxDetailEventMarkers` (FX page), whose own tests read the values.
 */
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {describe, expect, it} from 'vitest';

const read = (...parts: string[]): string => readFileSync(join(process.cwd(), 'src', ...parts), 'utf8');

describe('the asset page feeds the event tooltip', () => {
    const page = read('routes', '(app)', 'assets', '[id]', '+page.svelte');

    it("hands the overlays module the type table's emoji and the asset's quote base, and redraws when the table arrives", () => {
        expect(page).toMatch(/get eventTypeEmoji\(\) \{[^}]*\$typesVersion[^}]*return getEventTypeEmoji/s);
        expect(page).toMatch(/get assetQuoteBase\(\) \{\s*return assetInfo\?\.quote_base_quantity/);
        expect(page).toContain('quote_base_quantity: a.quote_base_quantity');
    });

    it('fetches the type table on the page', () => {
        expect(page).toMatch(/ensureTypesLoaded\(\)/);
    });
});

describe('the FX page feeds the event tooltip', () => {
    const page = read('routes', '(app)', 'fx', '[pair]', '+page.svelte');

    it('hands the emoji of the type table to its markers, and fetches the table', () => {
        expect(page).toMatch(/fxDetailEventMarkers\([^;]*getEventTypeEmoji/s);
        expect(page).toContain('$typesVersion');
        expect(page).toMatch(/ensureTypesLoaded\(\)/);
    });

    it('lists the quote base with the assets the markers are named from', () => {
        expect(page).toContain('quote_base_quantity');
    });
});
