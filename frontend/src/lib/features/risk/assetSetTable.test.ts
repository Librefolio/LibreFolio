// @vitest-environment jsdom
/**
 * assetSetTable — the lines under a figure and the width of a column that carries a period (29/12/2026).
 *
 * The two tables of Asset Global draw them through `figureLineHtml` and `periodColumnWidth`: one part per line, with no sign
 * between them, and a column that opens wide enough for a period in the reader's language, whatever its title. jsdom has no
 * canvas, so a line counts 7 px a letter; what the browser draws is `risk-lab.spec.ts`'s.
 */
import {beforeAll, describe, expect, it} from 'vitest';
import {setupI18n} from '$test/component';
import {SUPPORTED_LOCALES} from '$lib/i18n';
import {formatDayRange} from '$lib/utils/core/formatAxisDate';

import {figureLineHtml, periodColumnWidth} from './assetSetTable';

describe('figureLineHtml', () => {
    it('stands each part on a line of its own, escaped, with no sign between them', () => {
        const host = document.createElement('div');
        host.innerHTML = figureLineHtml('line', 'first <b>', 'second');
        const parts = [...host.querySelector('[data-testid="line"]')!.children];
        expect(parts.map((part) => part.textContent)).toEqual(['first <b>', 'second']);
        expect(parts.every((part) => part.classList.contains('block'))).toBe(true);
        expect(host.textContent).not.toContain('·');
    });
});

describe.each([...SUPPORTED_LOCALES])('periodColumnWidth, in %s', (locale) => {
    beforeAll(() => setupI18n(locale));

    it('holds any period of two days in different years, beside the cell padding', () => {
        const narrow = periodColumnWidth(0);
        for (let month = 1; month <= 12; month++) {
            const day = `${String(month).padStart(2, '0')}-24`;
            const period = formatDayRange(`2024-${day}`, `2025-${day}`);
            expect(narrow, period).toBeGreaterThanOrEqual(period.length * 7 + 16);
        }
    });

    it('never opens a column narrower than its title', () => {
        expect(periodColumnWidth(900)).toBe(900);
    });
});
