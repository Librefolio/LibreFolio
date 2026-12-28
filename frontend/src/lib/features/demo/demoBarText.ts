/**
 * What the demo's bar writes (SD-3): which message, with which days, for the notice the stand-in backend gives.
 *
 * The messages are in `./i18n`. Italian says «dell'11», «dall'8», «l'11»: the article joins the day before 8 and 11, so
 * each day comes with an `article` value the Italian messages choose on; the other languages ignore it.
 *
 * @module features/demo/demoBarText
 */
import {CALENDAR_RETURN_PRESETS, CALENDAR_RETURN_UNIT_LABEL_KEYS} from '$lib/components/charts/calendarReturnWindow';
import {L3_WINDOW_PRESETS} from '$lib/features/risk/levels/l3Trajectory';
import {formatDay} from '$lib/utils/core/formatAxisDate';
import type {DemoNotice} from './demoNotice';

export interface BarMessage {
    key: string;
    /** A list of messages is written with its commas. */
    values?: Record<string, string | BarMessage[]>;
}

/** The message in the reader's words: `translate` is the page's translator. */
export function writeMessage({key, values = {}}: BarMessage, translate: (key: string, options: {values: Record<string, string>}) => string): string {
    const written = Object.entries(values).map(([name, value]) => [name, Array.isArray(value) ? value.map((one) => writeMessage(one, translate)).join(', ') : value]);
    return translate(key, {values: Object.fromEntries(written)});
}

/** The bold sentence and the one after it; `body` is null when there is nothing more to say. */
export interface BarText {
    title: BarMessage;
    body: BarMessage | null;
}

const ELIDED_DAYS = new Set([8, 11]);

const article = (day: string): string => (ELIDED_DAYS.has(Number(day.slice(8, 10))) ? 'elided' : 'plain');

const windowNames = (presets: ReadonlyArray<{count: number; unit: keyof typeof CALENDAR_RETURN_UNIT_LABEL_KEYS}>): BarMessage[] => presets.map(({count, unit}) => ({key: CALENDAR_RETURN_UNIT_LABEL_KEYS[unit], values: {n: String(count)}}));
/** The ready windows, as their buttons are named. */
const WINDOWS = {
    return: windowNames(CALENDAR_RETURN_PRESETS),
    risk: [...windowNames(L3_WINDOW_PRESETS), {key: 'risk.levels.l3.trajectory.period'}],
} satisfies Record<(DemoNotice & {kind: 'window'})['of'], BarMessage[]>;

/** A day without its year, `11 Jan`: the first end of a period inside one year. */
const shortDay = (day: string, locale: string): string => new Intl.DateTimeFormat(locale, {day: 'numeric', month: 'short', timeZone: 'UTC'}).format(new Date(`${day}T00:00:00Z`));

const KINDS = {
    series: {title: {key: 'demoBar.notice.period.title'}, body: {key: 'demoBar.notice.period.series'}},
    filter: {title: {key: 'demoBar.notice.filter.title'}, body: {key: 'demoBar.notice.filter.body'}},
    example: {title: {key: 'demoBar.notice.example.title'}, body: {key: 'demoBar.notice.example.body'}},
    download: {title: {key: 'demoBar.notice.download.title'}, body: {key: 'demoBar.notice.download.body'}},
    missing: {title: {key: 'demoBar.notice.missing.title'}, body: null},
    signed_in: {title: {key: 'demoBar.notice.signedIn.title'}, body: {key: 'demoBar.notice.signedIn.body'}},
    read_only: {title: {key: 'demoBar.notice.readOnly.title'}, body: {key: 'demoBar.notice.readOnly.body'}},
} as const satisfies Record<Exclude<DemoNotice['kind'], 'period' | 'currency' | 'curve' | 'window'>, BarText>;

function periodBody(start: string, end: string, locale: string): BarMessage {
    if (start === end) return {key: 'demoBar.notice.period.day', values: {day: formatDay(end, locale), article: article(end)}};
    const from = start.slice(0, 4) === end.slice(0, 4) ? shortDay(start, locale) : formatDay(start, locale);
    return {key: 'demoBar.notice.period.range', values: {start: from, startArticle: article(start), end: formatDay(end, locale), endArticle: article(end)}};
}

/** `recordedOn` is the day of the recording, «today» in the demo; `locale` is the one days are written in. */
export function demoBarText(notice: DemoNotice | null, recordedOn: string | undefined, locale: string): BarText {
    if (notice === null) {
        return {title: {key: 'demoBar.headline'}, body: recordedOn ? {key: 'demoBar.data', values: {day: formatDay(recordedOn, locale), article: article(recordedOn)}} : null};
    }
    if (notice.kind === 'period') return {title: {key: 'demoBar.notice.period.title'}, body: periodBody(notice.start, notice.end, locale)};
    if (notice.kind === 'currency') return {title: {key: 'demoBar.notice.currency.title'}, body: {key: 'demoBar.notice.currency.body', values: {currencies: notice.currencies.join(', ')}}};
    if (notice.kind === 'curve') return {title: {key: 'demoBar.notice.curve.title'}, body: {key: 'demoBar.notice.curve.body', values: {indexes: notice.indexes.join(', ')}}};
    if (notice.kind === 'window') return {title: {key: 'demoBar.notice.window.title'}, body: {key: 'demoBar.notice.window.body', values: {windows: WINDOWS[notice.of]}}};
    return KINDS[notice.kind];
}
