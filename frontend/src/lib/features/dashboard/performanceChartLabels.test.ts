/**
 * What the Performance chart writes (`performanceChartLabels.ts`): the net label with or without its return, the axis tick, the
 * captions' English fallbacks, the colours of a signed amount, and the rich-text label of an axis row. The money and tick formats
 * in every locale and under privacy are pinned through the chart in `PerformanceChart.test.ts`.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import {setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {axisRowBadgeOnly, axisRowLabel, axisRowNameOnly, buildPerformanceLabels, categoryLabel, escapeRichText, netValueText, otherEffectColor, otherEffectDescriptionLabel, palette, returnPlainSuffix, returnSuffix, shortMoney, signValueColor, writtenEffects} from './performanceChartLabels';
import {buildChartRows, type AssetRow, type ChartRow} from './performanceChartRows';
import {formatAxisAmount} from '$lib/components/charts/valueAxisTicks';

const keep = (key: string): string => key;
const labels = buildPerformanceLabels(keep);

function assetRow(over: Partial<AssetRow> = {}): AssetRow {
    return {
        key: 'a',
        kind: 'asset',
        label: 'Alpha',
        assetId: 1,
        assetTicker: 'ALP',
        brokerName: 'B',
        startValue: 1000,
        endValue: 1100,
        net: 100,
        netPct: 0.1,
        isFullySold: false,
        components: {unrealized: 100, realized: 0, income: 0, costs: 0},
        componentPcts: {unrealized: 0.1, realized: null, income: null, costs: null},
        ...over,
    };
}

describe('buildPerformanceLabels', () => {
    it('falls back to the English caption for a key with no message, never to the key', () => {
        expect(labels.periodPnl).toBe('Period P&L');
        expect(labels.otherPeriodEffects).toBe('Other period effects');
        expect(labels.noPeriodPnl).toBe('No P&L in selected period');
        expect(Object.values(labels).some((value) => value.includes('.'))).toBe(false);
    });

    it('takes the translation when there is one', () => {
        expect(buildPerformanceLabels((key) => (key === 'dashboard.income' ? 'Entrate' : key)).income).toBe('Entrate');
    });
});

describe('escapeRichText', () => {
    it('drops the braces ECharts reads as rich-text markup', () => {
        expect(escapeRichText('a{b}c')).toBe('abc');
    });
});

describe('the return beside an amount', () => {
    it('is empty without a finite fraction', () => {
        expect(returnSuffix(null)).toBe('');
        expect(returnPlainSuffix(null)).toBe('');
        expect(returnSuffix(Number.NaN)).toBe('');
        expect(returnPlainSuffix(Number.POSITIVE_INFINITY)).toBe('');
    });

    it('writes the fraction as a percentage, in a small span for the tooltip and in plain text for a label', () => {
        expect(returnPlainSuffix(0.1)).toMatch(/^ \(.*10.*%\)$/);
        expect(returnSuffix(0.1)).toContain('<span style="font-size:10px');
        expect(returnSuffix(0.1)).toContain(returnPlainSuffix(0.1).trim());
    });
});

describe('netValueText', () => {
    const row = assetRow();

    it('adds the return when it fits the available width, and leaves it out when it does not', () => {
        const absolute = netValueText(row, 'EUR', 14, 0);
        const withReturn = netValueText(row, 'EUR', 14, 10_000);
        expect(withReturn.startsWith(absolute)).toBe(true);
        expect(withReturn.length).toBeGreaterThan(absolute.length);
    });

    it('never writes a return for an effect row, or for a row with none', () => {
        const effect = buildChartRows([], [{description: 'fx', category: 'Other', period_pnl: '5'}], 'x')[0] as ChartRow;
        expect(netValueText(effect, 'EUR', 14, 10_000)).toBe(shortMoney(5, 'EUR', true));
        expect(netValueText(assetRow({netPct: null}), 'EUR', 14, 10_000)).toBe(shortMoney(100, 'EUR', true));
    });
});

describe('shortMoney and formatAxisAmount under privacy', () => {
    beforeAll(() => setPrivacyEnabled(true));

    it('keep the sign and the currency readable and put the digits behind the placeholder', () => {
        const money = shortMoney(-2500, 'CHF', true);
        expect(money).toContain('CHF');
        expect(money.startsWith('-') || money.startsWith('−')).toBe(true);
        expect(money).toContain(PRIVACY_PLACEHOLDER);
        expect(money).not.toMatch(/\d/);
        expect(formatAxisAmount(1500)).toContain(PRIVACY_PLACEHOLDER);
        setPrivacyEnabled(false);
    });
});

describe('the other effects of the period that are written', () => {
    const effect = (description: string, period_pnl: string, code: 'fx_on_cash' | null = null) => ({description, code, category: 'Other', period_pnl, broker_id: null, broker_name: null});
    const RESIDUAL = 'Other / reconciliation residual';

    it('leave out a residual that rounds to zero in its currency, on both sides of it', () => {
        for (const [amount, currency] of [
            ['-0.002', 'EUR'],
            ['0.0049', 'EUR'],
            ['0', 'EUR'],
            ['0.4', 'JPY'],
        ] as const) {
            expect(writtenEffects([effect(RESIDUAL, amount)], currency), `${amount} ${currency}`).toEqual([]);
        }
    });

    it('keep a residual from half of the last decimal up', () => {
        for (const [amount, currency] of [
            ['0.005', 'EUR'],
            ['-0.01', 'EUR'],
            ['-0.5', 'JPY'],
        ] as const) {
            expect(writtenEffects([effect(RESIDUAL, amount)], currency), `${amount} ${currency}`).toHaveLength(1);
        }
    });

    it('keep a residual whose amount is missing: unknown is not zero', () => {
        expect(writtenEffects([effect(RESIDUAL, null as unknown as string)], 'EUR')).toHaveLength(1);
    });

    it('keep every other effect, however small, in its order', () => {
        const effects = [effect('FX on cash', '0.001', 'fx_on_cash'), effect('Unallocated costs', '-0.001'), effect(RESIDUAL, '0.001')];
        expect(writtenEffects(effects, 'EUR')).toEqual(effects.slice(0, 2));
    });
});

describe('the colour of a signed amount', () => {
    it('is the gain colour above zero, the loss colour below, and the neutral one at zero', () => {
        const colors = palette(false);
        expect(signValueColor(1, 'EUR', false, undefined)).toBe(colors.positive);
        expect(signValueColor(-1, 'EUR', false, undefined)).toBe(colors.negative);
        expect(signValueColor(0, 'EUR', false, undefined)).not.toBe(colors.positive);
        expect(signValueColor(0, 'EUR', false, undefined)).not.toBe(colors.negative);
        expect(palette(true).positive).not.toBe(colors.positive);
    });

    it('is neutral for an amount written as zero, at the decimals of its currency', () => {
        const colors = palette(false);
        const zero = signValueColor(0, 'EUR', false, undefined);
        for (const [amount, currency] of [
            [0.004, 'EUR'],
            [-0.004, 'EUR'],
            [0.4, 'JPY'],
            [-0.4, 'JPY'],
        ] as const) {
            expect(shortMoney(amount, currency), 'it is written without a sign').not.toMatch(/[+\-−]/);
            expect(signValueColor(amount, currency, false, undefined), `${amount} ${currency}`).toBe(zero);
        }
        expect(signValueColor(0.005, 'EUR', false, undefined)).toBe(colors.positive);
        expect(signValueColor(-0.5, 'JPY', false, undefined)).toBe(colors.negative);
    });

    it('colours an effect by its category: income, cost, or the other colour', () => {
        const colors = palette(false);
        expect(otherEffectColor('Income', false)).toBe(colors.income);
        expect(otherEffectColor('Cost', false)).toBe(colors.costs);
        expect(otherEffectColor('Anything else', false)).toBe(colors.other);
    });
});

describe('categoryLabel and otherEffectDescriptionLabel', () => {
    it('translate the backend enum and its fixed English descriptions, and pass the rest through', () => {
        const t = (key: string): string => (key.startsWith('dashboard.') ? `T:${key.slice(10)}` : key);
        expect(categoryLabel(t, 'Income')).toBe('T:categoryIncome');
        expect(categoryLabel(t, 'Mystery')).toBe('Mystery');
        expect(otherEffectDescriptionLabel(t, 'Unallocated income', null)).toBe('T:unallocatedIncome');
        expect(otherEffectDescriptionLabel(t, 'whatever', 'fx_on_cash')).toBe('T:fxOnCash');
        expect(otherEffectDescriptionLabel(t, 'Free text', null)).toBe('Free text');
    });

    it('fall back to the backend text when the key has no message', () => {
        expect(categoryLabel(keep, 'Cost')).toBe('Cost');
        expect(otherEffectDescriptionLabel(keep, 'Transfers at market value', null)).toBe('Transfers at market value');
    });
});

describe('the axis row label', () => {
    it('writes the name and an Open or Closed badge for an asset, the name alone for an effect, and the section as a section', () => {
        expect(axisRowLabel(assetRow(), labels, keep)).toBe('{name|Alpha} {openBadge|Open}');
        expect(axisRowLabel(assetRow({isFullySold: true}), labels, keep)).toBe('{name|Alpha} {closedBadge|Closed}');
        const rows = buildChartRows([assetRow() as never], [{description: 'Fee {x}', category: 'Cost', period_pnl: '-1'}], 'Effects');
        expect(axisRowLabel(rows[1], labels, keep)).toBe('{section|Effects}');
        expect(axisRowLabel(rows[2], labels, keep)).toBe('{name|Fee x}');
    });

    it('cuts a long name, and on a narrow screen writes the ticker and moves the badge to its own text', () => {
        const long = assetRow({label: 'A'.repeat(60)});
        expect(axisRowLabel(long, labels, keep).length).toBeLessThan(60);
        expect(axisRowNameOnly(assetRow(), keep)).toBe('{name|Alpha (ALP)}');
        expect(axisRowBadgeOnly(assetRow(), labels)).toBe('{openBadge|Open}');
        expect(axisRowBadgeOnly(assetRow({isFullySold: true}), labels)).toBe('{closedBadge|Closed}');
    });
});

describe('shortMoney — the currency’s own decimals (FMT-1)', () => {
    // No currency is loaded here: the symbol is the code, so it follows the number.
    it('under a thousand: none for JPY, three for KWD, none for a whole amount', () => {
        expect(shortMoney(999.6, 'JPY', false)).toBe('1,000 JPY');
        expect(shortMoney(12.5, 'KWD', false)).toBe('12.500 KWD');
        expect(shortMoney(12, 'KWD', false)).toBe('12 KWD');
        expect(shortMoney(12.5, 'EUR', false)).toBe('12.50 EUR');
    });
});
