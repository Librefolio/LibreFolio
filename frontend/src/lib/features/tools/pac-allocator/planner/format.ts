/**
 * The only privacy adapter of the PAC planner (C7).
 *
 * Every amount, quantity, price, rate and percentage the planner renders goes
 * through this file, so a change of J's privacy API touches one place. Rules
 * (C0 delta §7, decision c): wealth — amounts and quantities — is `personal`
 * and masked when privacy is on; market prices, FX rates and percentages are
 * `public`. The sign and the `≈` marker stay outside the mask. Exact values
 * stay strings; `Number()` appears only at this display boundary.
 *
 * R14: an amount the backend computed is shown at the minor unit of its
 * currency, rounded exactly from its decimal or ratio; `≈` marks a value the
 * rounding changed. Prices, typed values and posted flows keep their digits.
 * G3: a nonzero amount that would round to zero there keeps about two
 * significant digits instead, so a fraction of a cent never reads as zero.
 */
import {formatCurrencyAmountHtml, formatCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {getCurrencyInfo} from '$lib/stores/reference/currencyStore';
import {formatDateTime} from '$lib/utils/core/formatDateTime';
import {formatDecimalForDisplay} from '$lib/utils/core/formatDecimal';
import {formatExactDecimal} from '$lib/utils/core/formatFixed';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {maskable, shouldMaskAmount, type AmountSensitivity} from '$lib/utils/privacy/maskable';
import {canonicalDecimal, decimalEqualsRatio, decimalScale, roundDecimal, roundRatio, shiftDecimal} from '$lib/utils/core/exactDecimal';
import {defaultAsOf} from './defaults';
import type {PlannerExactMoney, PlannerExactNumber, PlannerExactPrice, PlannerObjectiveUnit} from './types';
import {uiLocale} from '$lib/stores/app/uiLocale';
import {cldrCurrencyDigits} from '$lib/utils/currency/currencyDigits';
import {formatNumericDay} from '$lib/utils/core/formatAxisDate';

export type CurrencyDigits = (currencyCode: string) => number;

const EMPTY = '—';
const MAX_DISPLAY_FRACTION = 20;
/** Fraction digits of a solver number that is not money (a count bound). */
const SOLVER_COUNT_DIGITS = 2;

/** CLDR fraction digits, used for draft values before the backend catalog exists. */
export {cldrCurrencyDigits};

/** The smallest CLDR amount of a currency (`0.01`), used as the arrow step of money inputs. */
export function cldrCurrencyStep(currencyCode: string): string {
    const places = cldrCurrencyDigits(currencyCode);
    return places <= 0 ? '1' : '0.' + '0'.repeat(places - 1) + '1';
}

/** Fraction digits published by the backend catalog (`minor_unit`, e.g. `0.01`). */
export function catalogCurrencyDigits(currencies: readonly {currency: string; minor_unit: string}[]): CurrencyDigits {
    const digits = new Map(currencies.map((item) => [item.currency, decimalScale(item.minor_unit)]));
    return (currencyCode) => digits.get(currencyCode) ?? cldrCurrencyDigits(currencyCode);
}

/** Whether the backend display projection of an exact ratio equals the ratio. */
function isExactProjection(value: Extract<PlannerExactNumber, {kind: 'exact_ratio'}>): boolean {
    const shown = canonicalDecimal(value.display_decimal);
    return shown !== null && decimalEqualsRatio(shown, value.numerator, value.denominator);
}

/** Decimal text to show for an exact backend number, and whether it is approximate. */
export function exactDisplay(value: PlannerExactNumber): {text: string; approx: boolean} {
    if (value.kind === 'finite_decimal') return {text: value.value, approx: false};
    return {text: value.display_decimal, approx: !isExactProjection(value)};
}

/** R14: an exact backend number rounded to `places` fraction digits, and whether the rounding changed it. */
function exactRoundedDisplay(value: PlannerExactNumber, places: number): {text: string; approx: boolean} {
    if (value.kind === 'finite_decimal') {
        const canonical = canonicalDecimal(value.value);
        const rounded = canonical === null ? null : roundDecimal(canonical, places);
        return rounded === null ? {text: value.value, approx: false} : {text: rounded, approx: rounded !== canonical};
    }
    const rounded = roundRatio(value.numerator, value.denominator, places);
    if (rounded !== null) return {text: rounded, approx: !decimalEqualsRatio(rounded, value.numerator, value.denominator)};
    return {text: roundDecimal(value.display_decimal, places) ?? value.display_decimal, approx: true};
}

/**
 * R14: an exact backend amount rounded to `places` fraction digits, and whether the rounding changed it.
 * G3: a nonzero amount that would round to zero there is rounded at one place past its first nonzero
 * fraction digit instead (at most twenty), never shown as zero; a true zero stays an exact `0`.
 */
export function exactMoneyDisplay(value: PlannerExactNumber, places: number): {text: string; approx: boolean} {
    const shown = exactRoundedDisplay(value, places);
    if (shown.text !== '0') return shown;
    const finest = exactRoundedDisplay(value, MAX_DISPLAY_FRACTION).text;
    const first = (finest.split('.')[1] ?? '').search(/[1-9]/);
    return first < 0 ? shown : exactRoundedDisplay(value, Math.min(first + 2, MAX_DISPLAY_FRACTION));
}

interface MoneyOptions {
    digits?: CurrencyDigits;
    signed?: boolean;
    approx?: boolean;
    sensitivity?: AmountSensitivity;
    /** R14: round a raw amount to the minor unit of its currency; `≈` when the rounding changes it. */
    minorUnit?: boolean;
}

function moneyArgs(amount: string, currencyCode: string, options: MoneyOptions) {
    const canonical = canonicalDecimal(amount);
    if (canonical === null) return null;
    const minFraction = (options.digits ?? cldrCurrencyDigits)(currencyCode);
    const shown = options.minorUnit ? (roundDecimal(canonical, minFraction) ?? canonical) : canonical;
    const maxFraction = Math.min(MAX_DISPLAY_FRACTION, Math.max(minFraction, decimalScale(shown)));
    return {
        value: Number(shown),
        approx: (options.approx ?? false) || shown !== canonical,
        opts: {minFraction, maxFraction, showSign: options.signed ?? false, sensitivity: options.sensitivity ?? ('personal' as const)},
    };
}

/** An amount in its native currency. Personal unless told otherwise. */
export function formatPlannerMoneyPlain(amount: string | null | undefined, currencyCode: string, options: MoneyOptions = {}): string {
    if (amount === null || amount === undefined) return EMPTY;
    const args = moneyArgs(amount, currencyCode, options);
    if (!args) return EMPTY;
    const text = formatCurrencyAmountPlain(args.value, currencyCode, args.opts);
    return args.approx ? '≈' + text : text;
}

export function formatPlannerMoneyHtml(amount: string | null | undefined, currencyCode: string, options: MoneyOptions = {}): string {
    if (amount === null || amount === undefined) return EMPTY;
    const args = moneyArgs(amount, currencyCode, options);
    if (!args) return EMPTY;
    const html = formatCurrencyAmountHtml(args.value, currencyCode, args.opts);
    return args.approx ? '≈' + html : html;
}

/** An amount the backend computed, at the minor unit of its currency (R14). */
export function formatExactMoneyPlain(money: PlannerExactMoney, options: MoneyOptions = {}): string {
    const shown = exactMoneyDisplay(money.value, (options.digits ?? cldrCurrencyDigits)(money.currency));
    return formatPlannerMoneyPlain(shown.text, money.currency, {...options, minorUnit: false, approx: shown.approx});
}

/**
 * DF-8h-0 (the coordinator's decision): the whole value of an amount a cell rounds, for the cell's `data-copy-text` —
 * «Copy cell» and «Copy row» then copy it, not the rounding. Null when the cell dropped no digit (`rounded` false), and
 * while privacy masks the amount (the copy would give it away). A ratio's whole value is the backend's projection, `≈`
 * kept when that is one too.
 */
function wholeMoneyCopy(money: PlannerExactMoney, rounded: boolean, options: MoneyOptions): string | null {
    if (!rounded || shouldMaskAmount(options.sensitivity ?? 'personal')) return null;
    const whole = exactDisplay(money.value);
    return formatPlannerMoneyPlain(whole.text, money.currency, {...options, minorUnit: false, approx: whole.approx});
}

/** `wholeMoneyCopy` for `formatExactMoneyPlain`/`Html`: a computed amount at the minor unit of its currency. */
export function exactMoneyCopyText(money: PlannerExactMoney, options: MoneyOptions = {}): string | null {
    const shown = exactMoneyDisplay(money.value, (options.digits ?? cldrCurrencyDigits)(money.currency));
    return wholeMoneyCopy(money, shown.approx, options);
}

/** Display only: a decimal text rounded to `significant` digits, half away from zero, exactly (`1208.97` → `1200`). */
function roundSignificant(text: string, significant: number): string | null {
    const canonical = canonicalDecimal(text);
    if (canonical === null) return null;
    const [whole, fraction = ''] = canonical.replace('-', '').split('.');
    if (/^0*$/.test(whole + fraction)) return '0';
    // The position of the first significant digit: 10^magnitude.
    const magnitude = whole !== '0' ? whole.length - 1 : -(fraction.search(/[1-9]/) + 1);
    const places = significant - 1 - magnitude;
    if (places >= 0) return roundDecimal(canonical, places);
    const scaled = shiftDecimal(canonical, places);
    const rounded = scaled === null ? null : roundDecimal(scaled, 0);
    return rounded === null ? null : shiftDecimal(rounded, -places);
}

/**
 * G6-1 of project 67: an exact backend amount in a compact form, for a table that names its currency once above it (the
 * Rebalancer's «Maximum acceptable cost»): two significant digits (`2,4 €`, `12 €`, `1.200 €`), the currency's symbol
 * alone (its code when it has no symbol), `≈` when the rounding changed it (R14). Personal: masked in privacy mode, the
 * sign outside the mask. Display only.
 */
export function formatExactMoneyCompact(money: PlannerExactMoney, significant = 2): string {
    const fine = exactRoundedDisplay(money.value, MAX_DISPLAY_FRACTION);
    const rounded = roundSignificant(fine.text, significant) ?? fine.text;
    const approx = fine.approx || canonicalDecimal(rounded) !== canonicalDecimal(fine.text);
    const places = decimalScale(rounded);
    const value = Number(rounded);
    const abs = Math.abs(value).toLocaleString(uiLocale(), {minimumFractionDigits: places, maximumFractionDigits: places});
    const symbol = getCurrencyInfo(money.currency).symbol;
    const unit = symbol && symbol !== money.currency ? symbol : money.currency;
    return `${approx ? '≈' : ''}${value < 0 ? '-' : ''}${maskable(abs, 'personal')} ${unit}`;
}

/** `wholeMoneyCopy` for `formatExactMoneyCompact`: its two significant digits dropped some of the amount's. */
export function exactMoneyCompactCopyText(money: PlannerExactMoney, significant = 2): string | null {
    const fine = exactRoundedDisplay(money.value, MAX_DISPLAY_FRACTION);
    const rounded = roundSignificant(fine.text, significant) ?? fine.text;
    return wholeMoneyCopy(money, canonicalDecimal(rounded) !== canonicalDecimal(exactDisplay(money.value).text), {});
}

export function formatExactMoneyHtml(money: PlannerExactMoney, options: MoneyOptions = {}): string {
    const shown = exactMoneyDisplay(money.value, (options.digits ?? cldrCurrencyDigits)(money.currency));
    return formatPlannerMoneyHtml(shown.text, money.currency, {...options, minorUnit: false, approx: shown.approx});
}

/** A market price: public by definition (decision c). */
export function formatPlannerPricePlain(amount: string | null | undefined, currencyCode: string, digits?: CurrencyDigits): string {
    return formatPlannerMoneyPlain(amount, currencyCode, {digits, sensitivity: 'public'});
}

export function formatPlannerPriceHtml(amount: string | null | undefined, currencyCode: string, digits?: CurrencyDigits): string {
    return formatPlannerMoneyHtml(amount, currencyCode, {digits, sensitivity: 'public'});
}

export function formatExactPricePlain(price: PlannerExactPrice, digits?: CurrencyDigits): string {
    const shown = exactDisplay(price.value);
    return formatPlannerMoneyPlain(shown.text, price.currency, {digits, approx: shown.approx, sensitivity: 'public'});
}

/** A quantity of an Asset: wealth, so personal (D5′). Unit labels stay outside. */
export function formatPlannerQuantity(quantity: string | null | undefined, options: {approx?: boolean} = {}): string {
    if (quantity === null || quantity === undefined) return EMPTY;
    const canonical = canonicalDecimal(quantity);
    if (canonical === null) return EMPTY;
    const text = maskable(formatExactDecimal(canonical, {maxFrac: MAX_DISPLAY_FRACTION}), 'personal');
    return options.approx ? '≈' + text : text;
}

export function formatExactQuantity(value: PlannerExactNumber): string {
    const shown = exactDisplay(value);
    return formatPlannerQuantity(shown.text, {approx: shown.approx});
}

/** A scenario parameter that is not wealth (step, priority, count): shown as typed. */
export function formatPlannerPlainDecimal(value: string | null | undefined): string {
    if (value === null || value === undefined) return EMPTY;
    const canonical = canonicalDecimal(value);
    return canonical === null ? EMPTY : maskable(formatExactDecimal(canonical, {maxFrac: MAX_DISPLAY_FRACTION}), 'public');
}

/**
 * The ICU `count` of a decimal as it is shown, not as `Number()` would round it:
 * the integer part, plus one half when the shown digits keep a fraction, so the
 * plural rules still see `i` and `v > 0` (`1.00000000000000000001` is plural).
 * NaN, the plural `other`, when the value is masked or missing: a singular
 * would reveal a hidden 1.
 */
function pluralCount(value: string | null | undefined, sensitivity: AmountSensitivity): number {
    if (shouldMaskAmount(sensitivity) || value === null || value === undefined) return NaN;
    const canonical = canonicalDecimal(value);
    if (canonical === null) return NaN;
    const [whole, fraction = ''] = formatDecimalForDisplay(canonical, {maxFrac: MAX_DISPLAY_FRACTION}).replace(/^-/, '').split('.');
    return Number(whole) + (fraction === '' ? 0 : 0.5);
}

/** The plural count of `formatPlannerQuantity`: wealth, so masked with it. */
export function plannerQuantityCount(quantity: string | null | undefined): number {
    return pluralCount(quantity, 'personal');
}

/** The plural count of `formatExactQuantity`. */
export function exactQuantityCount(value: PlannerExactNumber): number {
    return pluralCount(exactDisplay(value).text, 'personal');
}

/** The plural count of `formatPlannerPlainDecimal`: public. */
export function plannerPlainDecimalCount(value: string | null | undefined): number {
    return pluralCount(value, 'public');
}

/** An FX rate: public. */
export function formatPlannerFxRate(rate: string | null | undefined, options: {approx?: boolean} = {}): string {
    if (rate === null || rate === undefined) return EMPTY;
    const canonical = canonicalDecimal(rate);
    if (canonical === null) return EMPTY;
    const text = maskable(formatExactDecimal(canonical, {maxFrac: MAX_DISPLAY_FRACTION}), 'public');
    return options.approx ? '≈' + text : text;
}

export function formatExactFxRate(value: PlannerExactNumber): string {
    const shown = exactDisplay(value);
    return formatPlannerFxRate(shown.text, {approx: shown.approx});
}

/**
 * A fraction (0.6) shown as a percentage (60.00%): public. R14: rounded once, half away from zero, exactly, on the
 * decimal text, as the planner declares (`roundDecimal`); through `Number` a tie such as 0.30595 fell either way.
 */
export function formatPlannerPercent(fraction: string | null | undefined, options: {digits?: number; signed?: boolean; approx?: boolean} = {}): string {
    if (fraction === null || fraction === undefined) return EMPTY;
    const canonical = canonicalDecimal(fraction);
    const percent = canonical === null ? null : shiftDecimal(canonical, 2);
    if (percent === null) return EMPTY;
    const text = formatRoundedPercent(percent, options.digits ?? 2, options.signed ?? false);
    return options.approx && text !== EMPTY ? '≈' + text : text;
}

/** A percentage already expressed in percent units (the draft inputs and their control total). */
export function formatPlannerPercentUnits(percent: string | null | undefined, digits = 2): string {
    if (percent === null || percent === undefined) return EMPTY;
    const canonical = canonicalDecimal(percent);
    return canonical === null ? EMPTY : formatRoundedPercent(canonical, digits, false);
}

/** `percent` (percent units) rounded exactly to `digits`, then written by the shared formatter, which no longer rounds it. */
function formatRoundedPercent(percent: string, digits: number, signed: boolean): string {
    const rounded = roundDecimal(percent, digits);
    return rounded === null ? EMPTY : maskable(formatPercent(Number(rounded), {scale: 1, signed, digits}), 'public');
}

/**
 * R10.8: a weight is shown to `digits` decimals with no «≈». An exact ratio such as 1/3 has no finite
 * decimal, so the mark sat on most weights and only said that two decimals are a rounding.
 * Quantities and rates keep it; an amount carries it only when the rounding to the minor unit of its
 * currency changed it (R14). Amendments of the C0 rule, recorded in the plan.
 */
export function formatExactPercent(value: PlannerExactNumber, digits = 2): string {
    // R14: the exact value, rounded once. A ratio's display_decimal is already a rounding (6 places): rounding it
    // again could turn 30.5949995% into 30.60%.
    const fraction = value.kind === 'finite_decimal' ? value.value : roundRatio(value.numerator, value.denominator, digits + 2);
    return formatPlannerPercent(fraction, {digits});
}

/**
 * F4a step 4 of project 67: a share of one as percentage points, the number only («19,2» for 0.192): the Rebalancer's
 * «largest deviation from the target». The catalogue writes «points» around it. Rounded once, exactly, to `digits`;
 * public, like every weight.
 */
export function formatExactPoints(value: PlannerExactNumber, digits = 1): string {
    const fraction = value.kind === 'finite_decimal' ? value.value : roundRatio(value.numerator, value.denominator, digits + 2);
    const canonical = canonicalDecimal(fraction);
    const points = canonical === null ? null : shiftDecimal(canonical, 2);
    const rounded = points === null ? null : roundDecimal(points, digits);
    if (rounded === null) return EMPTY;
    return maskable(Number(rounded).toLocaleString(uiLocale(), {minimumFractionDigits: digits, maximumFractionDigits: digits}), 'public');
}

/**
 * L2 distance in squared valuation money: personal, unit outside the mask (`≈••• EUR²`). R14: two decimals, `≈` when
 * the rounding changes it. Squared money has no minor unit, so G3 does not apply: 0.004 is `≈0`.
 */
export function formatPlannerL2(value: PlannerExactNumber, currencyCode: string): string {
    const shown = exactRoundedDisplay(value, SOLVER_COUNT_DIGITS);
    const canonical = canonicalDecimal(shown.text);
    if (canonical === null) return EMPTY;
    const digits = maskable(Number(canonical).toLocaleString(uiLocale(), {maximumFractionDigits: SOLVER_COUNT_DIGITS}), 'personal');
    return [(shown.approx ? '≈' : '') + digits, currencyCode + '²'].join(' ');
}

/** An objective or solver value, formatted by its declared unit. */
export function formatObjectiveValue(value: PlannerExactNumber, unit: PlannerObjectiveUnit, digits?: CurrencyDigits): string {
    if (unit.kind === 'valuation_money') return formatExactMoneyPlain({value, currency: unit.currency_code}, {digits});
    if (unit.kind === 'valuation_money_squared') return formatPlannerL2(value, unit.currency_code);
    const shown = exactDisplay(value);
    const text = formatPlannerFxRate(shown.text, {approx: shown.approx});
    return unit.kind === 'minor_units' ? maskable(text, 'personal') : text;
}

/**
 * A raw solver number (primal, dual, gap) carrying the stage unit. R14: money at the minor unit of its
 * currency, a count to two decimals; `≈` when the rounding changes the reported float. A solver float is
 * not an exact amount, so G3 does not apply: 0.004 EUR is `≈0.00`. Minor units are money too, so masked,
 * but not converted: they add up cells of different currencies (PN §9.37).
 */
export function formatSolverNumber(value: string | null | undefined, unit: PlannerObjectiveUnit, digits?: CurrencyDigits): string {
    if (value === null || value === undefined) return EMPTY;
    if (unit.kind === 'valuation_money') return formatPlannerMoneyPlain(value, unit.currency_code, {digits, minorUnit: true});
    if (unit.kind === 'valuation_money_squared') return formatPlannerL2({kind: 'finite_decimal', value}, unit.currency_code);
    const canonical = canonicalDecimal(value);
    if (canonical === null) return EMPTY;
    const rounded = roundDecimal(canonical, SOLVER_COUNT_DIGITS) ?? canonical;
    const text = formatPlannerFxRate(rounded, {approx: rounded !== canonical});
    return unit.kind === 'minor_units' ? maskable(text, 'personal') : text;
}

/** The plural count of a solver number counted in minor units: of the digits `formatSolverNumber` shows, masked with them. */
export function solverMinorUnitsCount(value: string): number {
    const canonical = canonicalDecimal(value);
    return canonical === null ? NaN : plannerQuantityCount(canonicalDecimal(roundDecimal(canonical, SOLVER_COUNT_DIGITS) ?? canonical));
}

/**
 * DF-8h-0: the whole value of a solver number `formatSolverNumber` rounds (money at its minor unit, a count to two
 * decimals), for the cell's `data-copy-text`. Null when the rounding dropped no digit, and for money, minor units
 * included, while privacy masks it (a count is public, as `formatSolverNumber` shows it); squared money keeps its own form.
 */
export function solverNumberCopyText(value: string | null | undefined, unit: PlannerObjectiveUnit, digits?: CurrencyDigits): string | null {
    if (value === null || value === undefined) return null;
    const canonical = canonicalDecimal(value);
    if (canonical === null) return null;
    if (unit.kind === 'valuation_money') {
        if (shouldMaskAmount('personal')) return null;
        const places = (digits ?? cldrCurrencyDigits)(unit.currency_code);
        return roundDecimal(canonical, places) === canonical ? null : formatPlannerMoneyPlain(canonical, unit.currency_code, {digits});
    }
    if (unit.kind === 'valuation_money_squared') return null;
    if (unit.kind === 'minor_units' && shouldMaskAmount('personal')) return null;
    return roundDecimal(canonical, SOLVER_COUNT_DIGITS) === canonical ? null : formatPlannerFxRate(canonical);
}

/** A calendar date (`YYYY-MM-DD`) in the interface locale (`uiLocale()`, M-18), with no timezone shift. Public. */
export function formatPlannerDate(value: string | null | undefined, locale?: string | null): string {
    if (!value) return EMPTY;
    return formatNumericDay(value, locale ?? uiLocale());
}

/** When a fact was copied or entered. Public. */
export function formatPlannerTimestamp(value: string | null | undefined, locale?: string | null): string {
    if (!value) return EMPTY;
    const parsed = new Date(value);
    return Number.isNaN(parsed.getTime()) ? value : formatDateTime(parsed, locale ?? uiLocale());
}

/**
 * When copied data refers to, for a copy badge: data of today shows the date and time the copy ran; data of an
 * earlier day, or a copy with no readable time, shows only its date. Public.
 */
export function formatCopyStamp(asOf: string | null | undefined, capturedAt: string | null | undefined, locale?: string | null, now: Date = new Date()): string {
    if (!asOf) return EMPTY;
    const captured = capturedAt ? new Date(capturedAt) : null;
    if (captured === null || Number.isNaN(captured.getTime()) || asOf < defaultAsOf(now)) return formatPlannerDate(asOf, locale);
    return captured.toLocaleString(locale ?? uiLocale(), {year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit'});
}
