/**
 * The comparison chart's texts: the fixed ones, and the name of each lot.
 *
 * The translator is passed in, so the component's `$derived` keeps the subscription to the locale.
 *
 * @module brokers/lots/lotComparisonLabels
 */

import {translateOr} from '$lib/utils/core/translateOr';
import type {LotModel, LotSummarySchema} from './lotComparisonData';
import {safeValueSource} from './lotComparisonChartHelpers';
import {lotNameLabel, type LotTranslate} from './lotChartShared';
import {buildIncomeMarkerLabels} from './lotIncomeMarkers';

export function buildLotComparisonLabels(t: LotTranslate, matchingMethod: string) {
    return {
        value: translateOr(t, 'common.value', 'Value'),
        return: translateOr(t, 'brokers.lots.modeReturn', 'Return'),
        valueTitle: translateOr(t, 'brokers.lots.valueComparisonTitle', 'Value of selected lots'),
        returnTitle: translateOr(t, 'brokers.lots.returnComparisonTitle', 'Return from opening date'),
        residualValue: translateOr(t, 'brokers.lots.aggregateResidualValue', 'Residual value'),
        residualValueEstimatedAtCost: translateOr(t, 'brokers.lots.aggregateResidualValueEstimatedAtCost', 'Residual value estimated at cost'),
        saleProceeds: translateOr(t, 'brokers.lots.aggregateSaleProceeds', 'Sale proceeds'),
        cumulativeIncome: translateOr(t, 'brokers.lots.aggregateCumulativeIncome', 'Cumulative income'),
        comprehensiveValue: translateOr(t, 'brokers.lots.aggregateComprehensiveValue', 'Comprehensive value'),
        aggregateOpeningValue: translateOr(t, 'brokers.lots.aggregateOpeningValue', 'Opening value'),
        aggregateReturn: translateOr(t, 'brokers.lots.aggregateReturn', 'Aggregate return'),
        fifoPnl: translateOr((key) => t(key, {values: {method: matchingMethod}}), 'brokers.lots.fifoPnl', `${matchingMethod} P&L`),
        totalPnl: translateOr(t, 'brokers.lots.totalPnl', 'Total P&L'),
        totalReturn: translateOr(t, 'brokers.lots.totalReturn', 'Total return'),
        yAuto: translateOr(t, 'brokers.lots.yAxisAuto', 'Auto'),
        yFromZero: translateOr(t, 'brokers.lots.yAxisFromZero', 'From 0'),
        returnUnitAbs: translateOr(t, 'chart.viewAbsoluteShort', 'Abs'),
        returnUnitPercent: translateOr(t, 'chart.viewPercentageShort', '%'),
        returnPctUndefined: translateOr(t, 'brokers.lots.returnPctUndefined', 'Not definable (opening value ≤ 0)'),
        openReturn: translateOr(t, 'brokers.lots.openReturn', 'Open Return'),
        selectLots: translateOr(t, 'brokers.lots.selectLotsToCompare', 'Select one or more lots to compare'),
        noVisibleLots: translateOr(t, 'brokers.lots.noVisibleLots', 'No visible lots in chart'),
        noData: translateOr(t, 'common.noData', 'No data'),
        estimatedAtCostLegend: translateOr(t, 'brokers.lots.estimatedAtCostLegend', 'Dashed neutral lines use value estimated at cost.'),
        income: buildIncomeMarkerLabels(t),
    };
}

export type LotComparisonLabels = ReturnType<typeof buildLotComparisonLabels>;

function lotLabel(openingDate: string, direction: 'LONG' | 'SHORT', t: LotTranslate): string {
    return lotNameLabel(openingDate, t, {withYear: true, short: direction === 'SHORT'});
}

/** One model a selected lot; two lots with the same name are told apart by their id. */
export function buildLotModels(selectedLots: ReadonlyArray<LotSummarySchema>, t: LotTranslate): LotModel[] {
    const models = selectedLots.map((lot) => ({
        lotId: lot.lot_id,
        direction: lot.direction,
        openingDate: lot.opening_date,
        baseLabel: lotLabel(lot.opening_date, lot.direction, t),
        valueSource: safeValueSource(lot.value_source),
    }));

    const labelCounts = new Map<string, number>();
    for (const model of models) labelCounts.set(model.baseLabel, (labelCounts.get(model.baseLabel) ?? 0) + 1);

    return models.map((model) => ({
        lotId: model.lotId,
        label: (labelCounts.get(model.baseLabel) ?? 0) > 1 ? `${model.baseLabel} · #${model.lotId}` : model.baseLabel,
        valueSource: model.valueSource,
    })) satisfies LotModel[];
}
