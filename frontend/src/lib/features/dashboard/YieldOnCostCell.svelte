<script lang="ts">
    import {Info} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import {describedBy} from '$lib/components/ui/feedback/describedBy';
    import {currentLanguage} from '$lib/stores/app/language';
    import {currencyStoreVersion, ensureCurrenciesLoaded} from '$lib/stores/reference/currencyStore';
    import {formatAxisDate} from '$lib/utils/core/formatAxisDate';
    import {formatCurrencyPairPlain, formatExactCurrencyAmountPlain, formatPairSlugPlain} from '$lib/utils/currency/currencyFormat';
    import {floatDecimalText} from '$lib/utils/core/formatFixed';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {translateOr} from '$lib/utils/core/translateOr';

    type YieldOnCostStatus = 'available' | 'no_income' | 'unavailable';
    type YieldOnCostReason = 'insufficient_history' | 'income_without_eligible_quantity' | 'replay_inconsistent' | 'invalid_split' | 'missing_fx' | 'missing_wac' | 'non_positive_wac' | 'negative_net_income' | 'short_position';

    interface FxProvenance {
        purpose: 'income' | 'wac';
        rate_date: string;
        from_currency: string;
        to_currency: string;
        days_back: number;
        stale?: boolean;
    }

    interface Provenance {
        window_start: string;
        window_end: string;
        first_pair_transaction_date: string | null;
        gross_income_per_unit: {code: string; amount: string | number} | null;
        fx: FxProvenance[];
        issue_date: string | null;
        issue_pair: string | null;
    }

    interface YieldOnCostLike {
        status: YieldOnCostStatus;
        value: string | number | null;
        reason: YieldOnCostReason | null;
        provenance: Provenance;
    }

    interface Props {
        result: YieldOnCostLike;
    }

    let {result}: Props = $props();
    void $currencyStoreVersion;
    ensureCurrenciesLoaded($currentLanguage);

    function label(key: string, fallback: string): string {
        return translateOr($t, key, fallback);
    }

    function labelWithValues(key: string, fallback: string, values: Record<string, string>): string {
        const filled = Object.entries(values).reduce((message, [name, value]) => message.replace(`{${name}}`, value), fallback);
        return translateOr((id) => $t(id, {values}), key, filled);
    }

    function reasonLabel(reason: string | null | undefined): string {
        const labels: Record<string, [string, string]> = {
            insufficient_history: ['dashboard.yieldOnCostReasons.insufficientHistory', 'History at this broker is shorter than one year.'],
            income_without_eligible_quantity: ['dashboard.yieldOnCostReasons.incomeWithoutEligibleQuantity', 'A recorded payment has no quantity held on the previous day.'],
            replay_inconsistent: ['dashboard.yieldOnCostReasons.replayInconsistent', 'Purchase, sale, or transfer history cannot be reconstructed correctly.'],
            invalid_split: ['dashboard.yieldOnCostReasons.invalidSplit', 'A linked split is inconsistent with the recorded quantities.'],
            missing_fx: ['dashboard.yieldOnCostReasons.missingFx', 'The exchange rate required for a payment is unavailable.'],
            missing_wac: ['dashboard.yieldOnCostReasons.missingWac', 'The average purchase price (WAC) is unavailable.'],
            non_positive_wac: ['dashboard.yieldOnCostReasons.nonPositiveWac', 'The average purchase price (WAC) is zero or negative.'],
            negative_net_income: ['dashboard.yieldOnCostReasons.negativeNetIncome', 'Corrections exceed the income of the last year.'],
            short_position: ['dashboard.yieldOnCostReasons.shortPosition', 'A short position receives no dividends or interest.'],
        };
        const entry = reason ? labels[reason] : undefined;
        return entry ? label(entry[0], entry[1]) : label('dashboard.yieldOnCostUnavailable', 'Yield on Cost is unavailable.');
    }

    function formatDate(value: string): string {
        return formatAxisDate(uiLocale(), value, true);
    }

    function fxLines(provenance: Provenance): string[] {
        const unique = new Map(provenance.fx.filter((entry) => entry.from_currency !== entry.to_currency).map((entry) => [`${entry.from_currency}/${entry.to_currency}/${entry.rate_date}`, entry]));
        const lines = [...unique.values()].map(
            (entry) =>
                `${label('dashboard.yieldOnCostFxPair', 'Conversion')}: ${formatCurrencyPairPlain(entry.from_currency, entry.to_currency, 'conversion')} · ${label('dashboard.yieldOnCostFxRateDate', 'rate from')} ${formatDate(entry.rate_date)}${entry.stale ? ` · ⚠ ${labelWithValues('dashboard.yieldOnCostFxStale', 'old rate: {days} days before', {days: String(entry.days_back)})}` : ''}`,
        );
        return lines.length > 3 ? [...lines.slice(0, 3), `… (+${lines.length - 3})`] : lines;
    }

    function periodLine(provenance: Provenance): string {
        return `${label('dashboard.yieldOnCostPeriod', 'Period')}: ${formatDate(provenance.window_start)} – ${formatDate(provenance.window_end)}`;
    }

    function availableTooltip(provenance: Provenance, value: number): string {
        const lines = [`${label('dashboard.yieldOnCostValue', 'Yield on Cost')}: ${formatPercent(value, {scale: 100, signed: false})}`];
        if (provenance.gross_income_per_unit) {
            // DF-8h-6: a help is a detail, every digit of the backend's decimal (the shortest decimal of a number, never an exponent)
            const amount = provenance.gross_income_per_unit.amount;
            const text = typeof amount === 'number' ? (floatDecimalText(amount) ?? String(amount)) : amount;
            lines.push(`${label('dashboard.yieldOnCostGrossPerUnit', 'Gross income per unit')}: ${formatExactCurrencyAmountPlain(text, provenance.gross_income_per_unit.code, {minFraction: 0})}`);
        }
        lines.push(periodLine(provenance));
        lines.push(...fxLines(provenance));
        return lines.join('\n');
    }

    function unavailableTooltip(reason: YieldOnCostReason | null, provenance: Provenance): string {
        const lines = [label('dashboard.yieldOnCostUnavailable', 'Yield on Cost unavailable')];
        if (reason === 'missing_fx' && provenance.issue_pair && provenance.issue_date) {
            lines.push(
                labelWithValues('dashboard.yieldOnCostReasons.missingFxDetails', 'The {pair} exchange rate required for the calculation is missing on {date}.', {
                    pair: formatPairSlugPlain(provenance.issue_pair),
                    date: formatDate(provenance.issue_date),
                }),
            );
            return lines.join('\n');
        }
        lines.push(reasonLabel(reason));
        if (provenance.issue_date) lines.push(`${label('dashboard.yieldOnCostIssueDate', 'Payment date')}: ${formatDate(provenance.issue_date)}`);
        if (reason === 'insufficient_history' && provenance.first_pair_transaction_date) {
            lines.push(`${label('dashboard.yieldOnCostFirstTransaction', 'First transaction')}: ${formatDate(provenance.first_pair_transaction_date)}`);
        }
        lines.push(...fxLines(provenance));
        return lines.join('\n');
    }

    function noIncomeTooltip(provenance: Provenance): string {
        return [label('dashboard.yieldOnCostNoIncomeTitle', 'No income recorded'), label('dashboard.yieldOnCostNoIncome', 'No dividends or interest in the last year.'), periodLine(provenance)].join('\n');
    }

    /** A help's first line is the button's name, the rest its description (85 BTN-9, group 2): the whole help as the
     *  name was read in full at every focus. */
    const nameOf = (help: string): string => help.split('\n')[0];
    const descriptionOf = (help: string): string | undefined => help.split('\n').slice(1).join(' ') || undefined;

    let numericValue = $derived(Number(result.value));
    let availableText = $derived(formatPercent(numericValue, {scale: 100, signed: false}));
</script>

{#if result.status === 'available'}
    <Tooltip text={availableTooltip(result.provenance, numericValue)} position="top" maxWidth="360px" interactiveChild={true}>
        <button type="button" class="font-medium tabular-nums text-lf-secondary" aria-label={nameOf(availableTooltip(result.provenance, numericValue))} use:describedBy={descriptionOf(availableTooltip(result.provenance, numericValue))} data-testid="yield-on-cost-value">
            {availableText}
        </button>
    </Tooltip>
{:else if result.status === 'no_income'}
    <Tooltip text={noIncomeTooltip(result.provenance)} position="top" maxWidth="340px" interactiveChild={true}>
        <button type="button" class="font-medium tabular-nums text-lf-muted" aria-label={nameOf(noIncomeTooltip(result.provenance))} use:describedBy={descriptionOf(noIncomeTooltip(result.provenance))} data-testid="yield-on-cost-no-income"> - </button>
    </Tooltip>
{:else if result.status === 'unavailable'}
    {@const tooltip = unavailableTooltip(result.reason, result.provenance)}
    <span class="inline-flex items-center justify-end gap-1 text-lf-muted" data-testid="yield-on-cost-unavailable">
        <span aria-hidden="true">-</span>
        <Tooltip text={tooltip} position="top" maxWidth="360px" interactiveChild={true}>
            <button type="button" class="inline-flex text-lf-warning" aria-label={nameOf(tooltip)} use:describedBy={descriptionOf(tooltip)} data-testid="yield-on-cost-info">
                <Info size={13} />
            </button>
        </Tooltip>
    </span>
{/if}
