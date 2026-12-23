/** What a recorded answer loses before anything reads it: the page that is recorded, the comparison and the demo see the same. */

/** Images and addresses of other sites. */
const ICONS = new Set(['icon_url', 'portal_url', 'avatar_url']);
/**
 * An address of the instance itself, under any name: the page loads it as an image or opens it as a link, not through the
 * demo's `fetch`, and the static site has nothing there.
 */
const INSTANCE = '/api/';

/**
 * No logo, no address, no account: the demo shows generic icons and a neutral visitor.
 * @param {string} path
 * @param {any} value
 * @returns {any}
 */
export function scrub(path, value) {
    /** @type {(node: any) => any} */
    const clean = (node) => {
        if (typeof node === 'string') return node.startsWith(INSTANCE) ? null : node;
        if (Array.isArray(node)) return node.map(clean);
        if (node === null || typeof node !== 'object') return node;
        return Object.fromEntries(Object.entries(node).map(([name, entry]) => [name, ICONS.has(name) ? null : clean(entry)]));
    };
    const answer = clean(value);
    if (path === '/api/v1/auth/me' && answer?.user) Object.assign(answer.user, {username: 'Demo', email: 'demo@example.com', is_superuser: false});
    return answer;
}
