/**
 * The administration, which the demo shows and nobody can change: the reads whose words the visitor or the clock writes
 * freely, answered from one recorded list, and the addresses a save is sent to.
 *
 * Who answers each read while the demo is recorded is in `scripts/demo/adminAnswers.mjs`.
 *
 * @module features/demo/demoAdmin
 */

import type {Json} from './demoKey';

export const PEOPLE = '/api/v1/users/search';
/** The page asks for the runs since a moment that is never the same: it is given those there are. */
export const RUNS = '/api/v1/settings/scheduler/log';

/** Who the visitor is. Its brokers are its own alone: who is on one of them is this name. */
export const VISITOR = 'Demo';

interface Person {
    id: number;
    username: string;
    avatar_url: string | null;
    is_admin: boolean;
    email: string;
}

/** The people a search finds, as the route does: the addresses and who administers only when the administrators are asked for. */
export function cutPeople(recorded: unknown, query: URLSearchParams): unknown {
    const {items} = recorded as {items: Person[]};
    const text = (query.get('q') ?? '').toLowerCase();
    const admins = query.get('admins') === 'true';
    const found = items.filter(({username, is_admin}) => username.toLowerCase().includes(text) && (!admins || is_admin) && !(query.has('exclude_broker_id') && username === VISITOR));
    return {items: admins ? found : found.map(({id, username, avatar_url}): Json => ({id, username, avatar_url}))};
}

/**
 * What only an administrator writes. The app takes a 403 there for «only an administrator can», which the demo's visitor
 * is: it hears the demo's sentence instead.
 */
const SAVES = /^\/api\/v1\/(?:settings\/(?:global|cache|plugins)|users|security|email\/test|backup\/(?:instance|restore))(?:\/|$)/;
export const isAdminSave = (method: string, path: string): boolean => method !== 'GET' && SAVES.test(path);
