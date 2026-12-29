/**
 * The colour contexts: the sets of colours that one screen shows at once, each read live from its source.
 *
 * One list for its two readers: `src/lib/theme/colourContexts.test.ts` judges it, and the designer's workbench
 * (`scripts/visual_review/workbench/build.mjs`) draws it as wheels and distance matrices, so the sheets the designer
 * looks at and the test never speak of two different sets. The rules of a context are in the test's own comment.
 *
 * The colours are read live, never copied: a role through the colour gate's own resolver on tokens.css, a category
 * without a role through `categoryColor`. A context enters with the lot that makes it true, so a new screen adds a line
 * to `CONTEXTS`, not a test; its Italian title goes in the workbench's `names.it.json`.
 *
 * @module __tests__/colourContexts
 */
import {CATEGORY_BUCKETS, CATEGORY_KEYS, categoryColor, COUNTRY_SEQUENCE} from '$lib/theme/chartCategories';
import {GEO_CHOROPLETH_SCALE, growthBrokerColor, SIGNAL_DEFAULT_PALETTE} from '$lib/theme/chartPalettes';
import {GROWTH_OPERATION_COLORS, GROWTH_SERIES} from '$lib/theme/chartTheme';
import {parseRgb, parseRgba, withHexAlpha} from '$lib/theme/colorAlpha';
import {over} from '$lib/theme/contrast';
import {themed} from '$lib/theme/themePair';

import {readTokens, resolveColour, toHex} from '../../scripts/theme/theme-roles.mjs';

/** The distance from which two colours are distinct (round 5, §2): under it a pair needs a name. */
export const DISTINCT = 10;

export const themeName = (dark: boolean): 'light' | 'dark' => (dark ? 'dark' : 'light');

const TOKENS = readTokens();

/** A role of tokens.css in a theme, as `#rrggbb`. */
const roleColour = (role: string, dark: boolean): string => toHex(resolveColour(TOKENS, `var(${role})`, themeName(dark)));

export type Member = readonly [name: string, colour: string];

/** A pair kept nearer than `DISTINCT`: the designer's or the developer's decision, with its reason. */
export interface NamedPair {
    theme: 'light' | 'dark';
    pair: readonly [string, string];
    /** ΔE00, one decimal. */
    measured: number;
    reason: string;
}

export interface Context {
    /** A short name that never changes: what the designer's workbench names the context by (`scripts/visual_review/workbench/`). */
    id: string;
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

const QUIET_LAND = 'the designer’s sheet 12, chosen by the developer on 28/12/2026: the land with no weight is one quiet background, its parts are not told apart by colour';
const PALEST_BLUE = 'the designer’s values (rounds 3 and 5): the palest blue is plain and the land is hatched, and pointing at a country shows its weight';

/** The near pairs of the world maps, with their ΔE00: the nearest first in each theme, as the workbench lists them. */
const WORLD_MAP_PAIRS = [
    ['light', 'map-hatch', 'map-border', 4.8, QUIET_LAND],
    ['light', 'map-empty', 'map-hatch', 5.0, QUIET_LAND],
    ['light', 'map-empty', 'palest blue', 6.2, PALEST_BLUE],
    ['light', 'map-hatch', 'palest blue', 9.6, PALEST_BLUE],
    ['light', 'map-empty', 'map-border', 9.8, QUIET_LAND],
    ['dark', 'map-hatch', 'map-border', 3.2, QUIET_LAND],
    ['dark', 'map-empty', 'map-hatch', 6.2, QUIET_LAND],
    ['dark', 'map-empty', 'map-border', 9.2, QUIET_LAND],
] as const;

export const CONTEXTS: readonly Context[] = [
    {
        id: 'asset-types',
        name: 'the asset types with the cash and the unclassified: the allocation pie, its history, the badges',
        size: 13,
        members: roles(...ASSET_TYPES, 'cat-liquidity', 'cat-unclassified'),
    },
    {
        // Violet is the stock's, blue the ETF's, indigo the fund's, amber the crypto's; the two hues no category has are
        // roles of their own, garnet and cocoa. The information and the warning colour kinds of the same forms.
        id: 'form-kinds',
        name: 'the colour families of the forms: the steps, the kinds and the providers a hue tells apart',
        size: 9,
        members: roles('cat-stock', 'cat-etf', 'cat-fund', 'kind-garnet', 'cat-crypto', 'kind-cocoa', 'cat-commodity', 'info', 'warning'),
    },
    {
        id: 'countries',
        name: 'the fourteen countries in their order: a country beside the three before and the three after',
        size: 14,
        reach: 3,
        members: (dark) => COUNTRY_SEQUENCE.map(({kind, key}, index) => [`country ${index + 1}`, categoryColor(kind, key, dark)]),
    },
    {
        id: 'sectors',
        name: 'the sectors with the cash and the unclassified: the sector pie, its history, the profile of an asset',
        size: 16,
        members: (dark) => [...CATEGORY_KEYS.sector, ...CATEGORY_BUCKETS].map((key) => [key, categoryColor('sector', key, dark)]),
    },
    {
        // Open is the success's, partly closed the warning's, closed the warm grey of «Other», distributed the stock's,
        // in transit the information's (GR-D5); incomplete the danger's, as its badge.
        id: 'lots',
        name: 'the table of the lots: the six states, LONG and SHORT',
        size: 8,
        members: roles('success', 'warning', 'cat-other', 'cat-stock', 'info', 'danger', 'side-long', 'side-short'),
    },
    {
        id: 'gain-success',
        name: 'the gain and the success: a figure that grew and an operation that went well are two greens',
        size: 2,
        members: roles('gain', 'success'),
    },
    {
        id: 'price-signals',
        name: 'the price line with the first six signals: the usual chart',
        size: 7,
        members: (dark) => [price(dark), ...signals(6, dark)],
    },
    {
        id: 'signals',
        name: 'the twenty signals in their order, a signal beside the three before and the three after',
        size: 20,
        reach: 3,
        members: (dark) => signals(20, dark),
    },
    {
        // The «hold» type is not among them: it measured 9.8 and 3.7 from the total. From the ninth line on a colour is a shade.
        id: 'growth-pnl',
        name: 'the P&L of the Growth chart: the first eight broker lines and the total',
        size: 9,
        members: (dark) => [...Array.from({length: 8}, (_, index): Member => [`broker line ${index + 1}`, growthBrokerColor(index, dark)]), ...roles('series-nav')(dark)],
    },
    {
        // The colour of the cash would be 3.6 from the returns in light: a fill at 27 % brings two colours near (GR-D27).
        id: 'growth-value',
        name: 'the Value view of the Growth chart: the three stacked areas, as they show on the card',
        size: 3,
        members: (dark) => growth('bookAssetLike', 'cashContributed', 'cashGenerated')(dark).map(([name, colour]): Member => [name, areaOnCard(colour, dark)]),
    },
    {
        id: 'growth-income',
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
    {
        id: 'growth-operations',
        name: 'the marks of the operations on the Growth chart, on the line of the total',
        size: 7,
        members: (dark) => Object.entries(GROWTH_OPERATION_COLORS).map(([type, colour]): Member => [type.toLowerCase(), themed(colour, dark)]),
    },
    {
        // The land steps back on purpose, so its three colours are near one another; what matters is the palest blue, the
        // country with the least weight: in light it stays 6.2 from the land and 9.6 from its lines.
        id: 'world-map',
        name: 'the world maps: a country with no weight, its lines, the borders, and the palest blue of the scale',
        size: 4,
        members: (dark) => [...roles('map-empty', 'map-hatch', 'map-border')(dark), ['palest blue', themed(GEO_CHOROPLETH_SCALE, dark)[0]]],
        exceptions: WORLD_MAP_PAIRS.map(([theme, first, second, measured, reason]) => ({theme, pair: [first, second] as const, measured, reason})),
    },
];
