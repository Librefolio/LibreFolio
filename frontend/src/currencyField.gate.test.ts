/**
 * @vitest-environment node
 *
 * Currency and country fields — a gate over the source, not a test of behaviour (87 FIX-1, testlist of 02/12/2026, 4.5;
 * the countries since 87 FIX-1b).
 *
 * A field that asks for a currency is the app's `CurrencySearchSelect`: searchable by code, name, symbol and country,
 * with the flags, the non-ISO warning and the session's shared list. The asset profile's «capitalisation» drew a
 * plain `SimpleSelect` of every currency instead, which cannot be filtered: 180 entries to scroll.
 *
 * The rules, read on the Svelte compiler's own AST (a comment or a string is not a hit):
 * 1. no native `<select>`, `SimpleSelect` or `SearchSelect` whose source speaks of a currency, outside
 *    `CurrencySearchSelect.svelte` itself (it is built on `SearchSelect`);
 * 2. no component or module builds its own list of the currencies: `getAllCurrencies` is read only by
 *    `CurrencySearchSelect.svelte` and by the stores (`lib/stores/`), which hold no field;
 * 3. no DataTable `editable-select` cell whose object speaks of a currency: a currency cell is `editable-amount` or a
 *    `custom` cell with `CurrencySearchSelect`, both searchable;
 * 4. a form drawn from a plugin's schema that draws a `select` field with `SimpleSelect` first asks `currencyChoice`
 *    (`lib/components/ui/select/currencyChoice.ts`): a `select` whose options are currencies (CoinGecko's 45) is
 *    `CurrencySearchSelect` restricted to them. The signals' parameter controls are exempt (`NO_CURRENCY_PARAMS`).
 *
 *
 * A field that asks for a country is, in the same way, the app's `CountrySearchSelect` (searchable by ISO3, ISO2 and
 * name, with the flags): the profile's «Domicile» and «Issuer's country» drew a `SimpleSelect` of ~250 countries.
 * Rules 1 and 3 hold for the countries too (outside `CountrySearchSelect.svelte`), and rule 2 in its country form: no
 * component builds the options of every country (`getAllCountries().map(…)`); a lookup by name or code
 * (`DistributionEditor`'s import) is not a field and stays allowed.
 *
 * Not covered: a free-text `<input>` typed as a currency (no source sign tells it apart from any other text), and the
 * wording of a variable that hides the currency (`codes`). The component tests of the cells cover the profile.
 */
import {describe, expect, it} from 'vitest';
import {readdirSync, readFileSync, statSync} from 'node:fs';
import {join, relative, sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parse} from 'svelte/compiler';

const SRC = fileURLToPath(new URL('./', import.meta.url));
const THE_COMPONENT = ['lib', 'components', 'ui', 'select', 'CurrencySearchSelect.svelte'].join(sep);
const THE_COUNTRY_COMPONENT = ['lib', 'components', 'ui', 'select', 'CountrySearchSelect.svelte'].join(sep);
const STORES = ['lib', 'stores', ''].join(sep);

/** «currency», «currencies», «displayCurrency», «base_currency»; never «occurrence». */
const SPEAKS_OF_CURRENCY = /(?<![a-z])currenc|[a-z0-9]Currenc/;
/** «country», «countries», «countryOptions», «issuer_country», «getAllCountries». */
const SPEAKS_OF_COUNTRY = /(?<![a-z])countr|[a-z0-9]Countr/;
const SELECTS = new Set(['SimpleSelect', 'SearchSelect']);
/** Schema forms whose `select` can never be a currency: a signal's parameters are periods, modes and thresholds, and no
 *  signal plugin declares a currency one. A signal that does needs `currencyChoice` here too. */
const NO_CURRENCY_PARAMS = new Set(
    [
        ['lib', 'features', 'signals', 'components', 'SignalParamControl.svelte'],
        ['lib', 'features', 'signals', 'components', 'ChartSignalsSection.svelte'],
    ].map((parts) => parts.join(sep)),
);

type Node = Record<string, unknown> & {type: string; start?: number; end?: number};

function isNode(value: unknown): value is Node {
    return value !== null && typeof value === 'object' && typeof (value as {type?: unknown}).type === 'string';
}

function* nodes(root: unknown, seen: WeakSet<object> = new WeakSet()): Generator<Node> {
    if (root === null || typeof root !== 'object' || seen.has(root)) return;
    seen.add(root);
    if (isNode(root)) yield root;
    for (const child of Array.isArray(root) ? root : Object.values(root)) yield* nodes(child, seen);
}

const lineOf = (source: string, index: number) => source.slice(0, index).split('\n').length;

/** The attributes that say what a select asks for: its value, its name, its placeholder, and its options when they are a
 *  named list (`options={currencyOptions}`); a list built in place (`.map(…)`) is read by what it is built from. */
const ASKING = new Set(['value', 'options', 'ariaLabel', 'placeholder', 'testId']);

function askedFor(source: string, element: Node): string {
    const parts: string[] = [];
    for (const attribute of (element.attributes as Node[]) ?? []) {
        if ((attribute.type !== 'Attribute' && attribute.type !== 'BindDirective') || !ASKING.has(attribute.name as string)) continue;
        const value = attribute.type === 'BindDirective' ? attribute.expression : Array.isArray(attribute.value) ? attribute.value[0] : attribute.value;
        const expression = isNode(value) && value.type === 'ExpressionTag' ? value.expression : value;
        if (!isNode(expression) || expression.start === undefined || expression.end === undefined) continue;
        if (attribute.name === 'options' && expression.type === 'CallExpression') {
            // `list.map(…)`: what the list is built from, never the function that draws its entries.
            const callee = expression.callee as Node;
            const object = isNode(callee) && callee.type === 'MemberExpression' ? (callee.object as Node) : null;
            if (object?.start !== undefined && object.end !== undefined) parts.push(source.slice(object.start, object.end));
            continue;
        }
        parts.push(source.slice(expression.start, expression.end));
    }
    return parts.join(' ');
}

/** Rule 1: the lines of the plain selects, native or not, that speak of a currency (or of what `speaks` names). */
export function plainSelectLines(source: string, speaks: RegExp = SPEAKS_OF_CURRENCY): number[] {
    const lines: number[] = [];
    for (const node of nodes(parse(source, {modern: true}))) {
        if (node.start === undefined || node.end === undefined) continue;
        // A native select: the whole element, its `<option>`s included. A component: what it asks for, never what it
        // draws or does (an asset picker shows an asset's currency, an order-kind select may read `rule.currency` in its
        // callback, an FX-pair list shows the flags of the pair's currencies: none asks for a currency).
        let text = '';
        if (node.type === 'RegularElement' && node.name === 'select') text = source.slice(node.start, node.end);
        else if (node.type === 'Component' && SELECTS.has(node.name as string)) text = askedFor(source, node);
        if (speaks.test(text)) lines.push(lineOf(source, node.start));
    }
    return lines;
}

/** Rule 2: the lines that read the whole list of the currencies. */
export function currencyListLines(source: string): number[] {
    const lines: number[] = [];
    for (const match of source.matchAll(/\bgetAllCurrencies\b/g)) lines.push(lineOf(source, match.index));
    return lines;
}

/** The object literal around `index`: from its unmatched `{` to the matching `}` (strings are not parsed: a cell is short). */
function enclosingObject(source: string, index: number): string {
    let depth = 0;
    let open = index;
    for (; open >= 0; open -= 1) {
        if (source[open] === '}') depth += 1;
        else if (source[open] === '{') {
            if (depth === 0) break;
            depth -= 1;
        }
    }
    if (open < 0) return '';
    depth = 0;
    for (let close = open; close < source.length; close += 1) {
        if (source[close] === '{') depth += 1;
        else if (source[close] === '}' && (depth -= 1) === 0) return source.slice(open, close + 1);
    }
    return source.slice(open);
}

/** Rule 2, the countries: the lines that build the options of every country. */
export function countryListLines(source: string): number[] {
    const lines: number[] = [];
    for (const match of source.matchAll(/\bgetAllCountries\(\)\s*\.map\(/g)) lines.push(lineOf(source, match.index));
    return lines;
}

/** Rule 3: the lines of the `editable-select` cells that speak of a currency (or of what `speaks` names). */
export function selectCellLines(source: string, speaks: RegExp = SPEAKS_OF_CURRENCY): number[] {
    const lines: number[] = [];
    for (const match of source.matchAll(/type:\s*['"]editable-select['"]/g)) {
        if (speaks.test(enclosingObject(source, match.index))) lines.push(lineOf(source, match.index));
    }
    return lines;
}

/** Rule 4: a schema form that draws a `select` field with `SimpleSelect` without asking whether it is a currency. */
export function schemaSelectWithoutCurrencyChoice(source: string): boolean {
    return /\.type\s*===\s*['"]select['"]/.test(source) && /<SimpleSelect\b/.test(source) && !/\bcurrencyChoice\(/.test(source);
}

function sourceFiles(dir: string, acc: string[] = []): string[] {
    for (const entry of readdirSync(dir)) {
        const full = join(dir, entry);
        if (statSync(full).isDirectory()) {
            if (entry === 'node_modules' || entry === '__tests__' || entry === '__mocks__' || entry === 'generated') continue;
            sourceFiles(full, acc);
        } else if (/\.(svelte|ts)$/.test(entry) && !/\.(test|spec)\.ts$/.test(entry) && !entry.endsWith('.d.ts')) {
            acc.push(full);
        }
    }
    return acc;
}

describe('every currency and country field is its searchable select', () => {
    it('finds a plain select of currencies, and only that', () => {
        const simple = '<SimpleSelect value={code} options={currencyOptions} />';
        const native = '<div>\n<select bind:value={baseCurrency}>{#each list as c}<option>{c}</option>{/each}</select>\n</div>';
        expect(plainSelectLines(simple)).toEqual([1]);
        expect(plainSelectLines(native)).toEqual([2]);
        expect(plainSelectLines('<SimpleSelect value={occurrence} options={kinds} /><CurrencySearchSelect value={currency} />')).toEqual([]);
        expect(plainSelectLines('<!-- <SimpleSelect options={currencies} /> -->')).toEqual([]);
        const picker = '<SearchSelect value={id} {options}>{#snippet selectedItem(o)}<span>{o.data.currency}</span>{/snippet}</SearchSelect>';
        expect(plainSelectLines(picker), 'what a picker draws is not what it asks for').toEqual([]);
        const order = '<SimpleSelect value={rule.orderKind} options={orderKinds} onchange={(v) => step(v, rule.currency)} />';
        expect(plainSelectLines(order), 'what a select does with its choice is not what it asks for').toEqual([]);
        const pairs = '<SearchSelect value={slug} options={pairs().map((o) => ({label: getCurrencyInfo(o.base).flag_emoji}))} />';
        expect(plainSelectLines(pairs), 'how an entry is drawn is not what is asked').toEqual([]);
        expect(plainSelectLines('<SimpleSelect value={code} options={getAllCurrencies().map(toOption)} />')).toEqual([1]);
        expect(plainSelectLines('<SimpleSelect bind:value={baseCurrency} options={codes} />')).toEqual([1]);
    });

    it('finds a list of the currencies and a currency select cell', () => {
        expect(currencyListLines("import {getAllCurrencies} from 'x';\nconst o = getAllCurrencies().map(f);")).toEqual([1, 2]);
        expect(selectCellLines("const a = {type: 'editable-select', value: v, options: currencyOptions};")).toEqual([1]);
        expect(selectCellLines("const a = {type: 'editable-select', value: v, options: countryOptions, onchange: (c) => set({currency: x}).y};")).toEqual([1]);
        expect(selectCellLines("const a = {type: 'editable-select', value: v, options: countryOptions};\nconst b = {currency: 'EUR'};")).toEqual([]);
    });

    it('finds a schema form whose select of currencies would be a plain list', () => {
        expect(schemaSelectWithoutCurrencyChoice("{#if field.type === 'select'}<SimpleSelect options={field.options} />{/if}")).toBe(true);
        expect(schemaSelectWithoutCurrencyChoice("{#if field.type === 'select' && currencyChoice(field.key, field.options)}<CurrencySearchSelect />{:else}<SimpleSelect />{/if}")).toBe(false);
        expect(schemaSelectWithoutCurrencyChoice('<SimpleSelect options={kinds} />'), 'not a schema form').toBe(false);
    });

    it('finds a plain select of countries, a list of every country and a country select cell', () => {
        expect(plainSelectLines('<SimpleSelect value={row.input} options={countryOptions} />', SPEAKS_OF_COUNTRY)).toEqual([1]);
        expect(plainSelectLines('<CountrySearchSelect value={iso3} />', SPEAKS_OF_COUNTRY)).toEqual([]);
        expect(plainSelectLines('<SimpleSelect value={kind} options={kinds} />', SPEAKS_OF_COUNTRY)).toEqual([]);
        expect(countryListLines('const o = getAllCountries().map((c) => ({value: c.iso3}));')).toEqual([1]);
        expect(countryListLines('countries = getAllCountries();\nconst byName = countries.flatMap(f);'), 'a lookup is not a field').toEqual([]);
        expect(selectCellLines("const a = {type: 'editable-select', value: v, options: countryOptions};", SPEAKS_OF_COUNTRY)).toEqual([1]);
        expect(selectCellLines("const a = {type: 'editable-select', value: v, options: sectorOptions};", SPEAKS_OF_COUNTRY)).toEqual([]);
    });

    it('holds in every component and module under src/', () => {
        const hits: string[] = [];
        for (const file of sourceFiles(SRC)) {
            const path = relative(SRC, file);
            const source = readFileSync(file, 'utf8');
            if (file.endsWith('.svelte') && path !== THE_COMPONENT) {
                for (const line of plainSelectLines(source)) hits.push(`${path}:${line} a plain select of currencies`);
            }
            if (path !== THE_COMPONENT && !path.startsWith(STORES)) {
                for (const line of currencyListLines(source)) hits.push(`${path}:${line} builds its own list of the currencies`);
            }
            for (const line of selectCellLines(source)) hits.push(`${path}:${line} an editable-select cell of currencies`);
            if (file.endsWith('.svelte') && path !== THE_COUNTRY_COMPONENT) {
                for (const line of plainSelectLines(source, SPEAKS_OF_COUNTRY)) hits.push(`${path}:${line} a plain select of countries`);
            }
            for (const line of countryListLines(source)) hits.push(`${path}:${line} builds the options of every country`);
            for (const line of selectCellLines(source, SPEAKS_OF_COUNTRY)) hits.push(`${path}:${line} an editable-select cell of countries`);
            if (file.endsWith('.svelte') && !NO_CURRENCY_PARAMS.has(path) && schemaSelectWithoutCurrencyChoice(source)) {
                hits.push(`${path} draws a schema select without asking currencyChoice`);
            }
        }
        expect(hits, 'a currency field is ui/select/CurrencySearchSelect.svelte, a country field ui/select/CountrySearchSelect.svelte (searchable, with the flags)').toEqual([]);
        // It parses every component of the app: well over the default 5 s on a busy machine.
    }, 60_000);
});
