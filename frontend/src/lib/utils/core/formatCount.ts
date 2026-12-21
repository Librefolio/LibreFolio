/**
 * Whole numbers in the interface locale (`uiLocale()`, M-18): counts, limits and milliseconds. A figure with decimals is
 * `formatFixed`'s.
 */
import {uiLocale} from '$lib/stores/app/uiLocale';

/** A whole number with the digit groups of the language. */
export function formatInteger(value: number, locale: string = uiLocale()): string {
    return new Intl.NumberFormat(locale, {maximumFractionDigits: 0}).format(value);
}

/** Milliseconds as the catalogue writes them, «1.234 ms». The caller passes its `$t`, so a language switch re-renders it. */
export function formatMs(translate: (key: string, options: {default: string; values: {value: string}}) => string, ms: number, locale: string = uiLocale()): string {
    return translate('tools.metrics.milliseconds', {default: '{value} ms', values: {value: formatInteger(ms, locale)}});
}
