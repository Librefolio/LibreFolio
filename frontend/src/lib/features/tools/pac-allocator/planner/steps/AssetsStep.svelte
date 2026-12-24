<script lang="ts">
    import {onDestroy, onMount, untrack} from 'svelte';
    import {Briefcase, ExternalLink, LoaderCircle, Pencil, Plus, Trash2} from 'lucide-svelte';
    import {t} from '$lib/i18n';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {scrollOnOverflow} from '$lib/actions/scrollOnOverflow';
    import AssetIcon from '$lib/features/assets/AssetIcon.svelte';
    import OrderableList from '$lib/components/ui/OrderableList.svelte';
    import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
    import ExactDecimalInput from '$lib/components/ui/input/ExactDecimalInput.svelte';
    import AssetPickerPanel from '$lib/components/ui/select/AssetPickerPanel.svelte';
    import {assetSelectOrder} from '$lib/components/ui/select/assetPicker';
    import {currentLanguage} from '$lib/stores/app/language';
    import {assetStoreVersion, ensureAssetsLoaded, getAllAssets, getAssetInfo} from '$lib/stores/reference/assetStore';
    import {overflowScrollTextClass} from '$lib/utils/overflowScroll';
    import {AddedAssetFacts} from '../assetRead.svelte';
    import {CategoryLabels} from '../categoryLabels.svelte';
    import {draftAssetFromInfo, domainAssetKey, isIndexAssetClass, setPriceManual} from '../copies';
    import {compareDecimal} from '$lib/utils/core/exactDecimal';
    import {EXPOSURE_DIMENSIONS, type DraftAsset, type DraftExposure, type ExposureDimension, type PlannerDraft, type RemovalImpact} from '../draft.svelte';
    import {previewReasonKey} from '../issues';
    import {formatPlannerDate, formatPlannerPercentUnits, formatPlannerPlainDecimal, formatPlannerPricePlain, plannerPlainDecimalCount} from '../format';
    import {DIMENSION_FALLBACKS} from '../labels';
    import {BADGE, HINT, HOLD, INPUT, NOTICE} from '../ui';
    import AutoManualToggle from '../shared/AutoManualToggle.svelte';
    import CurrencyCode from '../shared/CurrencyCode.svelte';
    import HelpTip from '../shared/HelpTip.svelte';
    import OriginBadge from '../shared/OriginBadge.svelte';
    import RemovalConfirm from '../shared/RemovalConfirm.svelte';
    import AssetEditor from './AssetEditor.svelte';
    import OwnedAssetsDialog from './OwnedAssetsDialog.svelte';
    import PositionsTable from './PositionsTable.svelte';
    import {FxRateReader} from '../fxRead.svelte';
    import type {PlannerPreview} from '../preview.svelte';
    import {getPlannerProfile, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();
    const KEY = 'tools.pacAllocator.planner.assets';
    /** Categories shown on a card line; the rest open in a tooltip. */
    const VISIBLE_CATEGORIES = 3;
    /** The type is a single value, already in the card header: the composition lists only these. */
    const COMPOSITION_DIMENSIONS = EXPOSURE_DIMENSIONS.filter((dimension) => dimension !== 'asset_type');

    interface Props {
        draft: PlannerDraft;
        accountGeneration: number;
        /** The draft's preview: the Rebalancer's positions show its gains; none in a mount without the shell. */
        preview?: PlannerPreview | null;
    }

    let {draft, accountGeneration, preview = null}: Props = $props();

    // The Rebalancer's reader also copies the user's positions in an Asset added by search (Q-F3a-5a).
    const reader = new AddedAssetFacts({positions: profile.positions});
    const labels = new CategoryLabels();
    onDestroy(() => reader.stop());

    // A position in another currency needs a rate for its gain: the pending ones are read here with the FX step's reader
    // (PN §9.10), which remembers them for that step. The Rebalancer only: the PAC has no positions.
    const rates = profile.positions ? new FxRateReader() : null;
    onDestroy(() => rates?.stop());
    /** Pairs asked while the step is open: a failed read is repeated by «Retry», or along with a new pair, never on its own. */
    const askedRates = new Set<string>();
    $effect(() => {
        if (!rates) return;
        const pending = rates.pending(draft);
        const required = draft.requiredPairs;
        untrack(() => {
            // A pair no longer needed may come back: it is asked again then.
            for (const pair of askedRates) if (!required.includes(pair)) askedRates.delete(pair);
            if (pending.every((pair) => askedRates.has(pair))) return;
            // Every pending pair travels: a new read drops the error, so the failed ones must be in it.
            for (const pair of pending) askedRates.add(pair);
            void rates.read(draft, pending, accountGeneration);
        });
    });
    const busy = $derived(reader.busy || (rates?.busy ?? false));
    /** The read that could not be made, shown with its «Retry»: the Assets' first, then the rates'. */
    const failed = $derived(reader.error ? reader : rates?.error ? rates : null);
    let owning = $state(false);
    let editing = $state<{key: string | null} | null>(null);
    let removal = $state<{key: string; name: string; impact: RemovalImpact} | null>(null);
    let searchValue = $state<number | null>(null);

    const inDraft = $derived(new Set(draft.data.assets.map((asset) => asset.key)));
    let catalogueLoading = $state(true);
    /** What the search offers: the Assets of LibreFolio the plan does not hold yet, without the indices, in the Risk picker's order. */
    const catalogue = $derived.by(() => {
        void $assetStoreVersion;
        return assetSelectOrder(getAllAssets().filter((info) => !isIndexAssetClass(info.asset_type) && !inDraft.has(domainAssetKey(info.id))));
    });

    $effect(() => {
        const language = $currentLanguage;
        untrack(() => labels.load(language));
    });

    // Assets restored with the draft, or left mid-read when the step was closed, are read once here.
    onMount(() => {
        // The picker lists the cache: a failed load leaves it empty, the manual Asset stays available.
        void ensureAssetsLoaded()
            .catch(() => {})
            .finally(() => (catalogueLoading = false));
        const pending = reader.pending(draft);
        if (pending.length > 0) readFacts(pending);
    });

    function addFromSearch(id: number): void {
        const info = getAssetInfo(id);
        if (info && !inDraft.has(domainAssetKey(id))) {
            draft.addAsset(draftAssetFromInfo(info));
            readFacts([id]);
        }
        queueMicrotask(() => (searchValue = null));
    }

    function readFacts(assetIds: number[]): void {
        void reader.read(draft, assetIds, accountGeneration);
    }

    function title(asset: DraftAsset): string {
        return [asset.ticker, asset.name].filter((part) => part.trim() !== '').join(' ');
    }

    /** No price, or a manual one still empty: the calculation will ask for it. */
    function priceMissing(asset: DraftAsset): boolean {
        return !asset.price || asset.price.amount.trim() === '';
    }

    function typeText(asset: DraftAsset): string {
        const code = asset.assetClass.trim();
        return code === '' ? '—' : labels.text($t, 'asset_type', code);
    }

    function dimensionName(dimension: ExposureDimension): string {
        return $t(`tools.pacAllocator.planner.dimensions.${dimension}`, {default: DIMENSION_FALLBACKS[dimension]});
    }

    function rowsOf(asset: DraftAsset, dimension: ExposureDimension): DraftExposure[] {
        return asset.exposures.filter((row) => row.dimension === dimension).sort((a, b) => compareDecimal(b.weightPercent, a.weightPercent) ?? 0);
    }

    function isWhole(rows: readonly DraftExposure[]): boolean {
        return rows.length === 1 && compareDecimal(rows[0].weightPercent, '100') === 0;
    }

    function categoryText(row: DraftExposure, whole: boolean): string {
        const name = labels.text($t, row.dimension, row.label || row.categoryId);
        if (whole) return name;
        return `${name} ${formatPlannerPercentUnits(row.weightPercent, compareDecimal(row.weightPercent, '1') === -1 ? 1 : 0)}`;
    }

    function priceHelp(asset: DraftAsset): string {
        return $t(`${KEY}.priceCopiedHelp`, {
            default: 'Latest price stored in LibreFolio, dated {date}{hasSource, select, yes { (source: {source})} other {}}. It is read again just before the calculation.',
            values: {date: formatPlannerDate(asset.price?.referenceDate), hasSource: asset.priceSource ? 'yes' : 'no', source: asset.priceSource ?? ''},
        });
    }

    function manualPriceHelp(asset: DraftAsset): string {
        const copied = asset.copiedPrice;
        return $t(`${KEY}.priceManualHelp`, {
            default: 'Your price: the calculation uses it as typed and never reads it again. {hasCopy, select, yes {LibreFolio has {price}, dated {date}: «Auto» brings it back.} other {LibreFolio has no stored price for this Asset.}}',
            values: {hasCopy: copied ? 'yes' : 'no', price: copied ? formatPlannerPricePlain(copied.amount, copied.currency) : '', date: formatPlannerDate(copied?.referenceDate)},
        });
    }

    function unitsText(price: NonNullable<DraftAsset['price']>): string {
        return $t(`${KEY}.perUnits`, {default: '/ {units} {count, plural, one {unit} other {units}}', values: {units: formatPlannerPlainDecimal(price.quoteBaseQuantity), count: plannerPlainDecimalCount(price.quoteBaseQuantity)}});
    }

    /** Manual starts from the price on screen; without one, in the currency LibreFolio prices the Asset in. */
    function switchPrice(asset: DraftAsset, manual: boolean): void {
        const currency = asset.copiedPrice?.currency || (asset.sourceAssetId !== null ? getAssetInfo(asset.sourceAssetId)?.currency : '') || draft.data.valuationCurrency;
        setPriceManual(draft, asset.key, manual, currency);
        // Back to Auto with nothing stored yet: try the read again now, not only at «Calcola».
        if (!manual && asset.sourceAssetId !== null && asset.price === null) readFacts([asset.sourceAssetId]);
    }

    function setPriceAmount(asset: DraftAsset, value: string): void {
        if (asset.price) asset.price.amount = value;
    }

    function askRemove(asset: DraftAsset): void {
        removal = {key: asset.key, name: asset.name, impact: draft.assetRemovalImpact(asset.key)};
    }

    function confirmRemoval(): void {
        if (removal) draft.removeAsset(removal.key);
        removal = null;
    }
</script>

<div class="space-y-4" data-testid={testId('assets', profile)} aria-busy={busy} data-busy={busy ? 'true' : 'false'}>
    <!-- N6 (F3a of project 67, both Tools): on a phone the search takes the whole row, the two buttons go under it, half and half. -->
    <div class="flex flex-wrap items-center gap-2">
        <div class="flex w-full items-center gap-1 sm:w-auto">
            <div class="min-w-0 flex-1 sm:w-96 sm:max-w-sm sm:flex-none">
                <AssetPickerPanel mode="single" assets={catalogue} blockedLabel={$t('risk.benchmark.blocked')} bind:value={searchValue} placeholder={$t(`${KEY}.search`, {default: 'Search Asset'})} loading={catalogueLoading} testId={testId('asset-search', profile)} onchange={addFromSearch} />
            </div>
            <HelpTip
                label={$t(`${KEY}.autoLabel`, {default: 'Data from LibreFolio'})}
                help={$t(`${KEY}.priceAuto`, {
                    default:
                        'An Asset added from LibreFolio arrives with its latest stored price and its composition. The composition is the one of LibreFolio and is not changed here. The price is «Auto»: read again just before the calculation; switch it to «Manual» to use a price of your own. No provider is called: the prices are the ones LibreFolio already has.',
                })}
                testid={testId('assets-auto-help', profile)}
            />
        </div>
        <div class="grid w-full grid-cols-2 gap-2 sm:contents">
            <Button label={$t('tools.pacAllocator.planner.ownedAssets.open', {default: 'Your Assets'})} icon={Briefcase} data-testid={testId('owned-assets-open', profile)} onclick={() => (owning = true)} />
            <Button label={$t(`${KEY}.addManual`, {default: 'Manual Asset'})} icon={Plus} class="sm:ml-auto" data-testid={testId('asset-add', profile)} onclick={() => (editing = {key: null})} />
        </div>
    </div>

    {#if failed?.error}
        <div class="{NOTICE.warning} flex flex-wrap items-start justify-between gap-2" role="alert" data-testid={testId('assets-price-error', profile)}>
            <p>{$t(failed.error.key, {default: failed.error.fallback})}</p>
            <div class="flex shrink-0 gap-3">
                {#if failed.canRetry}
                    <Button variant="link" label={$t('common.retry', {default: 'Retry'})} data-testid={testId('assets-read-retry', profile)} onclick={() => failed.retry(draft, accountGeneration)} />
                {/if}
                <Button variant="link" label={$t('common.close', {default: 'Close'})} data-testid={testId('assets-price-error-dismiss', profile)} onclick={() => failed.dismiss()} />
            </div>
        </div>
    {/if}

    {#if draft.orderedAssets.length > 0}
        <OrderableList items={draft.orderedAssets} keyFn={(asset) => asset.key} onReorder={(next) => draft.reorderAssets(next.map((asset) => asset.key))}>
            {#snippet children({item: asset})}
                {@const reading = reader.isReading(asset.sourceAssetId)}
                {@const priceNotStored = !asset.price && reader.notStored(draft, asset.sourceAssetId)}
                {@const lacking = reader.lackingOf(draft, asset.sourceAssetId)}
                <section
                    class="space-y-3 p-1 sm:p-2"
                    data-testid={testId('asset', profile)}
                    data-asset-key={asset.key}
                    data-origin={asset.origin}
                    data-price={priceMissing(asset) ? 'missing' : 'set'}
                    data-price-mode={asset.sourceAssetId === null ? 'manual-asset' : asset.priceManual ? 'manual' : 'auto'}
                    data-price-read={!asset.price && reading ? 'reading' : priceNotStored ? 'not-stored' : 'idle'}
                    data-exposures={asset.exposures.length > 0 ? 'set' : reading ? 'reading' : 'missing'}
                >
                    <div class="flex flex-wrap items-start justify-between gap-2">
                        <div class="flex min-w-0 flex-1 basis-56 items-center gap-2.5">
                            <AssetIcon iconUrl={asset.iconUrl} assetType={asset.assetClass.toUpperCase()} altText="" size="md" />
                            <div class="min-w-0 flex-1">
                                <h3 class="min-w-0 font-semibold text-lf-primary" data-testid={testId('asset-title', profile)}>
                                    <span use:scrollOnOverflow class={overflowScrollTextClass} title={title(asset)}>{title(asset) || '—'}</span>
                                </h3>
                                <p class="flex flex-wrap items-center gap-1.5 text-xs text-lf-muted">
                                    <span data-testid={testId('asset-type', profile)}>{typeText(asset)}</span>
                                    {#if asset.origin === 'manual'}<OriginBadge origin="manual" testid={testId('asset-origin', profile)} />{/if}
                                    {#if !asset.active}<span class={BADGE.warning}>{$t('tools.pacAllocator.planner.scope.inactive', {default: 'Inactive'})}</span>{/if}
                                    {#if priceMissing(asset) && !reading}<span class={BADGE.danger} data-testid={testId('asset-alert', profile)} aria-label={$t(`${KEY}.priceMissingShort`, {default: 'Price missing'})}>!</span>{/if}
                                </p>
                            </div>
                        </div>
                        <div class="flex shrink-0 gap-2">
                            {#if asset.origin === 'manual'}
                                <Button label={$t('common.edit', {default: 'Edit'})} icon={Pencil} data-testid={testId('asset-edit', profile)} onclick={() => (editing = {key: asset.key})} />
                            {/if}
                            <Button variant="danger" label={$t('common.remove', {default: 'Remove'})} icon={Trash2} data-testid={testId('asset-remove', profile)} onclick={() => askRemove(asset)} />
                        </div>
                    </div>

                    <dl class="grid grid-cols-[auto_minmax(0,1fr)] items-start gap-x-4 gap-y-2 text-sm">
                        <dt class="text-lf-muted">
                            <!-- R4 (67 BTN-1): the price's explanation on the row's own label. -->
                            {#if asset.priceManual && asset.price}
                                <ExplainLabel text={$t('tools.pacAllocator.planner.assetEditor.price', {default: 'Price'})} help={manualPriceHelp(asset)} testId={testId('asset-price-help', profile)} />
                            {:else if asset.price && asset.priceStamp}
                                <ExplainLabel text={$t('tools.pacAllocator.planner.assetEditor.price', {default: 'Price'})} help={priceHelp(asset)} testId={testId('asset-price-help', profile)} />
                            {:else}
                                {$t('tools.pacAllocator.planner.assetEditor.price', {default: 'Price'})}
                            {/if}
                        </dt>
                        <dd class="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-1">
                            {#if asset.priceManual && asset.price}
                                <span class="flex flex-wrap items-center gap-2" data-testid={testId('asset-price-manual', profile)}>
                                    <span class="w-36">
                                        <ExactDecimalInput
                                            {...HOLD}
                                            value={asset.price.amount}
                                            step="0.01"
                                            className={INPUT}
                                            ariaLabel={$t('tools.pacAllocator.planner.assetEditor.price', {default: 'Price'})}
                                            testid={testId('asset-price-input', profile)}
                                            onchange={(value) => setPriceAmount(asset, value)}
                                        />
                                    </span>
                                    <CurrencyCode code={asset.price.currency} />
                                    <span class={HINT}>{unitsText(asset.price)}</span>
                                </span>
                            {:else if asset.price}
                                <span class="flex flex-wrap items-center gap-2" data-testid={testId('asset-price', profile)}>
                                    <span class="tabular-nums text-lf-primary">
                                        {$t(`${KEY}.priceLine`, {
                                            default: '{price} / {units} {count, plural, one {unit} other {units}}',
                                            values: {price: formatPlannerPricePlain(asset.price.amount, asset.price.currency), units: formatPlannerPlainDecimal(asset.price.quoteBaseQuantity), count: plannerPlainDecimalCount(asset.price.quoteBaseQuantity)},
                                        })}
                                    </span>
                                </span>
                            {:else if reading}
                                <span class="flex items-center gap-2 {HINT}" role="status" data-testid={testId('asset-price-reading', profile)}>
                                    <LoaderCircle class="h-4 w-4 motion-safe:animate-spin" aria-hidden="true" />{$t(`${KEY}.priceReading`, {default: 'Reading the data stored in LibreFolio…'})}
                                </span>
                            {:else if priceNotStored}
                                <span class="flex flex-wrap items-center gap-x-2 gap-y-1" data-testid={testId('asset-no-price', profile)}>
                                    <span class="text-lf-warning-on-soft">{$t(`${KEY}.priceNotStored`, {default: 'LibreFolio has no stored price for this Asset: add one on its page, or switch to «Manual» and type it. In «Auto» it is read again just before the calculation.'})}</span>
                                    {#if asset.sourceAssetId !== null}
                                        <Button variant="link" label={$t(`${KEY}.openAssetPage`, {default: 'Open the Asset page'})} href="/assets/{asset.sourceAssetId}" target="_blank" rel="noopener noreferrer" data-testid={testId('asset-open-page', profile)}>
                                            {#snippet children()}<span class="inline-flex items-center gap-1">{$t(`${KEY}.openAssetPage`, {default: 'Open the Asset page'})}<ExternalLink class="h-3.5 w-3.5" aria-hidden="true" /></span>{/snippet}
                                        </Button>
                                    {/if}
                                </span>
                            {:else}
                                <span class="text-lf-warning-on-soft" data-testid={testId('asset-no-price', profile)}>{$t(`${KEY}.priceMissing`, {default: 'Price missing: it stays in the draft, the calculation will ask for it.'})}</span>
                            {/if}
                            {#if asset.sourceAssetId !== null}
                                <span class="ml-auto">
                                    <AutoManualToggle manual={asset.priceManual} label={$t(`${KEY}.priceMode`, {default: 'Price of {name}', values: {name: title(asset)}})} testid={testId('asset-price-mode', profile)} onchange={(manual) => switchPrice(asset, manual)} />
                                </span>
                            {/if}
                        </dd>

                        <dt class="flex items-center gap-0.5 text-lf-muted">
                            <ExplainLabel
                                text={$t(`${KEY}.composition`, {default: 'Composition'})}
                                help={$t(`${KEY}.compositionHelp`, {default: 'What the Asset holds, by sector and geography. It is used only by the result report, to show the portfolio before and after: it does not change the orders. A share that is not indicated counts as “Uncategorised”.'})}
                            />
                        </dt>
                        <dd class="min-w-0 space-y-0.5" data-testid={testId('asset-exposures', profile)}>
                            {#if asset.exposures.length === 0 && reading}
                                <span class="flex items-center gap-2 {HINT}" role="status">
                                    <LoaderCircle class="h-4 w-4 motion-safe:animate-spin" aria-hidden="true" />{$t(`${KEY}.priceReading`, {default: 'Reading the data stored in LibreFolio…'})}
                                </span>
                            {:else}
                                {#each COMPOSITION_DIMENSIONS as dimension (dimension)}
                                    {@const rows = rowsOf(asset, dimension)}
                                    {@const whole = isWhole(rows)}
                                    <p class="text-lf-primary" data-testid={testId('asset-dimension', profile)} data-dimension={dimension} data-state={rows.length > 0 ? 'set' : lacking.includes(dimension) ? 'not-stored' : 'missing'}>
                                        <span class="text-lf-muted">{dimensionName(dimension)}:</span>
                                        {#if rows.length > 0}
                                            {rows
                                                .slice(0, VISIBLE_CATEGORIES)
                                                .map((row) => categoryText(row, whole))
                                                .join(' · ')}
                                            {#if rows.length > VISIBLE_CATEGORIES}
                                                <Tooltip
                                                    text={rows
                                                        .slice(VISIBLE_CATEGORIES)
                                                        .map((row) => categoryText(row, false))
                                                        .join(' · ')}
                                                    position="top"
                                                    maxWidth="360px"
                                                >
                                                    <span class={BADGE.neutral} data-testid={testId('asset-dimension-more', profile)}>+{rows.length - VISIBLE_CATEGORIES}</span>
                                                </Tooltip>
                                            {/if}
                                        {:else if lacking.includes(dimension)}
                                            <span class="text-lf-muted">{$t(`${KEY}.dimensionNotStored`, {default: 'no data in LibreFolio'})}</span>
                                        {:else}
                                            <span class="text-lf-muted">{$t(`${KEY}.dimensionNone`, {default: '{dimension, select, geography {not indicated} other {not indicated}}', values: {dimension}})}</span>
                                        {/if}
                                    </p>
                                {/each}
                            {/if}
                        </dd>
                    </dl>
                    {#if profile.positions}
                        <PositionsTable {draft} {preview} {rates} assetKey={asset.key} assetLabel={title(asset)} />
                    {/if}
                </section>
            {/snippet}
        </OrderableList>
    {/if}

    <!-- PN §9.6: with no gain at all on screen, the preview says why, in the Targets step's words. -->
    {#if profile.positions && preview?.state === 'error' && preview.reason && preview.positions === null && draft.data.positions.length > 0}
        <p class={HINT} role="status" data-testid={testId('assets-preview-reason', profile)} data-reason={preview.reason}>
            {preview.reason === 'incomplete'
                ? $t('tools.pacAllocator.planner.targets.previewIncomplete')
                : preview.reason === 'unavailable'
                  ? $t('tools.pacAllocator.planner.targets.previewUnavailable')
                  : $t(previewReasonKey(preview.reason), {default: $t('tools.pacAllocator.planner.targets.previewUnavailable')})}
        </p>
    {/if}

    {#if draft.data.assets.length === 0}
        <p class={NOTICE.info} data-testid={testId('assets-empty', profile)}>{$t('tools.pacAllocator.planner.assets.empty', {default: 'Search an Asset of the database or add a manual one: the Tool works without any Asset in the database.'})}</p>
    {/if}
</div>

{#if owning}
    <OwnedAssetsDialog {draft} {accountGeneration} onadded={readFacts} onclose={() => (owning = false)} />
{/if}
{#if editing}
    <AssetEditor {draft} assetKey={editing.key} onclose={() => (editing = null)} />
{/if}
<RemovalConfirm
    open={removal !== null}
    {draft}
    title={$t('tools.pacAllocator.planner.removal.title', {default: 'Remove {name}?', values: {name: removal?.name ?? ''}})}
    message={$t('tools.pacAllocator.planner.removal.message', {default: 'It leaves the draft only; nothing changes in the system.'})}
    impact={removal?.impact ?? null}
    testId={testId('asset-removal', profile)}
    onConfirm={confirmRemoval}
    onCancel={() => (removal = null)}
/>
