/**
 * @vitest-environment node
 *
 * Keys written in the code — a gate over the source, not a test of behaviour.
 *
 * A key that no catalogue holds is drawn as its own name: the reader of the Risk tab's time bar read «common.today».
 * `./dev.py i18n audit` walks the catalogue and asks who uses each key; nothing walked the code and asked the
 * catalogue, and `i18n check` only compares the four languages with each other.
 *
 * The rule: **a key written whole in a call to the translator is a text of the English catalogue** (the other three
 * languages are held equal to it by `i18n check`). Only whole literals are read: `$t(`ns.${kind}`)`, `'ns.' + code`
 * and keys handed around in variables stay with the audit.
 */
import {describe, expect, it} from 'vitest';
import {readdirSync, readFileSync, statSync} from 'node:fs';
import {join, relative} from 'node:path';
import {fileURLToPath} from 'node:url';

const SRC = fileURLToPath(new URL('./', import.meta.url));

/** `$t('a.b')`, `$_('a.b', …)`, `get(t)('a.b')`: the whole first argument is one quoted key. */
const CALL = /(?<![\w$.])(?:\$t|\$_|get\(\s*(?:t|_)\s*\))\(\s*(['"`])([A-Za-z][\w-]*(?:\.[\w-]+)+)\1\s*[,)]/g;

/** The keys one source writes whole, with their 1-based line. */
function literalKeys(source: string): {key: string; line: number}[] {
    return [...source.matchAll(CALL)].map((match) => ({key: match[2], line: source.slice(0, match.index).split('\n').length}));
}

/** Every key of a catalogue that has a text of its own: a branch is no text. */
function textKeys(node: Record<string, unknown>, prefix = ''): string[] {
    return Object.entries(node).flatMap(([name, value]) => (typeof value === 'string' ? [prefix + name] : textKeys(value as Record<string, unknown>, `${prefix}${name}.`)));
}

function productSources(dir: string, acc: string[] = []): string[] {
    for (const entry of readdirSync(dir)) {
        const full = join(dir, entry);
        if (statSync(full).isDirectory()) {
            if (entry === 'node_modules' || entry === '__tests__' || entry === '__mocks__') continue;
            productSources(full, acc);
        } else if (/\.(svelte|ts)$/.test(entry) && !/\.(test|spec)\./.test(entry)) {
            acc.push(full);
        }
    }
    return acc;
}

describe('every key written in the code is in the catalogue', () => {
    it('reads a whole quoted key, and leaves a built one alone', () => {
        const source = ["{$t('common.today')}", "$_('a.b', {values: {n}}) + get(t)('c.d')", '$t(`e.f`)', "$t('g.' + code)", '$t(`h.${code}`)', "format('i.j')"].join('\n');
        expect(literalKeys(source)).toEqual([
            {key: 'common.today', line: 1},
            {key: 'a.b', line: 2},
            {key: 'c.d', line: 2},
            {key: 'e.f', line: 3},
        ]);
    });

    it('holds for every product source', () => {
        const catalogue = new Set(textKeys(JSON.parse(readFileSync(join(SRC, 'lib/i18n/en.json'), 'utf8'))));
        const calls = productSources(SRC).flatMap((file) => literalKeys(readFileSync(file, 'utf8')).map(({key, line}) => ({key, at: `${relative(SRC, file)}:${line}`})));

        expect(calls.length, 'the scan found almost no call: it no longer reads the sources').toBeGreaterThan(1000);
        expect(calls.filter(({key}) => !catalogue.has(key)).map(({key, at}) => `${key} — ${at}`)).toEqual([]);
    });
});
