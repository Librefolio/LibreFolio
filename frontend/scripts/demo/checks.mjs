/** What a recording of the public demo must pass before its site is made: each check gives the problems it found. */
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';

/** The ceiling of the whole site: the host takes 1 GB, and a visitor's first page must not wait for a heavy index. */
export const MOST_BYTES = 150e6;
const REPORT = 'POST /api/v1/portfolio/report';

/** @typedef {{answers: Record<string, string>}} Recording What `readRecording` gives. */
/** @typedef {{method: string, path: string, response: {safeParse(value: unknown): any}}} Endpoint */

const open = (/** @type {string} */ file) => JSON.parse(gunzipSync(readFileSync(file)).toString('utf8'));

/**
 * The answers the app would refuse: it checks each one with the schema of its route.
 * @param {Recording} recording
 * @param {readonly Endpoint[]} endpoints Those of the generated client.
 * @param {readonly string[]} [pieces] The routes recorded in pieces, which are answers only once put together: the browser checks them.
 */
export function schemaProblems({answers}, endpoints, pieces = []) {
    const routes = endpoints.map(({method, path, response}) => ({method: method.toUpperCase(), named: path.split('/').filter((part) => part.startsWith(':')).length, pattern: new RegExp(`^${path.replaceAll(/:[^/]+/g, '[^/]+')}$`), response})).sort((a, b) => a.named - b.named);
    return Object.entries(answers).flatMap(([key, file]) => {
        const [method, path] = key.split(' ', 2);
        if (pieces.includes(path)) return [];
        const route = routes.find((one) => one.method === method && one.pattern.test(path));
        if (!route) return [`${method} ${path}: the app has no such route`];
        const parsed = route.response.safeParse(open(file));
        if (parsed.success) return [];
        const [issue] = parsed.error.issues;
        return [`${key.slice(0, 200)}: the app refuses it at ${issue.path.join('.') || 'its root'} (${issue.code})`];
    });
}

/** @type {(answer: any) => string} */
const kindOf = (answer) => (answer === null ? 'null' : Array.isArray(answer) ? 'array' : Number.isInteger(answer) ? 'integer' : typeof answer);

/**
 * Where a value leaves the schema it is sent for, or null: the types, the required fields, the choices, the real days and
 * the sizes. The generated client reads any text where the API wants a day, and the API answers 422.
 * @param {any} value
 * @param {any} schema
 * @param {Record<string, any>} schemas Those `$ref` names.
 * @returns {string | null}
 */
function misfit(value, schema, schemas, at = 'body') {
    if (schema.$ref) return misfit(value, schemas[schema.$ref.split('/').at(-1)], schemas, at);
    const either = schema.anyOf ?? schema.oneOf;
    if (either) {
        const wrong = either.map((/** @type {any} */ one) => misfit(value, one, schemas, at));
        // The one that got furthest is the one that was meant.
        return wrong.includes(null) ? null : wrong.sort((/** @type {string} */ a, /** @type {string} */ b) => b.split('.').length - a.split('.').length)[0];
    }
    const kind = kindOf(value);
    if (schema.type && schema.type !== kind && !(schema.type === 'number' && kind === 'integer')) return `${at}: ${kind}, not ${schema.type}`;
    if ('const' in schema && value !== schema.const) return `${at}: not ${schema.const}`;
    if (schema.enum && !schema.enum.includes(value)) return `${at}: not one of ${schema.enum.join(', ')}`;
    if (schema.format === 'date' && !/^\d{4}-\d{2}-\d{2}$/.test(value)) return `${at}: not a day`;
    if (value?.length < (schema.minItems ?? schema.minLength ?? 0) || value?.length > (schema.maxItems ?? schema.maxLength ?? Infinity)) return `${at}: ${value.length} long`;
    if (kind === 'array') return value.map((/** @type {any} */ one) => misfit(one, schema.items ?? {}, schemas, `${at}[]`)).find(Boolean) ?? null;
    if (kind !== 'object') return null;
    const lacks = (schema.required ?? []).find((/** @type {string} */ name) => value[name] === undefined);
    if (lacks) return `${at}.${lacks}: missing`;
    return (
        Object.entries(value)
            // What is undefined is not sent.
            .filter(([, one]) => one !== undefined)
            .map(([name, one]) => (schema.properties?.[name] ? misfit(one, schema.properties[name], schemas, `${at}.${name}`) : schema.additionalProperties === false ? `${at}.${name}: no such field` : null))
            .find(Boolean) ?? null
    );
}

/**
 * What the API would refuse in a question before reading it, or null: `method route: field: reason`, never a value of it.
 * @param {{method: string, url: string, body: unknown}} request
 * @param {{paths: Record<string, any>, components: {schemas: Record<string, any>}}} openapi
 */
export function requestProblem({method, url, body}, {paths, components}) {
    const path = new URL(url, 'http://demo.invalid').pathname;
    const schema = paths[path]?.[method.toLowerCase()]?.requestBody?.content?.['application/json']?.schema;
    const wrong = schema ? misfit(body, schema, components.schemas) : null;
    return wrong === null ? null : `${method} ${path}: ${wrong}`;
}

/** @typedef {{key: string, secret?: boolean, default?: unknown, value?: unknown, is_set?: boolean, source?: string, locked?: boolean, env_variable?: string | null, updated_at?: string | null}} PluginField */

/**
 * The settings of the plugins, as an administrator reads them, hold only their defaults: anything else was set on this
 * computer. Each problem names the field, never its value.
 * @param {any} answer Of `GET /api/v1/settings/plugins`, before it is cleaned.
 */
export function pluginSettingsProblems(answer) {
    const found = (answer?.plugins ?? []).flatMap((/** @type {{plugin_code: string, fields?: PluginField[]}} */ {plugin_code, fields = []}) =>
        fields.flatMap((field) => {
            const reasons = [
                field.source === 'env' || field.locked || field.env_variable ? 'an environment variable sets it' : null,
                field.source === 'db' || field.is_set || field.updated_at ? 'a value is saved' : null,
                field.secret && (field.value ?? null) !== null ? 'a secret is in the answer' : null,
                JSON.stringify(field.value ?? null) !== JSON.stringify(field.default ?? null) ? 'it is not its default' : null,
            ].filter((reason) => reason !== null);
            return reasons.length > 0 ? [`${plugin_code}.${field.key}: ${reasons.join(', ')}`] : [];
        }),
    );
    return /\bLIBREFOLIO_[A-Z]/.test(JSON.stringify(answer ?? null)) ? [...found, 'an environment variable is named'] : found;
}

/** @type {(report: any) => string[]} */
const worthOf = (report) => [report?.summary?.net_worth, ...(report?.history ?? []).map((/** @type {any} */ day) => day.nav_value)].map((money) => String(money?.amount ?? 0)).filter((amount) => Number(amount) !== 0);

/**
 * The reports that share a day's worth with the gallery's snapshot, which comes from a real portfolio.
 * @param {Recording} recording
 * @param {unknown} snapshot
 */
export function snapshotProblems({answers}, snapshot) {
    const worth = new Set(worthOf(snapshot));
    return Object.entries(answers)
        .filter(([key, file]) => key.startsWith(`${REPORT} `) && worthOf(open(file)).some((amount) => worth.has(amount)))
        .map(([key]) => `${key.slice(0, 200)}: the gallery's snapshot is in the recording`);
}

/** @param {number} bytes The whole site. */
export const weightProblems = (bytes) => (bytes > MOST_BYTES ? [`the site weighs ${(bytes / 1e6).toFixed(1)} MB, over ${MOST_BYTES / 1e6} MB`] : []);
