/**
 * The colour contexts — colours are judged where they meet, not all against all (the designer's round 5, §2 and §5 of
 * `colorimetria_e_regole.md`; plan `33_designerRound5`, lot GR-1a).
 *
 * A context is a set of colours that one screen shows at once: the slices of a pie, the badges of a form, the states of
 * a table. In each, two colours are at least CIEDE2000 10 apart in both themes, the distance from which the designer
 * calls them distinct; a pair she accepts nearer is an exception written by name, with its measure and its reason. One
 * matrix of the whole palette would be full of false alarms, since two colours of two charts never touch.
 *
 * A list used in order (the countries) is judged by its neighbours: each colour against the three before and the three
 * after, the ones it can lie beside.
 *
 * The colours are read live, never copied: a role through the colour gate's own resolver on tokens.css, a category
 * without a role through `categoryColor`. A context enters with the lot that makes it true, so a new screen adds a line
 * to `CONTEXTS`, not a test.
 *
 * One scale is judged here too, by what its middle means: «no correlation» leans toward neither end, so it is a grey.
 *
 * Node env: pure functions, tokens.css read as text.
 *
 * @module lib/theme/colourContexts.test
 */
import {describe, expect, it} from 'vitest';

import {readTokens, resolveColour, toHex} from '../../../scripts/theme/theme-roles.mjs';
import {deltaE00, oklchOf} from '$test/colorDistance';

import {CATEGORY_BUCKETS, CATEGORY_KEYS, categoryColor, COUNTRY_SEQUENCE} from './chartCategories';
import {CORRELATION_SCALE, growthBrokerColor, SIGNAL_DEFAULT_PALETTE} from './chartPalettes';
import {GROWTH_SERIES} from './chartTheme';
import {parseRgb, parseRgba, withHexAlpha} from './colorAlpha';
import {over} from './contrast';
import {themed} from './themePair';

/** The distance from which two colours are distinct (round 5, §2): under it a pair needs a name. */
const DISTINCT = 10;
/** How much an exception may measure under its record, which is rounded to one decimal. */
const TOLERANCE = 0.05;

const THEMES = [false, true] as const;
const themeName = (dark: boolean): 'light' | 'dark' => (dark ? 'dark' : 'light');

const TOKENS = readTokens();

/** A role of tokens.css in a theme, as `#rrggbb`. */
const roleColour = (role: string, dark: boolean): string => toHex(resolveColour(TOKENS, `var(${role})`, themeName(dark)));

type Member = readonly [name: string, colour: string];

/** A pair kept nearer than `DISTINCT`: the designer's or the developer's decision, with its reason. */
interface NamedPair {
    theme: 'light' | 'dark';
    pair: readonly [string, string];
    /** ΔE00, one decimal. */
    measured: number;
    reason: string;
}

interface Context {
    name: string;
    /** What the context holds at least: an empty or shortened list must not pass. */
    size: number;
    members: (dark: boolean) => Member[];
    /** How many places apart two members still meet, for a list used in order; every pair meets where it is absent. */
    reach?: number;
    exceptions?: readonly NamedPair[];
}

/** Members read from roles, each named by its role without the prefix: `cat-stock`. */
const roles =
    (...names: string[]) =>
    (dark: boolean): Member[] =>
        names.map((name) => [name, roleColour(`--lf-${name}`, dark)]);

/** Series of the Growth chart, each named by its key: the pairs of `chartTheme.ts`, which stand on roles. */
const growth =
    (...keys: Array<keyof typeof GROWTH_SERIES>) =>
    (dark: boolean): Member[] =>
        keys.map((key) => [key, themed(GROWTH_SERIES[key], dark)]);

/** `colour` as an area of the Growth chart shows it: at 27 % (`44`, as `growthChartSeries.ts` writes it) on the card. */
function areaOnCard(colour: string, dark: boolean): string {
    const area = parseRgba(withHexAlpha(colour, '44'));
    const card = parseRgb(roleColour('--lf-surface-card', dark));
    if (!area || !card) throw new Error(`not a colour: ${colour}`);
    const {r, g, b} = over(area, card);
    return `#${[r, g, b].map((channel) => Math.round(channel).toString(16).padStart(2, '0')).join('')}`;
}

/** The eleven families of asset types. */
const ASSET_TYPES = ['cat-stock', 'cat-etf', 'cat-bond', 'cat-crypto', 'cat-fund', 'cat-hold', 'cat-crowdfund', 'cat-commodity', 'cat-real-estate', 'cat-index', 'cat-other'];

/** The signals' lines at `count` positions of their list, and the price line they are drawn beside (`--lf-series-nav`, D14). */
const signals = (count: number, dark: boolean): Member[] =>
    themed(SIGNAL_DEFAULT_PALETTE, dark)
        .slice(0, count)
        .map((colour, index) => [`signal ${index + 1}`, colour]);
const price = (dark: boolean): Member => ['price', roleColour('--lf-series-nav', dark)];

const CONTEXTS: readonly Context[] = [
    {
        name: 'the asset types with the cash and the unclassified: the allocation pie, its history, the badges',
        size: 13,
        members: roles(...ASSET_TYPES, 'cat-liquidity', 'cat-unclassified'),
    },
    {
        // Violet is the stock's, blue the ETF's, indigo the fund's, amber the crypto's; the two hues no category has are
        // roles of their own, garnet and cocoa. The information and the warning colour kinds of the same forms.
        name: 'the colour families of the forms: the steps, the kinds and the providers a hue tells apart',
        size: 9,
        members: roles('cat-stock', 'cat-etf', 'cat-fund', 'kind-garnet', 'cat-crypto', 'kind-cocoa', 'cat-commodity', 'info', 'warning'),
    },
    {
        name: 'the fourteen countries in their order: a country beside the three before and the three after',
        size: 14,
        reach: 3,
        members: (dark) => COUNTRY_SEQUENCE.map(({kind, key}, index) => [`country ${index + 1}`, categoryColor(kind, key, dark)]),
    },
    {
        name: 'the sectors with the cash and the unclassified: the sector pie, its history, the profile of an asset',
        size: 16,
        members: (dark) => [...CATEGORY_KEYS.sector, ...CATEGORY_BUCKETS].map((key) => [key, categoryColor('sector', key, dark)]),
    },
    {
        // Open is the success's, partly closed the warning's, closed the warm grey of «Other», distributed the stock's,
        // in transit the information's (GR-D5); incomplete the danger's, as its badge.
        name: 'the table of the lots: the six states, LONG and SHORT',
        size: 8,
        members: roles('success', 'warning', 'cat-other', 'cat-stock', 'info', 'danger', 'side-long', 'side-short'),
    },
    {
        name: 'the gain and the success: a figure that grew and an operation that went well are two greens',
        size: 2,
        members: roles('gain', 'success'),
    },
    {
        name: 'the price line with the first six signals: the usual chart',
        size: 7,
        members: (dark) => [price(dark), ...signals(6, dark)],
    },
    {
        name: 'the twenty signals in their order, a signal beside the three before and the three after',
        size: 20,
        reach: 3,
        members: (dark) => signals(20, dark),
    },
    {
        // The «hold» type is not among them: it measured 9.8 and 3.7 from the total. From the ninth line on a colour is a shade.
        name: 'the P&L of the Growth chart: the first eight broker lines and the total',
        size: 9,
        members: (dark) => [...Array.from({length: 8}, (_, index): Member => [`broker line ${index + 1}`, growthBrokerColor(index, dark)]), ...roles('series-nav')(dark)],
    },
    {
        // The colour of the cash would be 3.6 from the returns in light: a fill at 27 % brings two colours near (GR-D27).
        name: 'the Value view of the Growth chart: the three stacked areas, as they show on the card',
        size: 3,
        members: (dark) => growth('bookAssetLike', 'cashContributed', 'cashGenerated')(dark).map(([name, colour]): Member => [name, areaOnCard(colour, dark)]),
    },
    {
        name: 'the Income view of the Growth chart: the events, the costs, the deposits and the purchases',
        size: 7,
        members: growth('dividend', 'interest', 'reward', 'costs', 'deposit', 'bookAssetLike', 'cashGenerated'),
        exceptions: (['light', 'dark'] as const).map((theme) => ({
            theme,
            pair: ['dividend', 'bookAssetLike'] as const,
            measured: theme === 'dark' ? 8.7 : 8.5,
            reason: 'two approved values (GR-D28): they stand in different columns, always in the same order, and the legend and the tooltip name them',
        })),
    },
];

interface Findings {
    /** How many pairs were measured. */
    pairs: number;
    /** Pairs under `DISTINCT` that no exception names. */
    near: string[];
    /** Exceptions whose pair moved nearer than its record. */
    nearer: string[];
    /** Exceptions with nothing to except: the pair is distinct, or a member is gone. */
    stale: string[];
}

const pairId = (first: string, second: string): string => [first, second].sort().join(' · ');

/** Every pair of `members` that meets, measured against `DISTINCT` and the exceptions of the theme. */
function judge(members: readonly Member[], reach: number, exceptions: readonly NamedPair[]): Findings {
    const named = new Map(exceptions.map((entry) => [pairId(...entry.pair), entry]));
    const used = new Set<string>();
    const findings: Findings = {pairs: 0, near: [], nearer: [], stale: []};
    members.forEach(([first, firstColour], index) => {
        for (const [second, secondColour] of members.slice(index + 1, index + 1 + reach)) {
            findings.pairs += 1;
            const distance = deltaE00(firstColour, secondColour);
            if (distance >= DISTINCT) continue;
            const id = pairId(first, second);
            const entry = named.get(id);
            const shown = `${first} ${firstColour} · ${second} ${secondColour}: ΔE00 ${distance.toFixed(2)}`;
            if (!entry) findings.near.push(shown);
            else {
                used.add(id);
                if (distance < entry.measured - TOLERANCE) findings.nearer.push(`${shown}, recorded ${entry.measured}`);
            }
        }
    });
    findings.stale = [...named.keys()].filter((id) => !used.has(id));
    return findings;
}

describe('colour contexts — two colours that meet are at least ΔE00 10 apart, in both themes (round 5)', () => {
    describe.each(CONTEXTS)('$name', ({size, members, reach = Number.POSITIVE_INFINITY, exceptions = []}) => {
        it.each(THEMES.map((dark) => [themeName(dark), dark] as const))('%s', (theme, dark) => {
            const read = members(dark);
            expect(read, 'barrier: the context holds all its colours').toHaveLength(size);
            expect(new Set(read.map(([name]) => name)).size, 'barrier: each member once').toBe(size);

            const findings = judge(
                read,
                reach,
                exceptions.filter((entry) => entry.theme === theme),
            );
            expect(findings.pairs, 'barrier: pairs were measured').toBeGreaterThanOrEqual(size - 1);
            expect(findings.near, 'these colours meet on one screen and are too near to be told apart: change a value, with the designer, or name the pair as her exception').toEqual([]);
            expect(findings.nearer, 'a named pair is nearer than recorded: a value moved').toEqual([]);
            expect(findings.stale, 'these exceptions except nothing any more: remove them').toEqual([]);
        });
    });

    it('every exception says why, with a measure under the limit', () => {
        const entries = CONTEXTS.flatMap(({exceptions = []}) => exceptions);
        expect(entries.filter(({measured, reason}) => measured >= DISTINCT || reason.trim().length < 20).map(({pair}) => pair.join(' · '))).toEqual([]);
    });
});

describe('the correlation scale — its middle says «neither», so it is a neutral (round 5)', () => {
    /** The most OKLCH chroma a grey of the drawings has: the grey-blue that round 5 replaced had 0.033 and 0.036. */
    const NEUTRAL_CHROMA = 0.025;

    it.each(THEMES.map((dark) => [themeName(dark), dark] as const))('%s', (_theme, dark) => {
        const chroma = themed(CORRELATION_SCALE, dark).map((stop) => oklchOf(stop).C);
        expect(chroma, 'barrier: an end, the middle, an end').toHaveLength(3);
        expect(Math.min(chroma[0], chroma[2]), 'barrier: the two ends are colours, far over the limit').toBeGreaterThan(4 * NEUTRAL_CHROMA);
        expect(chroma[1], 'the middle has a hue of its own: it reads as a weak correlation').toBeLessThanOrEqual(NEUTRAL_CHROMA);
    });
});

describe('the judge — proven on greys before it judges a palette (positive control)', () => {
    const GREYS: readonly Member[] = [
        ['a', '#777777'],
        ['b', '#8a8a8a'],
        ['c', '#ffffff'],
        ['d', '#7a7a7a'],
    ];

    it('names the pairs too near, and none that is distinct', () => {
        const findings = judge(GREYS, Number.POSITIVE_INFINITY, []);
        expect(findings.pairs, 'four members, six pairs').toBe(6);
        expect(findings.near.map((line) => line.split(':')[0])).toEqual(['a #777777 · b #8a8a8a', 'a #777777 · d #7a7a7a', 'b #8a8a8a · d #7a7a7a']);
    });

    it('with a reach, measures only the members that can lie side by side', () => {
        const findings = judge(GREYS, 1, []);
        expect(findings.pairs, 'four members in a row, three neighbours').toBe(3);
        expect(
            findings.near.map((line) => line.split(':')[0]),
            'a and d are three places apart: they never meet',
        ).toEqual(['a #777777 · b #8a8a8a']);
    });

    it('lets a named pair through at its record, and reports it nearer, or named for nothing', () => {
        const measured = Math.round(deltaE00('#777777', '#8a8a8a') * 10) / 10;
        expect(measured, 'premise: a and b are under the limit').toBeLessThan(DISTINCT);
        const reason = 'synthetic greys, for the control';
        const pair = (entry: Partial<NamedPair>): NamedPair => ({theme: 'light', pair: ['b', 'a'], measured, reason, ...entry});
        const two = GREYS.slice(0, 2);

        expect(judge(two, 1, [pair({})])).toEqual({pairs: 1, near: [], nearer: [], stale: []});
        expect(judge(two, 1, [pair({measured: measured + 1})]).nearer).toHaveLength(1);
        expect(judge(two, 1, [pair({}), pair({pair: ['a', 'z']}), pair({pair: ['c', 'a']})]).stale).toEqual(['a · z', 'a · c']);
    });
});
