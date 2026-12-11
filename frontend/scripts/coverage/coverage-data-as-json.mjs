/**
 * The coverage build's memory: istanbul's per-file data written as one JSON string instead of an object literal.
 *
 * `vite-plugin-istanbul` puts, at the top of every instrumented module, a function holding
 * `var coverageData = {path, statementMap, fnMap, branchMap, s, f, b, inputSourceMap, …}` — an object literal with one
 * location object per statement, function and branch arm. Measured on 40 of our `.ts` files (11/12/2026): that literal
 * is 83 % of the instrumented text and 69 % of the AST nodes Rollup parses, and Rollup keeps every module's AST until
 * the bundle is written. With ~1 400 instrumented modules the client build needed more than the 8 GB heap
 * (`NODE_HEAP_MB`) and died, every time, after the whole backend half of `--quotable all`.
 *
 * Written as `JSON.parse("…")` the same data is one string literal: one AST node instead of hundreds of thousands. At
 * run time it is the same object (JSON.parse of the same values), so the counters, the `hash` check and what the
 * Playwright fixture reads from `window.__coverage__` do not change. The positions inside it are those of the
 * instrumenter's *input*, remapped later through `inputSourceMap` (`scripts/js-coverage-report.js`), so moving text in
 * the *output* does not touch them.
 *
 * What it does change: line numbers in the module's output. So the wrapped transform returns `map: null`, and the
 * instrumented build writes no bundle sourcemaps (`vite.config.ts`): nothing reads them, the report remaps through
 * `inputSourceMap`.
 *
 * A literal this module cannot read (a value that is not plain JSON) is left as it is: the module stays correct, only
 * heavier. The count of those is printed at the end of the build.
 */

/**
 * The plain value of a literal expression node (ESTree), or throws when it is not plain JSON data.
 * @param {any} node
 * @returns {unknown}
 */
export function literalValue(node) {
    switch (node?.type) {
        case 'ObjectExpression': {
            /** @type {Record<string, unknown>} */
            const value = {};
            for (const property of node.properties) {
                if (property.type !== 'Property' || property.computed || property.kind !== 'init' || property.method) {
                    throw new Error(`not a plain property: ${property.type}`);
                }
                const key = property.key.type === 'Identifier' ? property.key.name : property.key.value;
                if (typeof key !== 'string' && typeof key !== 'number') throw new Error('not a plain key');
                const item = literalValue(property.value);
                // `{line: undefined}` (an implicit branch's location): JSON drops the key, as the coverage files the
                // fixture writes already do, and every reader sees `undefined` both ways.
                if (item !== undefined) value[String(key)] = item;
            }
            return value;
        }
        case 'ArrayExpression':
            return node.elements.map((/** @type {any} */ element) => {
                if (element === null || element.type === 'SpreadElement') throw new Error('not a plain array element');
                const item = literalValue(element);
                if (item === undefined) throw new Error('undefined in an array: JSON would make it null');
                return item;
            });
        case 'Literal':
            if (node.regex || node.bigint !== undefined) throw new Error('not a JSON literal');
            if (typeof node.value === 'number' && !Number.isFinite(node.value)) throw new Error('not a finite number');
            return node.value;
        case 'Identifier':
            if (node.name === 'undefined') return undefined;
            throw new Error(`not a JSON value: ${node.name}`);
        case 'UnaryExpression':
            if (node.operator === '-' && node.argument.type === 'Literal' && typeof node.argument.value === 'number') {
                return -node.argument.value;
            }
            throw new Error(`not a JSON value: ${node.operator}`);
        default:
            throw new Error(`not a JSON value: ${node?.type}`);
    }
}

/**
 * The `coverageData` initializer inside istanbul's top-level `cov_*` function, or `undefined`.
 * @param {any} program
 */
function findCoverageData(program) {
    for (const statement of program.body) {
        if (statement.type !== 'FunctionDeclaration' || !statement.id?.name.startsWith('cov_')) continue;
        for (const inner of statement.body.body) {
            if (inner.type !== 'VariableDeclaration') continue;
            for (const declarator of inner.declarations) {
                if (declarator.id.type === 'Identifier' && declarator.id.name === 'coverageData' && declarator.init) {
                    return declarator.init;
                }
            }
        }
    }
    return undefined;
}

/**
 * ``code`` with its istanbul ``coverageData`` literal written as ``JSON.parse("…")``; ``null`` when the module has no
 * such literal or the literal is not plain JSON data.
 * @param {string} code instrumented module
 * @param {(code: string) => any} parse an ESTree parser whose nodes carry ``start``/``end`` (Rollup's ``this.parse``)
 * @returns {string | null}
 */
export function coverageDataAsJson(code, parse) {
    const literal = findCoverageData(parse(code));
    if (!literal) return null;
    let value;
    try {
        value = literalValue(literal);
    } catch {
        return null;
    }
    const replacement = `JSON.parse(${JSON.stringify(JSON.stringify(value))})`;
    return code.slice(0, literal.start) + replacement + code.slice(literal.end);
}

/**
 * Wrap the istanbul plugin so every module it instruments carries its coverage data as one JSON string.
 * @param {import('vite').Plugin} plugin the `vite-plugin-istanbul` plugin
 * @returns {import('vite').Plugin}
 */
export function withCoverageDataAsJson(plugin) {
    const transform = /** @type {(...args: unknown[]) => unknown} */ (plugin.transform);
    let kept = 0;
    return {
        ...plugin,
        /** @this {any} */
        async transform(...args) {
            const result = /** @type {{code: string} | null | undefined} */ (await transform.apply(this, args));
            if (!result) return result;
            const code = coverageDataAsJson(result.code, (text) => this.parse(text));
            if (code === null) {
                if (result.code.includes('coverageData')) kept += 1;
                return {code: result.code, map: null};
            }
            return {code, map: null};
        },
        buildEnd() {
            if (kept > 0) this.warn(`${kept} instrumented module(s) kept their coverage data as an object literal`);
        },
    };
}
