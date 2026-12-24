<script lang="ts">
    import {Play, RotateCcw} from 'lucide-svelte';

    import {schemas} from '$lib/api';
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {currentLanguage} from '$lib/stores/app/language';
    import DateRangePicker from '$lib/components/ui/date/DateRangePicker.svelte';
    import SimpleSelect from '$lib/components/ui/select/SimpleSelect.svelte';
    import {riskMetadata, riskOutput, singleValue} from '$lib/features/risk/riskTypes';
    import {buildHistoricalReplayParameters} from '$lib/features/risk/riskRequest';
    import type {RiskPanelController} from '$lib/features/risk/riskPanelController.svelte';

    import {amountOnValue, compactCurrencyAmountCopy, formatCompactCurrencyAmount, formatCurrencyAmount} from '../../riskAnalysisHelpers';
    import AssetChip from '../../AssetChip.svelte';
    import {assetStoreVersion, getAssetInfo} from '$lib/stores/reference/assetStore';
    import {warningSentence} from '../warningSentence';
    import TornadoChart from './TornadoChart.svelte';
    import {formatReplayDate, formatReplayShare, replayCoverageWarning, replayExclusions, replayNothingLeft, replayOptions, replaySuggestion, tornadoRows, type ReplayExclusionGroup, type ReplayExclusions, type TornadoRow} from './scenarioHelpers';
    import {formatPercent} from '$lib/utils/core/formatPercent';
    import {uiLocale} from '$lib/stores/app/uiLocale';

    /**
     * L4 rung 1 — historical replay: real returns, from a real period.
     *
     * The closest rung to observed data, and the only one of the three that is
     * not an opinion: it takes today's composition through what actually
     * happened. That is still a *backtest* and not a record — the composition is
     * today's, not the one held at the time.
     *
     * **What it says about the assets it could not replay** (D372, 02/10/2026).
     * The engine leaves out, on its own, every asset whose prices do not cover
     * the period, and this block says so beside the number: the strong warning
     * above the total when most of the portfolio is out, then the excluded
     * assets grouped by reason, with their weight on a portfolio. When the
     * period's edges are what excluded them, the backend proposes the part of
     * the period in which they all have prices, and one click replays it. The
     * section around the block keeps only the status line: its mounts hand it
     * `replaySectionView`, so nothing is read twice.
     *
     * There is no manual exclusion and no stand-in here: the developer removed
     * the first and kept the second for later (`TODO_FUTURI.md`).
     *
     * **D376 (05/10/2026)**: the excluded assets come first, as badges, with the
     * common-period button among them, and the engine no longer sends them as
     * zero bars. The crisis menu offers «No preset»; the period has its quick
     * ranges back, MAX excepted, and a quick range or a typed date drops the
     * crisis. The menu and the date fields share one height, and Run has its own
     * line.
     */
    interface Props {
        controller: RiskPanelController;
        assetNames: Record<number, string>;
        currency: string;
        dateStart: string;
        dateEnd: string;
        /**
         * Whether this surface may state amounts in money — `undefined` means
         * "decide from the answer".
         *
         * Two separate questions hide here, and conflating them produced two
         * wrong designs in a row. **How it is known**: reading the scope off
         * `metadata` is fail-closed, because a caller cannot forget it; a prop
         * alone is fail-open, so a future mount on `asset_set` that omits it
         * brings the euros back. **What is returned**: `''` makes the amount
         * absent, which is right everywhere, whereas a card's `—` is wrong inside
         * a sentence — "would have ended the period at −12.30% —" reads as a
         * number that failed to load, not as one that does not apply.
         *
         * So the default is derived from the payload (the scope is a portfolio)
         * and the prop is an explicit override. On one asset the money comes
         * from `scopeValue` instead, your position (Q17 A1, RN-17).
         */
        showMoney?: boolean;
        /** Your position's value on one asset (Q17 A1): the sentence's money is the return times it; none when null. */
        scopeValue?: number | null;
    }

    let {controller, assetNames, currency, dateStart, dateEnd, showMoney: showMoneyOverride, scopeValue = null}: Props = $props();

    let presetId = $state('');
    /**
     * The replay window follows the panel's window until someone overrides it.
     *
     * Seeding plain state from the prop would freeze the initial value: the
     * reader could narrow the analysis period in the header and then run a
     * replay over the *old* period, with the form showing the old dates and no
     * hint that they stopped being the panel's. An override that starts null
     * keeps the two bound while leaving the box editable.
     */
    let startOverride = $state<string | null>(null);
    let endOverride = $state<string | null>(null);
    let start = $derived(startOverride ?? dateStart);
    let end = $derived(endOverride ?? dateEnd);

    let options = $derived(replayOptions(controller.scenarioCatalog, $currentLanguage));
    /** The crisis menu, «No preset» first: choosing it drops the crisis and keeps the dates (D376). */
    let presetOptions = $derived([{value: '', label: $t('risk.levels.l4.replayPresetNone')}, ...options.map((option) => ({value: option.value, label: option.label}))]);
    /** The chosen crisis's description (CF-6b), or empty for «No preset» or a crisis the catalogue leaves unexplained. */
    let chosenDescription = $derived(options.find((option) => option.value === presetId)?.description ?? '');
    let result = $derived(controller.replayResult);
    let output = $derived(riskOutput(result, schemas.RiskStressOutput));
    let scopeKind = $derived(singleValue(riskMetadata(result)?.scope) ?? '');
    let showMoney = $derived(showMoneyOverride ?? scopeKind === 'portfolio');
    /**
     * One asset (RN-17, Q16-6): the answer is the sentence alone. A bar chart of one row at 100 % — its weight, its
     * contribution, its impact all equal to the total — says nothing the sentence does not. Read off the answer's
     * metadata, like the money: fail-closed.
     */
    let oneAsset = $derived(scopeKind === 'asset');

    /** On one asset you own, the money on your position: the return times its value (Q17 A1); nothing otherwise. */
    function positionAmount(fraction: number): string {
        const amount = amountOnValue(fraction, scopeValue);
        return amount === null ? '' : formatCurrencyAmount(String(amount), currency);
    }
    let rows = $derived(tornadoRows(output));
    let exclusions = $derived(replayExclusions(result));
    let suggestion = $derived(replaySuggestion(result));
    let coverage = $derived(replayCoverageWarning(result));
    let nothingLeft = $derived(replayNothingLeft(result));
    /** The catalogue crisis behind the dates, when one with both ends is chosen. */
    let crisis = $derived.by(() => {
        const option = options.find((candidate) => candidate.value === presetId);
        return option?.start && option.end ? {start: option.start, end: option.end} : null;
    });
    /**
     * The crisis the answer on screen was asked over: set when Run goes out over exactly the
     * crisis's dates. A crisis chosen and then edited by hand is not the question any more, so
     * the note below must not speak of it.
     */
    let askedCrisis = $state<{start: string; end: string} | null>(null);
    /** The proposal lies inside the crisis that was asked and is shorter than it: replaying it covers only part of the crisis. */
    let partOfCrisis = $derived(suggestion !== null && askedCrisis !== null && suggestion.start >= askedCrisis.start && suggestion.end <= askedCrisis.end && (suggestion.start > askedCrisis.start || suggestion.end < askedCrisis.end));

    /** One height for the crisis menu and the period's date fields: the contract both boxes share (D376). */
    const CONTROL_HEIGHT = 'h-8';

    /** Literal keys, one per reason, so the i18n audit finds them. */
    const REASON_KEYS: Record<string, string> = {
        no_prices_in_window: 'risk.levels.l4.replayReasonNoPrices',
        starts_after_window_start: 'risk.levels.l4.replayReasonStartsLate',
        stale_at_window_start: 'risk.levels.l4.replayReasonStaleAtStart',
        stale_at_window_end: 'risk.levels.l4.replayReasonStaleAtEnd',
        missing_fx: 'risk.levels.l4.replayReasonMissingFx',
        zero_price: 'risk.levels.l4.replayReasonZeroPrice',
        manual_exclusion: 'risk.levels.l4.replayReasonManual',
    };

    $effect(() => {
        controller.registerLauncher('replay', run);
    });

    async function run(): Promise<void> {
        askedCrisis = crisis !== null && start === crisis.start && end === crisis.end ? crisis : null;
        await controller.runGuarded('replay', () => ({
            code: 'stress',
            mode: 'current_composition',
            parameters: buildHistoricalReplayParameters({
                start,
                end,
                missingHistoryPolicy: 'manual_proxy_or_exclude',
                proxyAssets: [],
                excludedAssetIds: [],
            }),
        }));
    }

    function applyPreset(id: string): void {
        presetId = id;
        // «No preset» keeps the dates: the period is the same question, only no longer named after a crisis.
        if (id === '') return;
        const option = options.find((candidate) => candidate.value === id);
        if (option?.start) startOverride = option.start;
        if (option?.end) endOverride = option.end;
        // A new period is a new question, so the old answer must go rather than
        // sit under a changed form looking like a reply to it.
        controller.resetAnalysis('replay');
    }

    function changePeriod(nextStart: string, nextEnd: string): void {
        // A quick range or a date typed by hand is no longer the crisis's period.
        presetId = '';
        startOverride = nextStart;
        endOverride = nextEnd;
        controller.resetAnalysis('replay');
    }

    /**
     * What a badge shows for an excluded asset: the asset cache when it knows the asset (icon,
     * type, name), else the page's name, else the id. The cache is read, never loaded: the page
     * that mounts the block owns loading it, and a test that mounts the block alone stays offline.
     */
    function chipAsset(assetId: number): {id: number; display_name: string; icon_url: string | null; asset_type: string | null} {
        void $assetStoreVersion;
        const info = getAssetInfo(assetId);
        return {id: assetId, display_name: info?.display_name ?? assetNames[assetId] ?? `#${assetId}`, icon_url: info?.icon_url ?? null, asset_type: info?.asset_type ?? null};
    }

    /** One click: the proposed dates, and the replay over them. The proposal promises a result, so no second step. */
    function applySuggestion(): void {
        if (!suggestion) return;
        startOverride = suggestion.start;
        endOverride = suggestion.end;
        void run();
    }

    function name(assetId: number): string {
        return assetNames[assetId] ?? `#${assetId}`;
    }

    function reasonLabel(reason: string): string {
        return $t(REASON_KEYS[reason] ?? 'risk.levels.l4.replayReasonOther');
    }

    /**
     * The header names the treatment the backend applied, read off the payload: on a portfolio
     * the excluded weight is carried as cash at zero return, on a selection the assets are
     * omitted, and as soon as one was omitted the residual wording would misdescribe it.
     */
    function excludedHeader(value: ReplayExclusions): string {
        if (value.treatment === 'zero_return_residual' && value.weightTotal !== null) {
            return $t('risk.levels.l4.replayExcludedResidual', {values: {count: value.count, weight: formatReplayShare(value.weightTotal, uiLocale())}});
        }
        return $t('risk.levels.l4.replayExcludedOmitted', {values: {count: value.count}});
    }

    function rowLabel(row: TornadoRow): string {
        return row.assetId === undefined ? (row.bucketId ?? '') : name(row.assetId);
    }

    function rowAmount(row: TornadoRow): string {
        // DF-8h-5: a table, compact; the whole value goes to the copy (`rowAmountCopy`).
        return !showMoney || row.amount === null ? '' : formatCompactCurrencyAmount(String(row.amount), currency);
    }

    function rowAmountCopy(row: TornadoRow): string | null {
        return !showMoney || row.amount === null ? null : compactCurrencyAmountCopy(String(row.amount), currency);
    }
</script>

<div class="space-y-3" data-testid="risk-replay">
    <!-- The two controls share one height (D376: «non mi piace che abbiano un altezza diversa
         dal periodo»), and Run sits on its own line, at the end. -->
    <div class="flex flex-wrap items-end gap-2">
        <div class="flex flex-col gap-1 text-xs text-lf-muted">
            <span>{$t('risk.stress.preset')}</span>
            <SimpleSelect value={presetId} options={presetOptions} compact triggerClass={CONTROL_HEIGHT} dropdownPosition="auto" ariaLabel={$t('risk.stress.preset')} onchange={applyPreset} testId="risk-replay-preset" />
        </div>
        <!-- min-w-0: without it the picker is as wide as its content, and on a phone it sticks out of the page (TL 25/11). -->
        <div class="flex max-w-full min-w-0 flex-col gap-1 text-xs text-lf-muted" data-testid="risk-replay-period">
            <span>{$t('risk.levels.l4.replayPeriod')}</span>
            <!-- The quick ranges are back beside the dates (D376, reversing F3), MAX excepted: its
                 «all history» sentinel is resolved by the page's own date filter, not here. -->
            <DateRangePicker {start} {end} excludePresets={['MAX']} showCustomWindow={false} compact fieldsClass={CONTROL_HEIGHT} onchange={changePeriod} />
        </div>
    </div>
    {#if chosenDescription}
        <!-- CF-6b: what the chosen crisis is about, in the reader's language; nothing for «No preset». -->
        <p class="text-xs text-lf-muted" data-testid="risk-replay-preset-description">{chosenDescription}</p>
    {/if}
    <div class="flex justify-end">
        <Button label={$t('risk.actions.runReplay')} icon={Play} variant="primary" compact busy={controller.replayLoading} onclick={run} data-testid="risk-replay-run" />
    </div>

    {#if output}
        {#if coverage}
            <!-- Above the total: it changes what the total means. -->
            <p class="rounded-lg bg-lf-warning-soft p-2 text-xs font-medium text-lf-warning-on-soft" data-testid="risk-replay-coverage">{warningSentence(coverage, $t)}</p>
        {/if}
        <!-- What was left out comes before the numbers it shapes (D376), with the period that
             would bring it back. -->
        {#if exclusions}
            <div
                class="space-y-2 rounded-lg border border-lf-warning-line bg-lf-warning-soft p-3 text-xs text-lf-warning-on-soft"
                data-testid="risk-replay-excluded"
                data-count={exclusions.count}
                data-treatment={exclusions.treatment ?? undefined}
                data-weight-total={exclusions.weightTotal ?? undefined}
            >
                <p class="font-medium" data-testid="risk-replay-excluded-header">{excludedHeader(exclusions)}</p>
                {@render excludedGroups(exclusions.groups)}
                {@render suggestionButton()}
            </div>
        {:else}
            {@render suggestionButton()}
        {/if}
        <!-- The sentence is withheld, not degraded, when the scope has no aggregate.
             `StressAnalytic._historical` sets `portfolio_return` on every weighted scope —
             0.0 at worst — and leaves it null on the unweighted ones, so this guard
             can never fire on a portfolio. A `—` is right inside a card and wrong
             inside a sentence: a set of assets has no composition return, so the
             per-asset bars below are the whole answer. -->
        {#if output.portfolio_return != null}
            {@const total = output.portfolio_return}
            <p class="text-sm text-lf-secondary" data-testid="risk-replay-total">
                {$t(oneAsset ? 'risk.levels.l4.replayTotalAsset' : 'risk.levels.l4.replayTotal', {
                    values: {
                        percent: `${total < 0 ? '−' : '+'}${formatPercent(Math.abs(total), {scale: 100, signed: false})}`,
                        amount: oneAsset ? positionAmount(total) : !showMoney || output.impact_amount == null ? '' : formatCurrencyAmount(output.impact_amount, currency),
                    },
                })}
            </p>
        {/if}
        {#if !oneAsset}
            <TornadoChart {rows} label={rowLabel} amount={rowAmount} amountCopy={rowAmountCopy} testId="risk-replay-tornado" />
        {/if}
    {:else if nothingLeft}
        <div class="space-y-2 rounded-lg bg-lf-warning-soft p-3 text-xs text-lf-warning-on-soft" data-testid="risk-replay-nothing">
            <p class="font-medium">{$t('risk.levels.l4.replayNothing')}</p>
            {#if exclusions}
                {@render excludedGroups(exclusions.groups)}
            {/if}
            {@render suggestionButton()}
        </div>
    {/if}
</div>

{#snippet excludedGroups(groups: ReplayExclusionGroup[])}
    <ul class="space-y-1.5">
        {#each groups as group (group.reason)}
            <li class="space-y-1" data-testid="risk-replay-excluded-group" data-reason={group.reason}>
                <span data-testid="risk-replay-excluded-reason">{reasonLabel(group.reason)}</span>
                <div class="flex flex-wrap gap-1.5">
                    {#each group.assets as asset (asset.assetId)}
                        <AssetChip asset={chipAsset(asset.assetId)} variant="excluded" testId="risk-replay-excluded-asset" data-asset-id={asset.assetId} data-weight={asset.weight ?? undefined}>
                            {#snippet trailing()}
                                {#if asset.weight !== null}<span class="tabular-nums">{formatReplayShare(asset.weight, uiLocale())}</span>{/if}
                            {/snippet}
                        </AssetChip>
                    {/each}
                </div>
            </li>
        {/each}
    </ul>
{/snippet}

{#snippet suggestionButton()}
    {#if suggestion}
        <div class="flex flex-wrap items-center gap-2">
            <Button
                label={$t('risk.levels.l4.replaySuggested', {values: {start: formatReplayDate(suggestion.start, uiLocale()), end: formatReplayDate(suggestion.end, uiLocale()), count: suggestion.recovers.length}})}
                icon={RotateCcw}
                size="sm"
                compact
                wrap
                onclick={applySuggestion}
                disabled={controller.replayLoading}
                data-testid="risk-replay-suggested"
                data-start={suggestion.start}
                data-end={suggestion.end}
                data-recovers={suggestion.recovers.length}
            />
            {#if partOfCrisis}
                <span class="text-lf-muted" data-testid="risk-replay-suggested-partial">{$t('risk.levels.l4.replaySuggestedPartial')}</span>
            {/if}
        </div>
    {/if}
{/snippet}
