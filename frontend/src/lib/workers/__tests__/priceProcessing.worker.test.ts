import {existsSync, readFileSync, statSync} from 'node:fs';
import {dirname, join, relative} from 'node:path';
import {fileURLToPath} from 'node:url';
import {describe, expect, it} from 'vitest';
import type {z} from 'zod';

import {schemas} from '$lib/api/generated';
import {processPriceRequest} from '../priceProcessing.worker';
import {priceQueryResultSchema} from '../priceQuerySchema';

describe('price processing worker signal preservation', () => {
    it('preserves validated signal results when prices are omitted', () => {
        const response = processPriceRequest({
            items: [
                {
                    asset_id: 42,
                    signals: [
                        {
                            instance_id: 'ema-1',
                            signal_code: 'EMA',
                            status: 'unavailable',
                        },
                    ],
                },
            ],
        });

        expect(response.invalidItemErrors).toEqual([]);
        expect(response.results).toMatchObject([
            {
                assetId: 42,
                mappedPoints: [],
                signals: [
                    {
                        instance_id: 'ema-1',
                        signal_code: 'EMA',
                        status: 'unavailable',
                    },
                ],
            },
        ]);
    });

    it('surfaces invalid signal payloads instead of dropping them', () => {
        const response = processPriceRequest({
            items: [
                {
                    asset_id: 42,
                    signals: [
                        {
                            instance_id: 'ema-1',
                            signal_code: 'EMA',
                            status: 'not-a-status',
                        },
                    ],
                },
            ],
        });

        expect(response.results).toEqual([]);
        expect(response.invalidItemErrors).toHaveLength(1);
    });
});

/** A price point as the backend writes it (`FAPricePoint`): a stored row has no `backward_fill_info`. */
const point = (date: string, close: string, backFill?: {daysBack: number; rowDate: string}) => ({date, close, ...(backFill === undefined ? {} : {backward_fill_info: {days_back: backFill.daysBack, actual_rate_date: backFill.rowDate}})});

describe('price processing worker: the position, the step and the base of a sampled item (Z-29b)', () => {
    it('says the position of each result in the request, whatever an invalid item before it', () => {
        const response = processPriceRequest({
            items: [
                {asset_id: 7, prices: [point('2026-01-05', '1')]},
                {asset_id: 8, signals: [{instance_id: 'ema-1', signal_code: 'EMA', status: 'not-a-status'}]},
                {asset_id: 7, prices: [point('2026-01-05', '2')]},
            ],
        });

        expect(response.results.map((result) => [result.requestIndex, result.assetId])).toEqual([
            [0, 7],
            [2, 7],
        ]);
    });

    it('carries the step of the item: daily when the backend does not say it', () => {
        const response = processPriceRequest({
            items: [
                {asset_id: 1, prices: [point('2026-01-05', '1')]},
                {asset_id: 2, resolution: 'weekly', prices: [point('2026-01-11', '5')], sample_bounds: {first: point('2026-01-05', '4'), last: point('2026-01-11', '5')}},
            ],
        });

        expect(response.results.map((result) => result.resolution)).toEqual(['daily', 'weekly']);
    });

    it('reads the base from sample_bounds.first, the fill’s point on its first day, not from the first bucket’s point', () => {
        const response = processPriceRequest({
            items: [
                {
                    asset_id: 2,
                    resolution: 'weekly',
                    prices: [point('2026-01-11', '5'), point('2026-01-18', '6')],
                    sample_bounds: {first: point('2026-01-07', '4', {daysBack: 2, rowDate: '2026-01-05'}), last: point('2026-01-18', '6')},
                },
            ],
        });

        const [result] = response.results;
        expect(result.derived.base).toEqual({date: '2026-01-07', value: 4});
        expect(result.derived.chartData.map((p) => p.value)).toEqual([5, 6]);
        expect(result.derived.lastPrice).toBe(6);
    });
});

describe('price processing worker: a missing required field is refused, as with the generated schema (FS-A6)', () => {
    it.each([
        ['the asset id', {prices: [point('2026-01-05', '1')]}],
        ["a price's close", {asset_id: 1, prices: [{date: '2026-01-05'}]}],
        ["a signal's instance id", {asset_id: 1, signals: [{signal_code: 'EMA', status: 'ok'}]}],
        ["an event's id", {asset_id: 1, events: [{date: '2026-01-05', type: 'DIVIDEND', value: {code: 'EUR', amount: '1'}, is_auto: false}]}],
        ["a sample bound's last point", {asset_id: 1, sample_bounds: {first: point('2026-01-05', '1')}}],
    ])('refuses an item without %s', (_label, item) => {
        const response = processPriceRequest({items: [item]});

        expect(response.results).toEqual([]);
        expect(response.invalidItemErrors).toHaveLength(1);
    });
});

describe('the worker stays clear of the generated client (FS-A6)', () => {
    const SRC = fileURLToPath(new URL('../../../', import.meta.url));
    /** What a module loads with itself: `import … from`, `export … from` and `import '…'`; never `import type` / `export type`, nor `import()`. */
    const staticImports = (text: string): string[] => [...text.matchAll(/^[ \t]*(?:import|export)\s+(?!type\s)(?:[^;'"]*?\sfrom\s+|(?=['"]))['"]([^'"]+)['"]/gm)].map((match) => match[1]);
    /** The file of a `$lib/` or relative specifier; `null` for a package. */
    function resolveModule(specifier: string, from: string): string | null {
        const base = specifier.startsWith('$lib/') ? join(SRC, 'lib', specifier.slice('$lib/'.length)) : specifier.startsWith('.') ? join(dirname(from), specifier) : null;
        if (base === null) return null;
        const file = [base, `${base}.ts`, join(base, 'index.ts')].find((candidate) => existsSync(candidate) && statSync(candidate).isFile());
        if (!file) throw new Error(`cannot resolve ${specifier} from ${from}`);
        return file;
    }

    it('reaches no module of api/ through any chain of its imports, `import type` apart', () => {
        const reached = [join(SRC, 'lib/workers/priceProcessing.worker.ts')];
        for (const file of reached) {
            for (const specifier of staticImports(readFileSync(file, 'utf8'))) {
                const target = resolveModule(specifier, file);
                if (target !== null && !reached.includes(target)) reached.push(target);
            }
        }
        const names = reached.map((file) => relative(SRC, file));

        expect(names, 'the walk followed the worker into its own modules').toEqual(expect.arrayContaining(['lib/workers/priceQuerySchema.ts', 'lib/features/assets/assetPriceDerived.ts']));
        expect(names.filter((name) => name.startsWith('lib/api/'))).toEqual([]);
    });
});

/**
 * What a Zod schema accepts and returns, as plain data: kinds, checks, keys, enum values, defaults and how unknown keys
 * are treated. Descriptions are left out, since they change nothing. A kind it does not know fails, so that a new one is
 * added here before it can pass unread.
 */
function shape(schema: z.ZodTypeAny): unknown {
    const def = schema._def;
    const kind: string = def.typeName;
    switch (kind) {
        case 'ZodObject':
            return {kind, unknownKeys: def.unknownKeys, catchall: shape(def.catchall), keys: Object.fromEntries(Object.entries(def.shape() as Record<string, z.ZodTypeAny>).map(([key, value]) => [key, shape(value)]))};
        case 'ZodArray':
            return {kind, item: shape(def.type), min: def.minLength?.value ?? null, max: def.maxLength?.value ?? null, exact: def.exactLength?.value ?? null};
        case 'ZodString':
        case 'ZodNumber':
            return {kind, coerce: def.coerce, checks: def.checks.map(({message: _message, regex, ...check}: {message?: string; regex?: RegExp}) => ({...check, regex: regex?.source ?? null}))};
        case 'ZodBoolean':
            return {kind, coerce: def.coerce};
        case 'ZodNull':
        case 'ZodUnknown':
        case 'ZodNever':
            return {kind};
        case 'ZodLiteral':
            return {kind, value: def.value};
        case 'ZodEnum':
            return {kind, values: def.values};
        case 'ZodOptional':
        case 'ZodNullable':
            return {kind, inner: shape(def.innerType)};
        case 'ZodDefault':
            return {kind, inner: shape(def.innerType), value: def.defaultValue()};
        case 'ZodUnion':
            return {kind, options: def.options.map(shape)};
        case 'ZodDiscriminatedUnion':
            return {kind, by: def.discriminator, options: def.options.map(shape)};
        case 'ZodRecord':
            return {kind, key: shape(def.keyType), value: shape(def.valueType)};
        default:
            throw new Error(`unknown schema kind ${kind}: teach shape() to read it`);
    }
}

describe("the worker's schema is the generated one (FS-A6)", () => {
    it('has the same kinds, checks, keys, defaults and unknown-key behaviour as schemas.FAPriceQueryResult', () => {
        expect(shape(priceQueryResultSchema), 'run ./dev.py api sync: it rewrites workers/priceQuerySchema.ts (scripts/price-query-schema.mjs)').toEqual(shape(schemas.FAPriceQueryResult));
    });
});
