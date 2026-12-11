/**
 * @vitest-environment node
 *
 * The coverage build writes istanbul's per-file data as `JSON.parse("…")` (`scripts/coverage/coverage-data-as-json.mjs`):
 * the object literal held the client build above its 8 GB heap (11/12/2026). What must not change is the data the
 * instrumented module hands the counters at run time; what must change is the number of nodes Rollup keeps.
 */
import {parseAst} from 'vite';
import {describe, expect, it} from 'vitest';
import {coverageDataAsJson, literalValue, withCoverageDataAsJson} from '../scripts/coverage/coverage-data-as-json.mjs';

/** A module shaped like istanbul's output: the `cov_*` function first, holding `var coverageData = {…}`. */
const instrumented = `function cov_probe() {
  var path = "src/lib/probe.ts";
  var hash = "abc";
  var global = new Function("return this")();
  var gcv = "__coverage__";
  var coverageData = {
    path: "src/lib/probe.ts",
    statementMap: {
      "0": {start: {line: 1, column: 0}, end: {line: 1, column: 12}},
      "1": {start: {line: 2, column: 2}, end: {line: 2, column: 9}}
    },
    fnMap: {},
    branchMap: {
      "0": {loc: {start: {line: 2, column: 2}, end: {line: 2, column: 9}}, type: "if",
            locations: [{start: {line: 2, column: 2}, end: {line: 2, column: 9}}, {start: {line: undefined, column: undefined}, end: {line: undefined, column: undefined}}],
            line: 2}
    },
    s: {"0": 0, "1": 0},
    f: {},
    b: {"0": [0, 0]},
    inputSourceMap: {version: 3, sources: ["probe.ts"], names: [], mappings: "AAAA;AACA"},
    _coverageSchema: "1a1c01bbd47fc00a2c39e90264f33305004495a9",
    hash: "abc"
  };
  var coverage = global[gcv] || (global[gcv] = {});
  if (!coverage[path] || coverage[path].hash !== hash) {
    coverage[path] = coverageData;
  }
  var actualCoverage = coverage[path];
  cov_probe = function () { return actualCoverage; };
  return actualCoverage;
}
cov_probe();
export const answer = (cov_probe().s[0]++, 42);
`;

/** What the module's `cov_*` function hands the counters, run in isolation, as JSON. */
function coverageOf(code: string): unknown {
    const fn = parseAst(code).body[0] as unknown as {start: number; end: number};
    const run = new Function(`${code.slice(fn.start, fn.end)}; return cov_probe();`);
    return JSON.parse(JSON.stringify(run()));
}

function countNodes(node: unknown): number {
    let count = 0;
    const stack = [node];
    while (stack.length) {
        const current = stack.pop();
        if (!current || typeof current !== 'object') continue;
        if (typeof (current as {type?: unknown}).type === 'string') count += 1;
        for (const value of Object.values(current)) if (value && typeof value === 'object') stack.push(value);
    }
    return count;
}

describe('coverageDataAsJson', () => {
    it('writes the literal as JSON.parse of the same data', () => {
        const converted = coverageDataAsJson(instrumented, parseAst);

        expect(converted).not.toBeNull();
        expect(converted).toContain('var coverageData = JSON.parse(');
        expect(coverageOf(converted!)).toEqual(coverageOf(instrumented));
    });

    it('leaves the rest of the module as it was', () => {
        const converted = coverageDataAsJson(instrumented, parseAst)!;

        expect(converted.endsWith('export const answer = (cov_probe().s[0]++, 42);\n')).toBe(true);
        expect(converted.startsWith('function cov_probe() {\n  var path = "src/lib/probe.ts";')).toBe(true);
    });

    it('cuts the nodes Rollup keeps', () => {
        const converted = coverageDataAsJson(instrumented, parseAst)!;

        expect(countNodes(parseAst(converted)) * 2).toBeLessThan(countNodes(parseAst(instrumented)));
    });

    it('returns null for a module istanbul did not instrument', () => {
        expect(coverageDataAsJson('export const x = 1;\n', parseAst)).toBeNull();
    });

    it('returns null, keeping the literal, when a value is not plain JSON data', () => {
        const odd = instrumented.replace('fnMap: {},', 'fnMap: {extra: Symbol.iterator},');

        expect(coverageDataAsJson(odd, parseAst)).toBeNull();
    });
});

describe('literalValue', () => {
    const valueOf = (source: string) => {
        const statement = parseAst(`(${source});`).body[0] as unknown as {expression: unknown};
        return literalValue(statement.expression);
    };

    it('reads objects, arrays, strings, numbers, booleans, null and negative numbers', () => {
        expect(valueOf('{a: [1, -2, "x"], "b": {c: true, d: null}}')).toEqual({a: [1, -2, 'x'], b: {c: true, d: null}});
    });

    it('drops a key whose value is undefined, as JSON does', () => {
        expect(valueOf('{line: undefined, column: 3}')).toEqual({column: 3});
    });

    it('refuses undefined inside an array: JSON would turn it into null', () => {
        expect(() => valueOf('[1, undefined]')).toThrow();
    });

    it('refuses calls, other identifiers, spreads and computed keys', () => {
        for (const source of ['{a: f()}', '{a: b}', '[...x]', '{[k]: 1}', '{a: 1n}', '{a: /x/}']) {
            expect(() => valueOf(source), source).toThrow();
        }
    });
});

describe('withCoverageDataAsJson', () => {
    it('hands Rollup the converted code and no sourcemap', async () => {
        const istanbul = {name: 'vite:istanbul', transform: () => ({code: instrumented, map: {mappings: 'AAAA'}})};
        const wrapped = withCoverageDataAsJson(istanbul as never);
        const transform = wrapped.transform as unknown as (this: unknown, ...args: unknown[]) => Promise<{code: string; map: unknown}>;

        const result = await transform.call({parse: parseAst}, instrumented, 'src/lib/probe.ts', {});

        expect(result.map).toBeNull();
        expect(result.code).toContain('JSON.parse(');
        expect(wrapped.name).toBe('vite:istanbul');
    });

    it('passes through a module the plugin skipped', async () => {
        const wrapped = withCoverageDataAsJson({name: 'vite:istanbul', transform: () => undefined} as never);
        const transform = wrapped.transform as unknown as (this: unknown, ...args: unknown[]) => Promise<unknown>;

        expect(await transform.call({parse: parseAst}, 'x', 'node_modules/x.js', {})).toBeUndefined();
    });
});
