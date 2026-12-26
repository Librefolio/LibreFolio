// @vitest-environment jsdom
/**
 * DF-8h-6: the Yield on Cost help is a detail, so the gross income per unit it names keeps every digit (it was cut to 6
 * decimals through a float). Read from the button's accessible description, which carries the help's lines after its
 * first one; the digits are typed under an English UI on an en-US browser.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';

vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

import {render, screen, setupI18n} from '$test/component';
import {get} from 'svelte/store';
import {_} from '$lib/i18n';
import YieldOnCostCell from './YieldOnCostCell.svelte';

beforeAll(async () => {
    await setupI18n();
});

function provenance(amount: string | number) {
    return {
        window_start: '2025-01-01',
        window_end: '2025-12-31',
        first_pair_transaction_date: null,
        gross_income_per_unit: {code: 'USD', amount},
        fx: [],
        issue_date: null,
        issue_pair: null,
    };
}

function description(): string {
    const button = screen.getByTestId('yield-on-cost-value');
    const ids = (button.getAttribute('aria-describedby') ?? '').split(/\s+/).filter(Boolean);
    return ids.map((id) => document.getElementById(id)?.textContent ?? '').join(' ');
}

describe('YieldOnCostCell — the gross income per unit with every digit (DF-8h-6)', () => {
    it('0.000001234567 USD reads whole, not cut to 6 decimals', () => {
        render(YieldOnCostCell, {props: {result: {status: 'available', value: '0.05', reason: null, provenance: provenance('0.000001234567')}}});
        expect(description()).toContain('0.000001234567');
    });

    it('a number from the API reads its shortest decimal, never an exponent: 1e-7 → 0.0000001', () => {
        render(YieldOnCostCell, {props: {result: {status: 'available', value: '0.05', reason: null, provenance: provenance(1e-7)}}});
        expect(description()).toContain('0.0000001');
        expect(description()).not.toMatch(/e-7/);
    });
});

describe('YieldOnCostCell — a short position says its own reason (SH-5)', () => {
    it('reads short_position as «no dividends or interest», not as the generic sentence', () => {
        render(YieldOnCostCell, {props: {result: {status: 'unavailable', value: null, reason: 'short_position', provenance: {...provenance('0'), gross_income_per_unit: null}}}});
        const help = screen.getByTestId('yield-on-cost-info');
        const ids = (help.getAttribute('aria-describedby') ?? '').split(/\s+/).filter(Boolean);
        const text = [help.getAttribute('aria-label') ?? '', ...ids.map((id) => document.getElementById(id)?.textContent ?? '')].join(' ');

        expect(text).toContain(get(_)('dashboard.yieldOnCostReasons.shortPosition'));
    });
});
