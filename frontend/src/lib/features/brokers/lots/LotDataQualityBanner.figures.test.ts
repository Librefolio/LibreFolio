// @vitest-environment jsdom
/**
 * LotDataQualityBanner — the figures of the Lots analysis warnings, written like the rest of the app (lot 66 IMP-AMT,
 * testlist 3.15). Component test (Vitest + jsdom).
 *
 * The case the developer met: a fee linked to a trade after the end of the analysis. The engine sends
 * `ASSET_COST_LINKED_PARENT_AFTER_RANGE` with no lot, `target_amount: "5.000000"` and `target_currency: "EUR"`, and the
 * banner wrote «… of 5.000000 EUR …». The contract, one test per message family that carries a figure:
 *   - the four orphan-pool messages write `target_amount` through the shared money formatter (en-US digits, symbol,
 *     flag, code) and say the currency once, through the amount;
 *   - privacy turned on in place masks the number and keeps the currency; turned off, the figure comes back;
 *   - a pool stated in a currency that is not an ISO code keeps that currency after the number;
 *   - `missing_quantity` is a lot quantity: the locale number without trailing zeros, masked in place under privacy
 *     (an issue that fails the replay goes to `LotAnalysisFailedNotice`, which formats it on its own; one that does
 *     not reaches the banner).
 * Nothing compares a wording: the assertions look for the formatted figure (built by Intl for en-US) and for the raw
 * one, inside the one message line the unfolded banner draws. `getCurrencyInfo` is stubbed: a unit run has no currency
 * cache. Sample figures only.
 *
 * Registered in `scripts/test_runner/_frontend_broker.py`, next to `LotDataQualityBanner.test.ts`.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {flushSync} from 'svelte';
import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import * as currencyStore from '$lib/stores/reference/currencyStore';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import type {DataQualityIssue} from '$lib/components/ui/feedback/DataQualityBanner.svelte';
import LotDataQualityBanner from './LotDataQualityBanner.svelte';

const EUR: currencyStore.CurrencyInfo = {code: 'EUR', name: 'Euro', symbol: '€', flag_emoji: '🇪🇺', country_codes: [], country_names: []};

/** A number as Intl writes it in en-US (the interface locale of an English UI on jsdom). */
function en(value: number, min = 2, max = min): string {
    return new Intl.NumberFormat('en-US', {minimumFractionDigits: min, maximumFractionDigits: max}).format(value);
}

const AMOUNT = `${en(5)} € 🇪🇺 EUR`;
const MASKED_AMOUNT = `${PRIVACY_PLACEHOLDER} € 🇪🇺 EUR`;

const POOLS: ReadonlyArray<[string, string]> = [
    ['ASSET_COST_LINKED_PARENT_AFTER_RANGE', 'dataQuality.assetCostLinkedParentAfterRange'],
    ['ASSET_COST_LINKED_INCOME_NO_ELIGIBLE_LOTS', 'dataQuality.assetCostLinkedIncomeNoEligibleLots'],
    ['ASSET_COST_NO_ELIGIBLE_LOTS', 'dataQuality.assetCostNoEligibleLots'],
    ['ASSET_INCOME_NO_ELIGIBLE_LOTS', 'dataQuality.assetIncomeNoEligibleLots'],
];

/** An orphan pool issue as `_build_data_quality_report` serialises it: no lot, sample figures. */
function pool(code: string, key: string, amount = '5.000000', currency = 'EUR'): DataQualityIssue {
    return {
        domain: 'PORTFOLIO',
        code,
        severity: 'warning',
        message_i18n_key: key,
        message_params: {transaction_id: 9201, lot_id: null, broker_id: 3, related_transaction_id: null, economic_type: 'FEE', as_of_date: '2025-05-02', target_amount: amount, target_currency: currency, parent_transaction_id: 9202, parent_date: '2025-06-10'},
    };
}

/** The quantity issue of a replay that removes more than the broker held, kept in the banner (sample, no lot). */
const SHORTFALL: DataQualityIssue = {
    domain: 'PORTFOLIO',
    code: 'FIFO_SOURCE_QUANTITY_MISSING',
    severity: 'warning',
    message_i18n_key: 'dataQuality.fifoSourceQuantityMissing',
    message_params: {transaction_id: 9203, lot_id: null, broker_id: 3, related_transaction_id: null, missing_quantity: '3.500000'},
};

/** Mount the banner on one issue and unfold it; it mounts folded. */
async function mountUnfolded(issue: DataQualityIssue): Promise<void> {
    render(LotDataQualityBanner, {issues: [issue], lotDates: new Map()});
    const toggle = screen.getByTestId('lot-data-quality-toggle');
    await fireEvent.click(toggle);
    expect(toggle, 'unfolded').toHaveAttribute('aria-expanded', 'true');
}

/** The one message line of `issue`'s block, whitespace runs read as one space; the catalogue must have worded it. */
function message(issue: DataQualityIssue): string {
    const lines = within(screen.getByTestId(`lot-data-quality-issue-${issue.code}`)).getAllByTestId('lot-data-quality-message');
    expect(lines, 'presence barrier: one line for the issue').toHaveLength(1);
    const text = (lines[0].textContent ?? '').replace(/\s+/g, ' ');
    expect(text, 'control: the catalogue words the issue').not.toContain(issue.message_i18n_key);
    return text;
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    setPrivacyEnabled(false);
    vi.spyOn(currencyStore, 'getCurrencyInfo').mockImplementation((code: string) => (code === 'EUR' ? EUR : {code, name: code, symbol: code, flag_emoji: '🏳️', country_codes: [], country_names: []}));
});

afterEach(() => {
    cleanup();
    setPrivacyEnabled(false);
    vi.restoreAllMocks();
});

describe('LotDataQualityBanner — the amount of an orphan pool (66 IMP-AMT)', () => {
    it.each(POOLS)('%s: the amount through the money formatter, never as sent, its currency said once', async (code, key) => {
        const issue = pool(code, key);
        await mountUnfolded(issue);
        expect(message(issue)).toContain(AMOUNT);
        expect(message(issue)).not.toContain('5.000000');
        expect(message(issue)).not.toMatch(/EUR\s*EUR/);
    });

    it('the orphan fee of testlist 3.15: privacy turned on in place masks the number and keeps the currency; off brings it back', async () => {
        const [code, key] = POOLS[0];
        const issue = pool(code, key);
        await mountUnfolded(issue);
        expect(message(issue)).toContain(AMOUNT);

        setPrivacyEnabled(true);
        flushSync();
        expect(message(issue)).toContain(MASKED_AMOUNT);
        expect(message(issue)).not.toContain(AMOUNT);

        setPrivacyEnabled(false);
        flushSync();
        expect(message(issue)).toContain(AMOUNT);
    });

    it('a pool in a currency that is not an ISO code keeps its currency after the number, masked under privacy', async () => {
        const [code, key] = POOLS[3];
        const issue = pool(code, key, '0.12500000', 'USDT');
        await mountUnfolded(issue);
        expect(message(issue)).toContain(`${en(0.125, 2, 10)} USDT`);
        expect(message(issue)).not.toContain('0.12500000');

        setPrivacyEnabled(true);
        flushSync();
        expect(message(issue)).toContain(`${PRIVACY_PLACEHOLDER} USDT`);
    });
});

describe('LotDataQualityBanner — the quantity a replay misses (66 IMP-AMT)', () => {
    it('writes it without trailing zeros, and masks it in place under privacy as a lot quantity', async () => {
        await mountUnfolded(SHORTFALL);
        expect(message(SHORTFALL)).toContain(` ${en(3.5, 1)} `);
        expect(message(SHORTFALL)).not.toContain('3.500000');

        setPrivacyEnabled(true);
        flushSync();
        expect(message(SHORTFALL)).toContain(` ${PRIVACY_PLACEHOLDER} `);
        expect(message(SHORTFALL)).not.toContain(en(3.5, 1));

        setPrivacyEnabled(false);
        flushSync();
        expect(message(SHORTFALL)).toContain(` ${en(3.5, 1)} `);
    });
});
