import {describe, expect, it} from 'vitest';
import {SIGN_BADGE, SIGN_TEXT, marketDeltaClass, signTone} from './toneClasses';

const SURFACES = Object.keys(SIGN_TEXT) as (keyof typeof SIGN_TEXT)[];

describe('signTone — one rule for the sign of a figure', () => {
    it.each(SURFACES)('%s: gain above zero, loss below, and a zero is neither', (surface) => {
        const tones = SIGN_TEXT[surface];
        expect(signTone(0.01, surface)).toBe(tones.gain);
        expect(signTone(-0.01, surface)).toBe(tones.loss);
        for (const zero of [0, -0]) {
            expect(signTone(zero, surface)).toBe(tones.zero);
        }
        expect(tones.zero, 'the neutral is not one of the two verdicts').not.toBe(tones.gain);
        expect(tones.zero).not.toBe(tones.loss);
    });

    it('a price delta of zero is neutral too, and so is a missing one', () => {
        expect(marketDeltaClass(0)).toBe(SIGN_TEXT.market.zero);
        expect(marketDeltaClass(null)).toBe(SIGN_TEXT.market.none);
        expect(marketDeltaClass(1)).toBe(SIGN_TEXT.market.gain);
    });
});

describe('SIGN_BADGE — a sign is an outline, only a state fills its badge (round 5, D9)', () => {
    it.each(['gain', 'loss'] as const)('%s: its text and its line, on the card', (sign) => {
        expect(SIGN_BADGE[sign].split(' ').sort()).toEqual(['bg-lf-card', 'border', `border-lf-${sign}-line`, `text-lf-${sign}`]);
    });
});
