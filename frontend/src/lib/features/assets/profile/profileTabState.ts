/**
 * profileTabState — the logic of the «Profilo» tab of the asset page (plan 68, E3+E4), as pure functions: the tab keeps
 * the DOM and the network (`profileStore`), this module decides what each part shows.
 *
 * - **The period** is the one chosen at the top of the asset page (I16): two days, or `start: 'min'` for «Tutti», up to
 *   the page's last day. The backend clips every voice's steps to it.
 * - **A voice's value** is its last step in the period: `value`, `emptied` on purpose (a null value), or `unavailable`
 *   (no step). A value that changes at every read and was last confirmed more than 30 days ago is «non aggiornato»: the
 *   backend says so on the last step (D1d), `staleSince` gives the day.
 * - **Where a voice goes** comes from the catalogue, never from a list here: `key_figure` makes a card, `charted` gives
 *   it a chart of its steps, `groups` place it in the details (the fund, the company, the coin, the identity, the bond). A
 *   voice with no group has no cell (the issuer's LEI, the voices other lanes read). The details an asset shows follow
 *   its type (`detailGroupsOf`, D-27): the coin's group on a cryptocurrency only.
 * - **The classification** shows the composition of one day: «dati al» lists the days a composition changed in the
 *   period, newest first.
 * - **The company's sector** is the sector map of a share: one sector at 100 %. A map of several sectors is a fund's,
 *   shown by the classification only.
 *
 * No financial quantity is computed here: values are found and written. A percentage, stored as a fraction, is shifted
 * to percent on its decimal text (`fractionToPercent`) before it is drawn or written.
 *
 * @module features/assets/profile/profileTabState
 */
import {formatCompactCurrencyAmountPlain, formatExactCurrencyAmountPlain} from '$lib/utils/currency/currencyFormat';
import {alignedMinFraction, formatCompactDecimal, formatExactDecimal} from '$lib/utils/core/formatFixed';
import {decimalDigitCounts, NO_DECIMAL_CAP} from '$lib/utils/core/parseDecimalInput';
import {compareDecimal, fractionToPercent} from '$lib/utils/core/exactDecimal';
import {formatPercent} from '$lib/utils/core/formatPercent';
import {sectorI18nKey} from '$lib/utils/assetTypes';
import {valueAt} from '$lib/utils/stepSeries';
import {panelWeights} from './profileEditState';
import type {ProfileDateRange, ProfileStep, ProfileVoice, ProfileVoices} from './profileStore';
import {formatNumericDay} from '$lib/utils/core/formatAxisDate';

// =============================================================================
// The period
// =============================================================================

/** The period of the asset page: its two days, and whether it is «Tutti». */
export interface PagePeriod {
    start: string;
    end: string;
    all: boolean;
}

/** The range the tab reads: the page's two days, or `start: 'min'` for «Tutti». */
export function profileReadRange(period: PagePeriod): ProfileDateRange {
    return period.all ? {start: 'min', end: period.end} : {start: period.start, end: period.end};
}

// =============================================================================
// A voice's value
// =============================================================================

/** What a cell shows: a value, a value emptied on purpose, or nothing in the period. */
export type ProfileCellState = 'value' | 'emptied' | 'unavailable';

/** One voice as a cell shows it: its last step in the period. */
export interface ProfileCell {
    key: string;
    voice: ProfileVoice;
    state: ProfileCellState;
    step: ProfileStep | null;
}

/** The cell of a voice: its last step in the period. */
export function profileCell(voice: ProfileVoice, steps: readonly ProfileStep[] | undefined): ProfileCell {
    const last = steps && steps.length ? steps[steps.length - 1] : null;
    const state: ProfileCellState = last === null ? 'unavailable' : last.value === null || last.value === undefined ? 'emptied' : 'value';
    return {key: voice.key, voice, state, step: last};
}

/**
 * «Non aggiornato» (D1d): the day «now» of a voice was last confirmed, when the backend says it is more than 30 days ago
 * (`stale` on the last step); null for a fresh value, a step with no signal, an emptied voice or no step.
 */
export function staleSince(cell: ProfileCell): string | null {
    const step = cell.step;
    return cell.state === 'value' && step?.stale === true && step.confirmed_on ? String(step.confirmed_on) : null;
}

// =============================================================================
// Key figures
// =============================================================================

/** One point of a card's chart, as `PriceChartCompact` draws it; `missing` breaks the line. */
export interface ProfileChartPoint {
    date: string;
    value: number;
    missing?: boolean;
}

/** A key figure card: its cell, and the points of its chart (null: no chart). */
export interface KeyFigureCard extends ProfileCell {
    chart: ProfileChartPoint[] | null;
}

/** The number a chart draws for one stored value: a percentage in percent, an amount by its number; null otherwise. */
export function chartNumber(voice: ProfileVoice, value: unknown): number | null {
    if (value === null || value === undefined) return null;
    let text: string | null = null;
    if (voice.shape === 'percentage') text = fractionToPercent(String(value));
    else if (voice.shape === 'number') text = String(value);
    else if (voice.shape === 'amount') text = String((value as {amount?: unknown}).amount ?? '');
    if (text === null || text === '') return null;
    const number = Number(text);
    return Number.isFinite(number) ? number : null;
}

/**
 * The points of a charted voice: one at the start of each step, and one closing the line on the last day. A step with
 * no number (emptied) breaks the line. Null when nothing in the period can be drawn.
 */
export function chartPoints(voice: ProfileVoice, steps: readonly ProfileStep[] | undefined): ProfileChartPoint[] | null {
    if (!steps || !steps.length) return null;
    const points: ProfileChartPoint[] = steps.map((point) => {
        const number = chartNumber(voice, point.value);
        return number === null ? {date: point.date, value: 0, missing: true} : {date: point.date, value: number};
    });
    if (points.every((point) => point.missing)) return null;
    const last = steps[steps.length - 1];
    const closing = points[points.length - 1];
    if (last.through !== last.date) points.push(closing.missing ? {date: last.through, value: 0, missing: true} : {date: last.through, value: closing.value});
    return points;
}

/** The key figure cards: every key figure of the catalogue, in its order, with a chart when the voice is charted. */
export function keyFigureCards(catalogue: readonly ProfileVoice[], voices: ProfileVoices): KeyFigureCard[] {
    return catalogue
        .filter((voice) => voice.key_figure)
        .map((voice) => {
            const steps = voices[voice.key];
            return {...profileCell(voice, steps), chart: voice.charted ? chartPoints(voice, steps) : null};
        });
}

// =============================================================================
// Details
// =============================================================================

/** The groups of the details, in the order the tab shows them. */
export const DETAIL_GROUPS = ['fund', 'company', 'crypto', 'identity', 'bond'] as const;
export type DetailGroupId = (typeof DETAIL_GROUPS)[number];

export interface DetailGroup {
    group: DetailGroupId;
    cells: ProfileCell[];
}

/** The groups an asset's type shows always, in order: a cryptocurrency its coin and its identity (D-27, «La moneta» only
 *  there), any other the fund, the company, the identity and the bond, as before. */
export function detailGroupsOf(assetType: string): DetailGroupId[] {
    return assetType === 'CRYPTO' ? ['crypto', 'identity'] : ['fund', 'company', 'identity', 'bond'];
}

/** A voice that only a cryptocurrency has: every detail group it is in is the coin's. */
function cryptoOnly(voice: ProfileVoice): boolean {
    const groups = (voice.groups as readonly string[]).filter((group) => (DETAIL_GROUPS as readonly string[]).includes(group));
    return groups.length > 0 && groups.every((group) => group === 'crypto');
}

/**
 * Whether a voice is offered for an asset of this type (for the profile editor's list, D-27): a voice only a
 * cryptocurrency has (its categories) is not, on another asset, unless a value is already there. An unknown type (none
 * given) filters nothing; every other voice is offered on every type, as before.
 */
export function voiceOffered(voice: ProfileVoice, assetType: string | null | undefined, hasValue = false): boolean {
    return hasValue || !assetType || assetType === 'CRYPTO' || !cryptoOnly(voice);
}

/** A map in the details (the company's sector): shown only when it is one key at 100 %. */
function oneKeyMapCell(cell: ProfileCell): ProfileCell {
    if (cell.state !== 'value') return cell;
    const keys = Object.keys((cell.step?.value ?? {}) as Record<string, unknown>);
    return keys.length === 1 ? cell : {...cell, state: 'unavailable'};
}

/** The cells of one group: the voices the catalogue places in it, in catalogue order. */
function groupCells(group: DetailGroupId, catalogue: readonly ProfileVoice[], voices: ProfileVoices): ProfileCell[] {
    return catalogue
        .filter((voice) => (voice.groups as readonly string[]).includes(group))
        .map((voice) => {
            const cell = profileCell(voice, voices[voice.key]);
            return voice.shape === 'map' ? oneKeyMapCell(cell) : cell;
        });
}

/**
 * The detail groups of an asset of `assetType`: the ones its type shows always, each with every voice of it, then, for
 * what is saved outside them, the other groups with only the cells that hold a value and are not shown yet (a value saved
 * on an asset of another type stays visible). A voice is in one place at most.
 */
export function detailGroups(catalogue: readonly ProfileVoice[], voices: ProfileVoices, assetType = ''): DetailGroup[] {
    const own = detailGroupsOf(assetType);
    const shown = own.map((group) => ({group, cells: groupCells(group, catalogue, voices)}));
    const seen = new Set(shown.flatMap((entry) => entry.cells.map((cell) => cell.key)));
    for (const group of DETAIL_GROUPS) {
        if (own.includes(group)) continue;
        const cells = groupCells(group, catalogue, voices).filter((cell) => cell.state === 'value' && !seen.has(cell.key));
        if (!cells.length) continue;
        cells.forEach((cell) => seen.add(cell.key));
        shown.push({group, cells});
    }
    return shown;
}

// =============================================================================
// Classification
// =============================================================================

const COMPOSITION_KEYS = ['geography', 'sector'] as const;

/**
 * The days a composition (countries, sectors) changed in the period, newest first. An emptying is a change too: the
 * newest day is always the state at the end of the period, so the default never shows a composition emptied since.
 * Days that say the same source date («dati al») are one choice, the newest (87 B8).
 */
export function compositionDays(voices: ProfileVoices): string[] {
    const days = new Set<string>();
    for (const key of COMPOSITION_KEYS) {
        for (const point of voices[key] ?? []) days.add(point.date);
    }
    // One day for each «dati al» (87 B8): days whose label is the same source date show the same data of the source, so
    // the newest stands for them all. A label of another kind keeps its days: an emptying by hand changes no label.
    const seen = new Set<string>();
    return [...days]
        .sort()
        .reverse()
        .filter((day) => {
            const label = compositionLabel(voices, day);
            if (label?.kind !== 'source_date') return true;
            if (seen.has(label.day)) return false;
            seen.add(label.day);
            return true;
        });
}

/** The countries and the sectors of one day, as fractions; null where the day has none. */
export function compositionAt(voices: ProfileVoices, day: string): {geography: Record<string, number> | null; sector: Record<string, number> | null} {
    const at = (key: (typeof COMPOSITION_KEYS)[number]) => panelWeights(valueAt(voices[key] ?? [], day)?.value ?? null);
    return {geography: at('geography'), sector: at('sector')};
}

/** What «dati al» says of a composition: the source's date, the day it was read, or «from before the profile». */
export type CompositionLabel = {kind: 'source_date' | 'opened_on'; day: string} | {kind: 'legacy'};

/**
 * The label of the composition of one day (PROF, 17/11): the source's date when it gives one («dati al 30/09»), else the
 * true day of the read («dal 04/10»), never the step's `date`, which the period cuts. A value from before the profile
 * (`legacy`) gets no date: its day is a convention (A4b), and showing it would date the data. Of the two parts, the
 * newest. A day on which both are empty says the day the last one was emptied: with no words the stepper would vanish, and
 * with it the way back to the older versions. Null when the day has no version at all.
 */
export function compositionLabel(voices: ProfileVoices, day: string): CompositionLabel | null {
    let best: {kind: 'source_date' | 'opened_on'; day: string} | null = null;
    let legacy = false;
    let emptied: string | null = null;
    for (const key of COMPOSITION_KEYS) {
        const point = valueAt(voices[key] ?? [], day);
        if (!point) continue;
        if (point.value === null || point.value === undefined) {
            const opened = String(point.opened_on ?? point.date);
            if (emptied === null || opened > emptied) emptied = opened;
            continue;
        }
        if (point.source === 'legacy') {
            legacy = true;
            continue;
        }
        const candidate = point.source_date ? {kind: 'source_date' as const, day: String(point.source_date)} : {kind: 'opened_on' as const, day: String(point.opened_on ?? point.date)};
        if (best === null || candidate.day > best.day) best = candidate;
    }
    if (best) return best;
    if (legacy) return {kind: 'legacy'};
    return emptied === null ? null : {kind: 'opened_on', day: emptied};
}

// =============================================================================
// Writing a value
// =============================================================================

/** What writing a value needs from outside: the labels, the locale, the countries' names. */
export interface ProfileFormatContext {
    translate: (key: string) => string;
    locale: string;
    countryName: (iso3: string) => string;
    /**
     * DF-8h-2: `table` writes a number or an amount compact (its whole value goes to the copy, `profileValueCopy`);
     * `detail`, the default, every digit.
     */
    mode?: 'table' | 'detail';
    /** DF-8h-2/4b: in a table, the decimals of the value's column on its page (`CellContext.fractionDigits`). */
    alignTo?: number;
}

/** A calendar day (`YYYY-MM-DD`) as the profile writes it, in numbers: no time-zone shift. */
export function formatProfileDay(iso: string, locale: string): string {
    return formatNumericDay(iso, locale);
}

/** The fewest decimals of a number in a table: 0, or its column's when aligned (DF-8h-4b). */
function tableMinFraction(text: string, context: ProfileFormatContext): number {
    return context.alignTo === undefined ? 0 : alignedMinFraction(text, context.alignTo);
}

/** A number of the profile from its text (DF-8h-2), no double: compact in a table, every digit in a detail. */
function formatNumber(raw: string, context: ProfileFormatContext): string {
    const text = raw.trim();
    if (decimalDigitCounts(text) === null) return raw;
    if (context.mode === 'table') return formatCompactDecimal(text, {minFraction: tableMinFraction(text, context), locale: context.locale});
    return formatExactDecimal(text, {minFrac: 0, maxFrac: NO_DECIMAL_CAP, locale: context.locale});
}

/** The decimal text a table lines up for a value (DF-8h-4b): a number's, an amount's; null for any other shape. */
export function profileAlignText(voice: ProfileVoice, value: unknown): string | null {
    if (value === null || value === undefined) return null;
    const text = voice.shape === 'number' ? String(value).trim() : voice.shape === 'amount' ? String((value as {amount?: unknown}).amount ?? '').trim() : null;
    return text !== null && decimalDigitCounts(text) !== null ? text : null;
}

/**
 * What a table cell copies for a value (DF-8h-2): its whole form, when the compact one drops digits; null when they read
 * the same, or the shape is not a number or an amount.
 */
export function profileValueCopy(voice: ProfileVoice, value: unknown, context: ProfileFormatContext): string | null {
    if (profileAlignText(voice, value) === null) return null;
    const whole = formatProfileValue(voice, value, {...context, mode: 'detail', alignTo: undefined});
    const shown = formatProfileValue(voice, value, {...context, mode: 'table', alignTo: undefined});
    return whole === shown ? null : whole;
}

/** The period a figure covers, written beside its value (BI-PROF): for a fiscal year's figure, «fiscal year 2025» from the
 * year of its source date (the end of that fiscal year); null for any other voice, or when the step has no source date. */
export function periodLabel(cell: ProfileCell, label: (year: string) => string): string | null {
    if (cell.voice.period !== 'fiscal_year' || cell.state !== 'value') return null;
    const day = cell.step?.source_date;
    return day ? label(String(day).slice(0, 4)) : null;
}

/** A web address the tab may open as a link: http or https only. */
export function isWebAddress(text: string): boolean {
    return /^https?:\/\/\S+$/i.test(text);
}

/** A stored value as the tab writes it; '' for a missing value. Amounts are public figures of the asset, never masked. */
export function formatProfileValue(voice: ProfileVoice, value: unknown, context: ProfileFormatContext): string {
    if (value === null || value === undefined || value === '') return '';
    const {translate, locale} = context;
    switch (voice.shape) {
        case 'percentage': {
            const percent = fractionToPercent(String(value));
            return percent === null ? String(value) : formatPercent(Number(percent), {signed: false, digits: 4, trim: true, locale});
        }
        case 'number': {
            const number = formatNumber(String(value), context);
            return voice.unit ? `${number} ${translate(`assets.profile.units.${voice.unit}`)}` : number;
        }
        case 'amount': {
            // DF-8h-2: every digit the amount has, from its text, no zeros added (a fund's size reads 55 200 000 000 €).
            const amount = value as {amount?: unknown; currency?: unknown};
            const text = String(amount.amount ?? '').trim();
            const currency = String(amount.currency ?? '');
            if (decimalDigitCounts(text) === null) return `${text} ${currency}`.trim();
            if (context.mode === 'table') return formatCompactCurrencyAmountPlain(text, currency, {sensitivity: 'public', minFraction: tableMinFraction(text, context), locale});
            return formatExactCurrencyAmountPlain(text, currency, {sensitivity: 'public', minFraction: 0, locale});
        }
        case 'date':
            return formatProfileDay(String(value), locale);
        case 'choice':
            return translate(`assets.profile.choices.${voice.key}.${String(value)}`);
        case 'country':
            return context.countryName(String(value));
        case 'map': {
            // One key (a share's sector): its label. Several: the three largest, each with its weight in percent.
            const label = (key: string) => (voice.map_keys === 'country' ? context.countryName(key) : translate(`sectors.${sectorI18nKey(key)}`));
            const entries = Object.entries(value as Record<string, unknown>).map(([key, weight]) => [key, String(weight)] as const);
            if (entries.length === 1) return label(entries[0][0]);
            return [...entries]
                .sort((left, right) => compareDecimal(right[1], left[1]) ?? 0)
                .slice(0, 3)
                .map(([key, weight]) => `${label(key)} ${formatPercent(Number(fractionToPercent(weight) ?? weight), {signed: false, digits: 2, trim: true, locale})}`)
                .join(', ');
        }
        case 'table': {
            const schedule = value as Array<{from?: string; to?: string}>;
            return schedule.length ? `${formatProfileDay(schedule[0].from ?? '', locale)} → ${formatProfileDay(schedule[schedule.length - 1].to ?? '', locale)}` : '';
        }
        default:
            return String(value);
    }
}
