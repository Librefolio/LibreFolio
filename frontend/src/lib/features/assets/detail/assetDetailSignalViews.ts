/**
 * assetDetailSignalViews.ts — what the asset detail page derives from its saved signals and the lines it draws: the configs
 * the signals panel edits, the rows of the aesthetics panel's axes, the label of the main line and what a sync of the page
 * asks.
 *
 * Pure: the page passes in what it holds, its translator included; nothing here reads a store. The page keeps the
 * `$derived` lines that call these. The FX page's twin is `features/fx/detail/fxDetailSignalViews.ts`.
 *
 * @module features/assets/detail/assetDetailSignalViews
 */

import type {AssetChartPrimaryMode} from '$lib/features/assets/detail/AssetChartModeToggle.svelte';
import type {ViewMode} from '$lib/components/charts/ChartToolbar.svelte';
import {percentageAxisLabel, priceAxisLabel, secondaryAxisLabel, type AxisLabelTranslator} from '$lib/components/charts/axisLabelHelpers';
import type {ConfigurableAxisDescriptor} from '$lib/components/charts/chartCoreHelpers';
import {COLORS} from '$lib/components/charts/lineChartHelpers';
import type {SignalLabelInfo} from '$lib/components/charts/signalLabel';
import type {SignalConfig} from '$lib/features/signals';
import {DEFAULT_AXIS_SCALE, type AxisScaleSettings, type ChartSettings} from '$lib/stores/chartSettingsStore.svelte';

/** The configs the signals panel edits: copies, so that its edits never reach the saved ones before a save. */
export function panelSignalConfigs(signals: readonly SignalConfig[]): SignalConfig[] {
    return signals.map((signal) => ({
        ...signal,
        params: {...signal.params},
    }));
}

/** The kind of the chart's main axis: percentages in the rolling return and in the % view, prices otherwise. */
export function primaryAxisKind(primaryMode: AssetChartPrimaryMode, viewMode: ViewMode): 'absolute' | 'percentage' {
    return primaryMode === 'calendar-return' || viewMode === 'percentage' ? 'percentage' : 'absolute';
}

export interface AxisRowsInput {
    kind: 'absolute' | 'percentage';
    settings: Pick<ChartSettings, 'axisScales'>;
    /** The secondary axes of the lines on screen. */
    secondaryAxes: readonly ConfigurableAxisDescriptor[];
    /** The currency the prices are shown in, named on the price axis. */
    currency: string;
    translate: AxisLabelTranslator;
}

/** The rows of the aesthetics panel's axes: the main axis, then each secondary axis, with their saved scales. */
export function assetDetailAxisRows(input: AxisRowsInput): Array<{key: string; label: string; settings: AxisScaleSettings}> {
    const {kind, settings, translate} = input;
    return [
        {
            key: `primary:${kind}`,
            label: kind === 'percentage' ? percentageAxisLabel(translate) : priceAxisLabel(translate, input.currency),
            settings: settings.axisScales[kind],
        },
        ...input.secondaryAxes.map((axis) => ({
            key: axis.key,
            label: secondaryAxisLabel(translate, axis),
            settings: settings.axisScales.secondary[axis.key] ?? DEFAULT_AXIS_SCALE,
        })),
    ];
}

/** The label of the chart's main line (the measure panel and the chart's tooltip): `label`, with the asset's icon and the crown. */
export function mainLineInfo(asset: {icon_url?: string | null; asset_type?: string | null} | null, label: string): SignalLabelInfo {
    return {
        label,
        iconUrl: asset?.icon_url,
        assetType: asset?.asset_type,
        isCrown: true,
        color: COLORS.lineLight,
    };
}

/** An asset as the sync dialog lists it. */
export interface SyncAsset {
    id: number;
    display_name: string;
    icon_url?: string | null;
    asset_type?: string | null;
    provider_code?: string | null;
}

/**
 * The assets a sync of the page asks: the asset itself when it has a provider, then the assets its `asset-comparison`
 * signals compare (never itself); an asset the page does not know is left out.
 */
export function assetDetailSyncAssets(
    asset: {display_name: string; icon_url?: string | null; asset_type?: string | null; provider_code?: string | null} | null,
    pageAssetId: number,
    signals: readonly SignalConfig[],
    assets: ReadonlyArray<{id: number; display_name: string; icon_url?: string | null; asset_type?: string | null}>,
): SyncAsset[] {
    const items: SyncAsset[] = [];
    // Main asset
    if (asset?.provider_code) {
        items.push({id: pageAssetId, display_name: asset.display_name, icon_url: asset.icon_url, asset_type: asset.asset_type ?? null, provider_code: asset.provider_code});
    }
    // Comparison assets with provider
    for (const cfg of signals) {
        if (cfg.signalType !== 'asset-comparison') continue;
        const aid = Number(cfg.params.assetId);
        if (!aid || aid === pageAssetId) continue;
        const meta = assets.find((a) => a.id === aid);
        if (meta) {
            items.push({id: aid, display_name: meta.display_name, icon_url: meta.icon_url ?? undefined, asset_type: meta.asset_type ?? null, provider_code: 'unknown'});
        }
    }
    return items;
}
