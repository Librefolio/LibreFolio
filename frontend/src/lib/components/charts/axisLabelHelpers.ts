import type {ConfigurableAxisDescriptor} from './chartCoreHelpers';
import {translateOr} from '$lib/utils/core/translateOr';

export type AxisLabelTranslator = (key: string, values?: Record<string, string>) => string;

export function priceAxisLabel(translate: AxisLabelTranslator, currency: string): string {
    return translateOr((key) => translate(key, {currency}), 'chartSettings.axes.price', `Price axis (${currency})`);
}

export function percentageAxisLabel(translate: AxisLabelTranslator): string {
    return translateOr((key) => translate(key, {}), 'chartSettings.axes.percentage', 'Percentage axis');
}

export function exchangeRateAxisLabel(translate: AxisLabelTranslator, pair: string): string {
    return translateOr((key) => translate(key, {pair}), 'chartSettings.axes.exchangeRate', `Exchange-rate axis (${pair})`);
}

export function secondaryAxisLabel(translate: AxisLabelTranslator, axis: ConfigurableAxisDescriptor): string {
    if (axis.unit === 'volume' || axis.key.startsWith('volume:')) {
        return translateOr((key) => translate(key, {}), 'chartSettings.axes.volume', 'Volume axis');
    }
    return translateOr((key) => translate(key, {name: axis.label}), 'chartSettings.axes.signal', `${axis.label} axis`);
}
