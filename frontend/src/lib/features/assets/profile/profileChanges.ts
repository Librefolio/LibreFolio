/**
 * profileChanges.ts — one change of the asset profile as the «Ultime variazioni» panel and the «Storia del dato» window
 * show it (plan 68, E6a; 87, A3): its kind, the value before, the value after, and a short note with what the two values
 * do not say («Corretto a mano», «Tornato al valore di justETF: il 2 novembre Anna l'aveva corretto a mano», «Confermato
 * da justETF», «Dati del 30 settembre (prima, del 31 agosto)»). Until 87 the same facts were one sentence, too long for a description. The kind is
 * published on the row (`data-kind`), so the tests read it instead of a translated text.
 *
 * Plain module: the caller hands in its translation and formatters.
 */
import type {z} from 'zod';
import type {schemas} from '$lib/api';
import {compareDecimal} from '$lib/utils/core/exactDecimal';
import {sameStoredValue} from './profileEditState';
import {LINES_SHOWN, mapDiff, mapHasChart, shownPart} from './profileMapDiff';
import type {ProfileVoice} from './profileStore';

/** One change of the profile, as `POST /assets/profile/query` answers it with `changes`. */
export type ProfileChange = z.infer<typeof schemas.FAProfileChange>;

/** The kinds of a change: each one with something to add is a key under `assets.profile.changes.note`. */
export type ChangeKind = 'first' | 'firstByHand' | 'firstLegacy' | 'refilled' | 'emptied' | 'emptiedBySource' | 'byHand' | 'backFromHand' | 'confirmed' | 'newSourceDate' | 'up' | 'down' | 'changed';

const USER = 'user';
const LEGACY = 'legacy';
/** The shapes whose values go up or down. */
const ORDERED = new Set(['number', 'percentage']);

/** An optional text field of a change: the generated type also allows an array, which the server never sends. */
export function text(value: unknown): string | null {
    return typeof value === 'string' ? value : null;
}

/** Which kind a change is. */
export function changeKind(change: ProfileChange, voice: ProfileVoice | undefined): ChangeKind {
    if (change.value === null || change.value === undefined) return change.source === USER ? 'emptied' : 'emptiedBySource';
    if (!change.has_previous) {
        if (change.source === USER) return 'firstByHand';
        return change.source === LEGACY ? 'firstLegacy' : 'first';
    }
    // The voice was empty before: no «from» to name
    if (change.previous === null || change.previous === undefined) return change.source === USER ? 'firstByHand' : 'refilled';
    if (change.source === USER) return 'byHand';
    // A source after a hand (PF-D14): the same value confirms it (a row true since a past day), another one goes back
    if (text(change.previous_source) === USER) return sameStoredValue(change.value, change.previous) ? 'confirmed' : 'backFromHand';
    const sourceDate = text(change.source_date);
    const previousSourceDate = text(change.previous_source_date);
    if (voice?.shape === 'map' && sourceDate && previousSourceDate && sourceDate !== previousSourceDate) return 'newSourceDate';
    if (voice && ORDERED.has(voice.shape) && change.previous !== null && change.previous !== undefined) {
        const order = compareDecimal(String(change.value), String(change.previous));
        if (order === 1) return 'up';
        if (order === -1) return 'down';
    }
    return 'changed';
}

/** What `changeParts` needs from its caller: the translation with values, and the formatters of the page. */
export interface ChangePartsContext {
    translate: (key: string, values?: Record<string, string | number>) => string;
    /** A stored value as the profile writes it (`formatProfileValue`). */
    format: (voice: ProfileVoice, value: unknown) => string;
    /** A day as the profile writes it (`formatProfileDay`). */
    day: (iso: string) => string;
    /** A source's name: an enricher's declared name, the profile's words for `user` and `legacy`. */
    source: (code: string) => string;
    /** One entry of a distribution with its weight in percent (null: not in the map on that side). Without it, a
     *  distribution is written whole (`format`). */
    mapEntry?: (voice: ProfileVoice, key: string, percent: string | null) => string;
}

/** A change as the table shows it: the value before and after («» when there is none), and a note the two values alone
 *  do not say («» for a value that simply moved or changed). */
export interface ChangeParts {
    kind: ChangeKind;
    before: string;
    after: string;
    note: string;
    /** «Scritto a mano il …» (PF-D13): only for a value written by hand whose day is not the one it was written on. */
    written?: string;
}

/** The viewer's day of an instant (`YYYY-MM-DD`). */
function localDay(instant: string): string {
    const day = new Date(instant);
    return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`;
}

/** The kinds whose two values say it all: no note. */
const PLAIN = new Set<ChangeKind>(['up', 'down', 'changed']);

/** «Prima», «Dopo» and the note of one change (87, A3). */
export function changeParts(change: ProfileChange, voice: ProfileVoice | undefined, context: ChangePartsContext): ChangeParts {
    const kind = changeKind(change, voice);
    const show = (value: unknown) => (value === null || value === undefined ? '' : voice ? context.format(voice, value) : String(value));
    let values: Record<string, string | number> = {};
    if (kind === 'backFromHand') {
        const date = text(change.previous_read_on);
        values = {date: date ? context.day(date) : '', name: text(change.previous_user_name) ?? context.translate('assets.profile.changes.who.deletedUser'), source: context.source(change.source)};
    } else if (kind === 'confirmed') {
        values = {source: context.source(change.source)};
    } else if (kind === 'newSourceDate') {
        values = {date: context.day(text(change.source_date) ?? ''), previousDate: context.day(text(change.previous_source_date) ?? '')};
    }
    const note = PLAIN.has(kind) ? '' : context.translate(`assets.profile.changes.note.${kind}`, values);
    const moved = voice ? movedEntries(change, voice, context) : null;
    const writtenOn = change.source === USER && change.created_at ? localDay(change.created_at) : null;
    const written = writtenOn && writtenOn !== change.read_on ? {written: context.translate('assets.profile.changes.writtenOn', {date: context.day(writtenOn)})} : {};
    if (moved) return {kind, ...moved, note, ...written};
    return {kind, before: change.has_previous ? show(change.previous) : '', after: show(change.value), note, ...written};
}

/**
 * «Prima» and «Dopo» of a distribution with several entries (87 B3): only the entries that moved, the three largest
 * moves, then how many more. Null where the whole value says it better: a single country, a map emptied, no entry
 * that moved, no `mapEntry`.
 */
function movedEntries(change: ProfileChange, voice: ProfileVoice, context: ChangePartsContext): {before: string; after: string} | null {
    const mapEntry = context.mapEntry;
    const previous = change.has_previous ? change.previous : null;
    if (voice.shape !== 'map' || !mapEntry || change.value === null || change.value === undefined || !mapHasChart(previous, change.value)) return null;
    const {changed} = mapDiff(previous, change.value);
    // Only the source's date moved: the whole value, beside its note
    if (changed.length === 0) return null;
    const {shown, hidden} = shownPart(changed, LINES_SHOWN);
    const more = hidden ? [context.translate('assets.profile.changes.moreEntries', {count: hidden})] : [];
    const side = (pick: 'before' | 'after') => [...shown.map((entry) => mapEntry(voice, entry.key, entry[pick])), ...more].join('\n');
    return {before: previous === null || previous === undefined ? '' : side('before'), after: side('after')};
}
