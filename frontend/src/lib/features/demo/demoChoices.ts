/**
 * The harmless writes: what a visitor may change in the demo, kept in the page until it reloads.
 *
 * A closed list: the preferences, the guides completed or skipped, the news read. Every other write is refused, one added
 * to the app tomorrow too.
 *
 * @module features/demo/demoChoices
 */

type Json = Record<string, unknown>;

export const PREFERENCES = '/api/v1/settings/user';
const GUIDES = '/api/v1/settings/onboarding';
const GUIDE_DONE = /^\/api\/v1\/settings\/onboarding\/([^/]+)(?:\/steps\/([^/]+))?\/(complete|skip)$/;
const NEWS_SEEN = '/api/v1/auth/whats-new/seen';
const VISITOR = '/api/v1/auth/me';

interface Progress extends Json {
    current_version: number;
}
interface Guide extends Progress {
    flow: string;
    steps?: Array<Progress & {step_id: string}> | null;
}

export interface KeptChoices {
    /** The answer to a write the demo accepts, its body null when the route has none; null when the write is not one of these. */
    write(method: string, path: string, body: unknown): Promise<{body: unknown} | null>;
    /** The answer to a read, with what the visitor changed. */
    read(path: string, answer: unknown): unknown;
}

/** What a write changes, by the route's rules: a field sent as null stays as it was, the picture apart; `ui_preferences` is joined key by key and a null key leaves it. */
function changed(before: Json, updates: Json): Json {
    const fields = Object.entries(updates).filter(([name, value]) => value !== undefined && (value !== null || name === 'avatar_url'));
    const joined = (value: unknown) => Object.fromEntries(Object.entries({...(before.ui_preferences as Json | null), ...(value as Json)}).filter(([, entry]) => entry !== null));
    return Object.fromEntries(fields.map(([name, value]) => [name, name === 'ui_preferences' ? joined(value) : value]));
}

/**
 * `recorded` gives the recorded answer of an address; undefined when there is none. `language` is the one the demo opened
 * in: the preferences begin with it, not with the one recorded, and then only a save changes them, as in the app.
 */
export function createKeptChoices(recorded: (path: string) => Promise<unknown>, language?: string): KeptChoices {
    const preferences: Json = language === undefined ? {} : {language};
    const guides = new Map<string, Guide>();
    let newsSeen = false;

    function read(path: string, answer: unknown): unknown {
        if (path === PREFERENCES) return {...(answer as Json), ...preferences};
        if (path === GUIDES) return {...(answer as Json), flows: (answer as {flows: Guide[]}).flows.map((guide) => guides.get(guide.flow) ?? guide)};
        if (path === VISITOR && newsSeen) return {...(answer as Json), user: {...(answer as {user: Json}).user, whats_new: null}};
        return answer;
    }

    async function write(method: string, path: string, body: unknown): Promise<{body: unknown} | null> {
        if (method === 'POST' && path === NEWS_SEEN) {
            newsSeen = true;
            return {body: null};
        }
        if (method === 'PUT' && path === PREFERENCES) {
            const before = await recorded(PREFERENCES);
            if (before === undefined) return null;
            Object.assign(preferences, changed(read(PREFERENCES, before) as Json, body as Json));
            return {body: read(PREFERENCES, before)};
        }
        const [, flow, step, verb] = (method === 'POST' && GUIDE_DONE.exec(path)) || [];
        if (flow === undefined) return null;
        const before = await recorded(GUIDES);
        const guide = before === undefined ? undefined : (read(GUIDES, before) as {flows: Guide[]}).flows.find((one) => one.flow === flow);
        if (!guide) return null;
        const done = <T extends Progress>(one: T): T => ({...one, status: verb === 'skip' ? 'skipped' : 'completed', version: one.current_version, update_available: false});
        const after = step === undefined ? done(guide) : {...guide, steps: guide.steps?.map((one) => (one.step_id === step ? done(one) : one)) ?? null};
        guides.set(flow, after);
        return {body: after};
    }

    return {read, write};
}
