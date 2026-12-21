/**
 * Every text of the WAC chart, resolved once: a key with no message shows its English word, never the key.
 *
 * The translator is passed in, so the component's `$derived` keeps the subscription to the locale.
 *
 * @module brokers/lots/lotWacLabels
 */

import {translateOr, type Translate} from '$lib/utils/core/translateOr';

export function buildLotWacLabels(t: Translate) {
    const marketPrice = t('chart.marketPrice');
    const abs = t('chart.viewAbsoluteShort');
    const pct = t('chart.viewPercentageShort');
    const combined = t('brokers.lots.combined');
    const noData = t('common.noData');
    const broker = t('common.broker');
    const quantity = t('common.quantity');
    const from = t('common.from');
    const to = t('common.to');
    const unitPrice = t('brokers.lots.chartMarkers.unitPrice');
    const transitInterval = t('brokers.lots.chartMarkers.transitInterval');
    const proceeds = t('brokers.lots.chartMarkers.proceeds');
    const realizedPnl = t('brokers.lots.chartMarkers.realizedPnl');
    const markerLegendBuy = t('brokers.lots.chartMarkers.legend.buy');
    const markerLegendSell = t('brokers.lots.chartMarkers.legend.sell');
    const markerLegendReward = translateOr(t, 'brokers.lots.chartMarkers.legend.reward', 'Rewards');
    const markerLegendTransfer = t('brokers.lots.chartMarkers.legend.transfer');
    const markerLegendAdjustment = t('brokers.lots.chartMarkers.legend.adjustment');
    const markerLegendSplit = t('brokers.lots.chartMarkers.legend.split');
    const markerLegendIncome = t('brokers.lots.chartMarkers.legend.income');
    const eventTypeBuy = t('brokers.lots.chartMarkers.eventType.BUY');
    const eventTypeSell = t('brokers.lots.chartMarkers.eventType.SELL');
    const eventTypeReward = translateOr(t, 'brokers.lots.chartMarkers.eventType.REWARD', 'Reward');
    const eventTypeRewardMerge = translateOr(t, 'brokers.lots.chartMarkers.eventType.REWARD_MERGE', 'Reward spread');
    const eventTypeAdjustmentIn = t('brokers.lots.chartMarkers.eventType.ADJUSTMENT_IN');
    const eventTypeAdjustmentOut = t('brokers.lots.chartMarkers.eventType.ADJUSTMENT_OUT');
    const eventTypeTransferDepart = t('brokers.lots.chartMarkers.eventType.TRANSFER_DEPART');
    const eventTypeTransferArrive = t('brokers.lots.chartMarkers.eventType.TRANSFER_ARRIVE');
    const eventTypeSplit = t('brokers.lots.chartMarkers.eventType.SPLIT');
    const eventTypeTransferIn = t('brokers.lots.chartMarkers.eventType.TRANSFER_IN');
    const eventTypeTransferOut = t('brokers.lots.chartMarkers.eventType.TRANSFER_OUT');
    const pmc = t('dashboard.pmc');
    const openingValue = translateOr(t, 'brokers.lots.openingValue', 'Opening Value');
    const quantitySold = translateOr(t, 'brokers.lots.chartMarkers.quantitySold', 'Quantity sold');
    const residualQuantity = translateOr(t, 'brokers.lots.chartMarkers.residualQuantity', 'Residual quantity');
    const salePrice = translateOr(t, 'brokers.lots.chartMarkers.salePrice', 'Sale price');
    const completeSale = translateOr(t, 'brokers.lots.chartMarkers.completeSale', 'Complete sale');
    const partialSale = translateOr(t, 'brokers.lots.chartMarkers.partialSale', 'Partial sale');
    const adjustmentType = translateOr(t, 'brokers.lots.chartMarkers.adjustmentType', 'Adjustment type');
    const eventDate = translateOr(t, 'common.date', 'Date');
    const quantityEffect = translateOr(t, 'brokers.lots.chartMarkers.quantityEffect', 'Lot quantity effect');
    const previousQuantity = translateOr(t, 'brokers.lots.chartMarkers.previousQuantity', 'Previous quantity');
    const nextQuantity = translateOr(t, 'brokers.lots.chartMarkers.nextQuantity', 'Next quantity');
    const previousPrice = translateOr(t, 'brokers.lots.chartMarkers.previousPrice', 'Previous price');
    const nextPrice = translateOr(t, 'brokers.lots.chartMarkers.nextPrice', 'Next price');
    const totalCost = translateOr(t, 'brokers.lots.chartMarkers.totalCost', 'Total cost');
    const unchanged = translateOr(t, 'brokers.lots.chartMarkers.unchanged', 'Unchanged');
    const bubbleOpeningDate = t('brokers.lots.openingDate');
    const bubbleOpeningValue = t('brokers.lots.openingValue');
    const bubbleTotalPnl = t('brokers.lots.totalPnl');
    const bubbleTotalReturn = t('brokers.lots.totalReturn');
    const bubbleAssetIncome = t('brokers.lots.assetIncome');
    const bubbleEstimatedAtCost = t('brokers.lots.estimatedAtCost');
    const bubbleSeriesName = t('brokers.lots.performanceBubbleTitle');
    const bubbleState = t('brokers.lots.status');
    const bubbleStateOpen = t('brokers.lots.states.OPEN');
    const bubbleStatePartial = t('brokers.lots.states.PARTIALLY_CLOSED');
    const bubbleStateClosed = t('brokers.lots.states.CLOSED');
    const yAuto = translateOr(t, 'chartSettings.yAxisAuto', 'Auto');
    const yFromZero = translateOr(t, 'brokers.lots.yAxisFromZero', 'From 0');

    return {
        wac: !pmc || pmc === 'dashboard.pmc' ? 'WAC' : pmc,
        marketPrice: !marketPrice || marketPrice === 'chart.marketPrice' ? 'Market Price' : marketPrice,
        abs: !abs || abs === 'chart.viewAbsoluteShort' ? 'ABS' : abs,
        pct: !pct || pct === 'chart.viewPercentageShort' ? '%' : pct,
        yAuto,
        yFromZero,
        combined: !combined || combined === 'brokers.lots.combined' ? 'Combined' : combined,
        noData: !noData || noData === 'common.noData' ? 'No data' : noData,
        broker: !broker || broker === 'common.broker' ? 'Broker' : broker,
        quantity: !quantity || quantity === 'common.quantity' ? 'Quantity' : quantity,
        from: !from || from === 'common.from' ? 'From' : from,
        to: !to || to === 'common.to' ? 'To' : to,
        unitPrice: !unitPrice || unitPrice === 'brokers.lots.chartMarkers.unitPrice' ? 'Unit Price' : unitPrice,
        transitInterval: !transitInterval || transitInterval === 'brokers.lots.chartMarkers.transitInterval' ? 'Transit Interval' : transitInterval,
        proceeds: !proceeds || proceeds === 'brokers.lots.chartMarkers.proceeds' ? 'Proceeds' : proceeds,
        realizedPnl: !realizedPnl || realizedPnl === 'brokers.lots.chartMarkers.realizedPnl' ? 'Realized P&L' : realizedPnl,
        openingValue,
        quantitySold,
        residualQuantity,
        salePrice,
        completeSale,
        partialSale,
        adjustmentType,
        eventDate,
        quantityEffect,
        previousQuantity,
        nextQuantity,
        previousPrice,
        nextPrice,
        totalCost,
        unchanged,
        bubbleOpeningDate: !bubbleOpeningDate || bubbleOpeningDate === 'brokers.lots.openingDate' ? 'Opening Date' : bubbleOpeningDate,
        bubbleOpeningValue: !bubbleOpeningValue || bubbleOpeningValue === 'brokers.lots.openingValue' ? 'Opening Value' : bubbleOpeningValue,
        bubbleTotalPnl: !bubbleTotalPnl || bubbleTotalPnl === 'brokers.lots.totalPnl' ? 'Total P&L' : bubbleTotalPnl,
        bubbleTotalReturn: !bubbleTotalReturn || bubbleTotalReturn === 'brokers.lots.totalReturn' ? 'Total return' : bubbleTotalReturn,
        bubbleAssetIncome: !bubbleAssetIncome || bubbleAssetIncome === 'brokers.lots.assetIncome' ? 'Income' : bubbleAssetIncome,
        bubbleEstimatedAtCost: !bubbleEstimatedAtCost || bubbleEstimatedAtCost === 'brokers.lots.estimatedAtCost' ? 'Estimated at cost' : bubbleEstimatedAtCost,
        bubbleSeriesName: !bubbleSeriesName || bubbleSeriesName === 'brokers.lots.performanceBubbleTitle' ? 'Lot performance' : bubbleSeriesName,
        bubbleState: !bubbleState || bubbleState === 'brokers.lots.status' ? 'State' : bubbleState,
        bubbleStateOpen: !bubbleStateOpen || bubbleStateOpen === 'brokers.lots.states.OPEN' ? 'Open' : bubbleStateOpen,
        bubbleStatePartial: !bubbleStatePartial || bubbleStatePartial === 'brokers.lots.states.PARTIALLY_CLOSED' ? 'Partially closed' : bubbleStatePartial,
        bubbleStateClosed: !bubbleStateClosed || bubbleStateClosed === 'brokers.lots.states.CLOSED' ? 'Closed' : bubbleStateClosed,
        markerLegend: {
            buy: !markerLegendBuy || markerLegendBuy === 'brokers.lots.chartMarkers.legend.buy' ? 'Buys' : markerLegendBuy,
            sell: !markerLegendSell || markerLegendSell === 'brokers.lots.chartMarkers.legend.sell' ? 'Sales' : markerLegendSell,
            reward: markerLegendReward,
            transfer: !markerLegendTransfer || markerLegendTransfer === 'brokers.lots.chartMarkers.legend.transfer' ? 'Transfers' : markerLegendTransfer,
            adjustment: !markerLegendAdjustment || markerLegendAdjustment === 'brokers.lots.chartMarkers.legend.adjustment' ? 'Adjustments' : markerLegendAdjustment,
            split: !markerLegendSplit || markerLegendSplit === 'brokers.lots.chartMarkers.legend.split' ? 'Split' : markerLegendSplit,
            income: !markerLegendIncome || markerLegendIncome === 'brokers.lots.chartMarkers.legend.income' ? 'Dividend / interest' : markerLegendIncome,
        },
        eventType: {
            BUY: !eventTypeBuy || eventTypeBuy === 'brokers.lots.chartMarkers.eventType.BUY' ? 'Buy' : eventTypeBuy,
            SELL: !eventTypeSell || eventTypeSell === 'brokers.lots.chartMarkers.eventType.SELL' ? 'Sale' : eventTypeSell,
            REWARD: eventTypeReward,
            REWARD_MERGE: eventTypeRewardMerge,
            ADJUSTMENT_IN: !eventTypeAdjustmentIn || eventTypeAdjustmentIn === 'brokers.lots.chartMarkers.eventType.ADJUSTMENT_IN' ? 'Adjustment In' : eventTypeAdjustmentIn,
            ADJUSTMENT_OUT: !eventTypeAdjustmentOut || eventTypeAdjustmentOut === 'brokers.lots.chartMarkers.eventType.ADJUSTMENT_OUT' ? 'Adjustment Out' : eventTypeAdjustmentOut,
            TRANSFER_DEPART: !eventTypeTransferDepart || eventTypeTransferDepart === 'brokers.lots.chartMarkers.eventType.TRANSFER_DEPART' ? 'Transfer' : eventTypeTransferDepart,
            TRANSFER_ARRIVE: !eventTypeTransferArrive || eventTypeTransferArrive === 'brokers.lots.chartMarkers.eventType.TRANSFER_ARRIVE' ? 'Transfer' : eventTypeTransferArrive,
            SPLIT: !eventTypeSplit || eventTypeSplit === 'brokers.lots.chartMarkers.eventType.SPLIT' ? 'Split' : eventTypeSplit,
            TRANSFER_IN: !eventTypeTransferIn || eventTypeTransferIn === 'brokers.lots.chartMarkers.eventType.TRANSFER_IN' ? 'Transfer In' : eventTypeTransferIn,
            TRANSFER_OUT: !eventTypeTransferOut || eventTypeTransferOut === 'brokers.lots.chartMarkers.eventType.TRANSFER_OUT' ? 'Transfer Out' : eventTypeTransferOut,
        },
    };
}

export type LotWacLabels = ReturnType<typeof buildLotWacLabels>;
