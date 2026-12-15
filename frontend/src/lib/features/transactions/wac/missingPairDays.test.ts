/**
 * missingPairDays — the days of a missing FX pair, as the average-cost preview writes them after «no rate available».
 *
 * The server sends, for each pair, the days of the movements that asked for a rate (`dates`) and the same days merged into
 * ranges (`ranges`). The text shows the ranges, written the way the interface writes a stretch of days (`formatDayRange`);
 * a pair that carries no ranges shows its dates as they came; a bare pair name carries nothing to show. The expected text
 * is the formatter's own output, never a typed literal: it follows the interface locale.
 */
import {describe, expect, it} from 'vitest';
import {formatDayRange} from '$lib/utils/core/formatAxisDate';
import {missingPairDays} from './missingPairDays';

describe('missingPairDays', () => {
    it('writes each range as a stretch of days, joined by a comma', () => {
        const text = missingPairDays({
            pair: 'USD/EUR',
            dates: ['2026-03-03', '2026-03-04', '2026-03-05', '2026-03-09'],
            ranges: [
                {start: '2026-03-03', end: '2026-03-05'},
                {start: '2026-03-09', end: '2026-03-09'},
            ],
        });
        expect(text).toBe(`${formatDayRange('2026-03-03', '2026-03-05')}, ${formatDayRange('2026-03-09', '2026-03-09')}`);
        expect(text).not.toContain('2026-03-04');
    });

    it('shows the dates as they came when the pair has no ranges', () => {
        expect(missingPairDays({pair: 'USD/EUR', dates: ['2026-03-03', '2026-03-04'], ranges: []})).toBe('2026-03-03, 2026-03-04');
        expect(missingPairDays({pair: 'USD/EUR', dates: ['2026-03-03']})).toBe('2026-03-03');
    });

    it('shows nothing for a bare pair name or a pair with neither', () => {
        expect(missingPairDays('USD/EUR')).toBe('');
        expect(missingPairDays({pair: 'USD/EUR', dates: []})).toBe('');
    });
});
