/**
 * profileCorrection — what «Correggi» sends for one row of «Storia del dato» (PF-M2), as pure functions: the window keeps
 * the DOM and the request. A draft is one row of «Modifica i dati» (`profileEditState`: the same typing and the same
 * light checks), or a distribution's weights, and the day the value is true from. Only what changed is sent; a coupon
 * schedule is not edited here, so only its day moves.
 *
 * @module features/assets/profile/profileCorrection
 */
import {newRow, panelWeights, pendingFromPanel, pendingFromRow, rowFromPending, rowIssues, sameStoredValue, voicePlace, type EditRow} from './profileEditState';
import type {ProfileVoice} from './profileStore';

/** The row being corrected, as far as the draft reads it. */
export interface CorrectionRow {
    key: string;
    value?: unknown;
    read_on: string;
}

export interface CorrectionDraft {
    /** The value as typed (a voice edited in a field); `emptied` is «Lascia vuoto» for every shape. */
    row: EditRow;
    /** The weights of a distribution; null for any other voice. */
    weights: Record<string, number> | null;
    /** «Vero dal» (ISO day). */
    since: string;
}

/** What `PATCH /assets/profile` takes beside the row's id: a value (null: left empty on purpose), a day. */
export interface CorrectionFields {
    value?: unknown;
    since?: string;
}

export type Correction = {kind: 'unchanged'} | {kind: 'invalid'} | {kind: 'changed'; fields: CorrectionFields};

const ROW_ID = 'correct';

function isEmptied(value: unknown): boolean {
    return value === null || value === undefined;
}

/** The draft the window opens with: the row's value as it is typed, and its day. */
export function correctionDraft(row: CorrectionRow, voice: ProfileVoice): CorrectionDraft {
    const emptied = isEmptied(row.value);
    const typed = voicePlace(voice) === 'row' ? rowFromPending({key: row.key, kind: emptied ? 'emptied' : 'value', value: row.value, origin: 'new'}, voice, ROW_ID) : {...newRow(ROW_ID, row.key, ''), emptied};
    return {row: typed, weights: voice.shape === 'map' ? (panelWeights(row.value) ?? {}) : null, since: row.read_on};
}

/** The new value the draft stands for: `undefined` while it is the row's own, `false` when it cannot be saved. */
function newValue(draft: CorrectionDraft, row: CorrectionRow, voice: ProfileVoice): {value: unknown} | undefined | false {
    const emptied = isEmptied(row.value);
    if (draft.row.emptied) return emptied ? undefined : {value: null};
    if (voice.shape === 'table') return undefined;
    if (draft.weights) {
        if (Object.keys(draft.weights).length === 0) return emptied ? undefined : {value: null};
        const value = pendingFromPanel(row.key, draft.weights, 'new').value;
        return sameStoredValue(row.value, value) ? undefined : {value};
    }
    if (rowIssues([draft.row], new Map([[voice.key, voice]])).correct) return false;
    const value = pendingFromRow(draft.row, voice)?.value;
    return sameStoredValue(row.value, value) ? undefined : {value};
}

/** What saving the draft would send. */
export function correctionOf(draft: CorrectionDraft, row: CorrectionRow, voice: ProfileVoice): Correction {
    const value = newValue(draft, row, voice);
    if (value === false || !draft.since) return {kind: 'invalid'};
    const fields: CorrectionFields = {...value, ...(draft.since !== row.read_on ? {since: draft.since} : {})};
    return Object.keys(fields).length ? {kind: 'changed', fields} : {kind: 'unchanged'};
}
