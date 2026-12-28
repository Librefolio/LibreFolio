/**
 * The fixed colour of every category the charts draw — asset types and sectors — and the three sequences for the
 * charts whose categories have no key of their own. The rules are of the designer's round 2 (GR1–GR5, D-T17) and round 3
 * (`designer-feedback/2026-10-17-round3-grafici`, §1); the values are those of her round 5 (26/12/2026, the journal's
 * `33_designerRound5`).
 *
 * - **GR1, a colour per key, never per rank.** A category keeps its colour between the pie («Ora») and the history, in
 *   every portfolio, broker and period: `ETF` is the same blue wherever it is drawn.
 * - **The full green is no category's (§1.1, rewritten in round 5).** It stays the brand's, a gain's and a success's, as
 *   red stays the losses' and the errors'. Three hues come near it, each at least CIEDE2000 10 from the gain and from the
 *   success: the teal of the cash and of the sixth country (9.5 from the success in dark, GR-D18), the olive of the
 *   bonds, of the utilities and of the eleventh country, the slate of the held asset in the light theme.
 * - **The values are the designer's, as she wrote them.** No two colours that meet are under CIEDE2000 10
 *   (`colourContexts.test.ts`); a pair she would keep nearer is named in the distinguishability test (§1.8).
 *
 * The contract with the Designer Lab (C1–C3):
 * - **C1, one read point.** Every chart reads a category colour through {@link categoryColor}: the pie, the history,
 *   their legends and tooltips. The shades of a family (GR4, `./chartShades`) are derived from the colour it returns,
 *   so they follow an edit of it.
 * - **C2, one literal per line.** Each value sits on a line of its own: the Lab exports an edit by file and line. The
 *   sequences name categories ({@link CategoryRef}), never colours: the tables are the only colours of the file.
 * - **The asset types, the cash and «Unknown» are roles (DV-11, 22/10/2026; «Unknown» since round 5).** Their colours are
 *   the roles `--lf-cat-*` of tokens.css, which the badges read too: one copy, no longer two held equal by a test.
 *   {@link CATEGORY_ROLES} names them; the Lab shows each as a view of its role and edits the role (L1), so an edit
 *   reaches the badges and the charts together. The sectors and the countries have no roles: they stay literals of this
 *   file.
 * - **C3, a hook in debug builds only.** {@link categoryColor} first asks the Lab for an edited colour; a release
 *   build drops that branch, and the app imports nothing of the Lab.
 *
 * Keys arrive as the backend writes them: asset types upper case (`ETF`, `CROWDFUND`…), sectors as `FinancialSector`
 * values (`"Health Care"`), each beside the engine's two buckets, `"Liquidity"` and `"Unknown"`. The lookup ignores
 * case, spaces and underscores ({@link lookupKey}, exported so the Designer Lab keys its edits the same way). A subtype
 * (`ETF_STOCK`) is resolved to its family by the caller, with `assetTypeFamily`: importing `$lib/utils/assetTypes` here
 * would drag the generated API client into every consumer.
 *
 * @module lib/theme/chartCategories
 */

import {familyShade, type ShadePoles} from './chartShades';
import {type ChartRole, chartRoles, pageRoles} from './roleColors';
import {themed, type ThemePair} from './themePair';

/** The kinds of category with a fixed colour. A country's key is its place in the order, `1` to `14`: it has no colour of its own. */
export type CategoryKind = 'type' | 'sector' | 'country';

/**
 * The asset-type families, in the designer's table order (§1.2), each on its role of tokens.css (`--lf-cat-*`, §1.9):
 * the badges and the charts read one colour (DV-11), and the Designer Lab edits it as that role. Subtypes take their
 * family's colour. The role is read through `pageRoles` (`./roleColors`) at each ask.
 */
const ASSET_TYPE_ROLES = {
    STOCK: '--lf-cat-stock', // purple
    ETF: '--lf-cat-etf', // deep blue
    BOND: '--lf-cat-bond', // olive
    CRYPTO: '--lf-cat-crypto', // gold
    FUND: '--lf-cat-fund', // indigo
    HOLD: '--lf-cat-hold', // slate
    CROWDFUND: '--lf-cat-crowdfund', // plum
    COMMODITY: '--lf-cat-commodity', // brick red
    REAL_ESTATE: '--lf-cat-real-estate', // brown
    INDEX: '--lf-cat-index', // magenta
    OTHER: '--lf-cat-other', // warm grey
} as const satisfies Readonly<Record<string, ChartRole>>;

/** The sectors, in the designer's table order (round 5, §5). */
const SECTOR_COLORS: Readonly<Record<string, ThemePair>> = {
    // slate
    Industrials: {
        light: '#4A5C6E',
        dark: '#92ACB8',
    },
    // cobalt blue
    Technology: {
        light: '#1D56B8',
        dark: '#669CF8',
    },
    // violet
    Financials: {
        light: '#6E3CB8',
        dark: '#BA88F0',
    },
    // orchid
    'Consumer Discretionary': {
        light: '#A63FA3',
        dark: '#E482DE',
    },
    // cerulean
    'Health Care': {
        light: '#127596',
        dark: '#4EBEE6',
    },
    // ochre
    'Real Estate': {
        light: '#A05518',
        dark: '#E09753',
    },
    // brick red
    'Basic Materials': {
        light: '#B53629',
        dark: '#EB7266',
    },
    // gold
    Energy: {
        light: '#8C6808',
        dark: '#E0C152',
    },
    // mauve
    'Consumer Staples': {
        light: '#7D4858',
        dark: '#BA7D90',
    },
    // indigo
    Telecommunication: {
        light: '#2C35A8',
        dark: '#8282F2',
    },
    // olive
    Utilities: {
        light: '#566622',
        dark: '#A9C260',
    },
    // raspberry
    'Corporate Bonds': {
        light: '#B52468',
        dark: '#EB6FA8',
    },
    // navy
    'Government Bonds': {
        light: '#20395E',
        dark: '#6186AD',
    },
    // warm grey: an amount that is there, grouped
    Other: {
        light: '#6A6559',
        dark: '#ABA392',
    },
};

/**
 * The countries of the geography history, by their place in the order (round 5, GR-D9): fourteen colours of their own,
 * no longer borrowed from the types and the sectors. Made to be used in order: a colour is told from the three before it
 * and the three after it. The keys are the places, so the object lists them in order.
 */
const COUNTRY_COLORS: Readonly<Record<string, ThemePair>> = {
    // cobalt blue
    '1': {
        light: '#1D56B8',
        dark: '#6DA0FA',
    },
    // gold
    '2': {
        light: '#8C6808',
        dark: '#E0C152',
    },
    // raspberry
    '3': {
        light: '#B52468',
        dark: '#EB6FA8',
    },
    // brick red
    '4': {
        light: '#B53629',
        dark: '#EB7266',
    },
    // indigo
    '5': {
        light: '#2C35A8',
        dark: '#8082ED',
    },
    // teal, the hue of the cash
    '6': {
        light: '#047F71',
        dark: '#56C3C2',
    },
    // warm grey
    '7': {
        light: '#6A6559',
        dark: '#ABA392',
    },
    // mauve
    '8': {
        light: '#7D4858',
        dark: '#BA7D90',
    },
    // violet
    '9': {
        light: '#6E3CB8',
        dark: '#B288EE',
    },
    // cerulean
    '10': {
        light: '#127596',
        dark: '#56BFE6',
    },
    // olive
    '11': {
        light: '#566622',
        dark: '#A9C260',
    },
    // ochre
    '12': {
        light: '#A05518',
        dark: '#E09753',
    },
    // orchid
    '13': {
        light: '#A63FA3',
        dark: '#DF84DD',
    },
    // slate
    '14': {
        light: '#4A5C6E',
        dark: '#7998A6',
    },
};

/** The cash (`Liquidity`), in every grouping: a teal (round 5). Its role. */
const LIQUIDITY_ROLE: ChartRole = '--lf-cat-liquidity';

/**
 * What has no category: the `Unknown` sector and asset type, the `Unknown` and `Other` country. A neutral that steps
 * back, never a hue (round 5, D11). Its role.
 */
const UNCLASSIFIED_ROLE: ChartRole = '--lf-cat-unclassified';

/** The keys of each table, in the designer's order, without the two buckets the engine adds. */
export const CATEGORY_KEYS: Readonly<Record<CategoryKind, readonly string[]>> = {
    type: Object.keys(ASSET_TYPE_ROLES),
    sector: Object.keys(SECTOR_COLORS),
    country: Object.keys(COUNTRY_COLORS),
};

/** The buckets the portfolio engine adds beside the types and the sectors: the cash, and what has no category. */
export const CATEGORY_BUCKETS: readonly string[] = ['Liquidity', 'Unknown'];

/** A category whose colour is a role of tokens.css, not a line of this file: the asset types and the two buckets (DV-11). */
export interface CategoryRole {
    /** `type:ETF`, `bucket:Liquidity`: the target the Designer Lab names the category by. */
    readonly target: string;
    readonly kind: 'type' | 'bucket';
    readonly key: string;
    /** The role the category is drawn in, the one the Designer Lab edits. */
    readonly role: ChartRole;
}

/** The categories drawn in a role, in the table's order, the buckets last: what the Designer Lab shows as views of the roles. */
export const CATEGORY_ROLES: readonly CategoryRole[] = [
    ...Object.entries(ASSET_TYPE_ROLES).map(([key, role]): CategoryRole => ({target: `type:${key}`, kind: 'type', key, role})),
    {target: 'bucket:Liquidity', kind: 'bucket', key: 'Liquidity', role: LIQUIDITY_ROLE},
    {target: 'bucket:Unknown', kind: 'bucket', key: 'Unknown', role: UNCLASSIFIED_ROLE},
];

/** A category of one of the tables, as a sequence lists it: its colour is read from the table, never copied. */
export interface CategoryRef {
    readonly kind: CategoryKind;
    readonly key: string;
}

/**
 * The first eight asset types of the designer's table, in its order (§1.5): the categories that have an order but no
 * key of their own — the owners of the semi-donut, the broker lines of the Growth chart. Read with
 * {@link sequenceColor}.
 */
export const CATEGORY_SEQUENCE: readonly CategoryRef[] = ['STOCK', 'ETF', 'BOND', 'CRYPTO', 'FUND', 'HOLD', 'CROWDFUND', 'COMMODITY'].map((key) => ({kind: 'type', key}));

/**
 * The lines drawn beside the net worth's, by order: the asset types in the designer's order without the «hold» one, which
 * measured ΔE00 9.8 (light) and 3.7 (dark) from `--lf-series-nav` (round 5, GR-D3). «Hold» keeps its colour as a type. The assets of a portfolio
 * take it too, by weight: an asset wears one colour in its line, in the allocation pie and in its history.
 */
export const LINE_SEQUENCE: readonly CategoryRef[] = ['STOCK', 'ETF', 'BOND', 'CRYPTO', 'FUND', 'CROWDFUND', 'COMMODITY', 'REAL_ESTATE'].map((key) => ({kind: 'type', key}));

/**
 * The countries of the geography history, by rank among the classified ones: the fourteen places of their own table, in
 * order (GR-D9). The unclassified countries keep their own colour ({@link isUnclassifiedCountry}). Read with
 * {@link countryColors}.
 */
export const COUNTRY_SEQUENCE: readonly CategoryRef[] = CATEGORY_KEYS.country.map((key) => ({kind: 'country', key}));

/** A key as the lookup compares it: case, spaces and underscores ignored (`Health Care`, `HEALTH_CARE`, `healthcare`). */
export function lookupKey(key: string): string {
    return key.replace(/[\s_]/g, '').toUpperCase();
}

/** Where a category's colour comes from: a pair of this file, or a role of tokens.css. */
type CategorySource = ThemePair | ChartRole;

function lookupTable(table: Readonly<Record<string, CategorySource>>): Map<string, CategorySource> {
    const entries: [string, CategorySource][] = [...Object.entries(table), ['Liquidity', LIQUIDITY_ROLE], ['Unknown', UNCLASSIFIED_ROLE]];
    return new Map(entries.map(([key, source]) => [lookupKey(key), source]));
}

const LOOKUP: Readonly<Record<CategoryKind, Map<string, CategorySource>>> = {
    type: lookupTable(ASSET_TYPE_ROLES),
    sector: lookupTable(SECTOR_COLORS),
    country: lookupTable(COUNTRY_COLORS),
};

/** The colour of a source in a theme: a role read now (`pageRoles`), or the member of a pair. */
function sourceColor(source: CategorySource, dark: boolean, scope?: Element | null): string {
    if (typeof source !== 'string') return themed(source, dark);
    return (scope ? chartRoles(dark, scope) : pageRoles(dark)).color(source);
}

/** What the Designer Lab may answer for a category, in a debug build (C3): an edited colour, or nothing. */
interface CategoryColorEditor {
    categoryColor?: (kind: CategoryKind, key: string, dark: boolean) => string | null | undefined;
}

/**
 * The colour of a category in the active theme: the one read point of the charts (C1).
 *
 * `type` takes an asset-type family (a subtype is resolved first, with `assetTypeFamily`), `sector` a sector, `country`
 * a place in the order of {@link COUNTRY_SEQUENCE}; all take the `Liquidity` and `Unknown` buckets. A key outside the
 * tables reads as unclassified: the enum gates keep that case out of the real data.
 *
 * `scope` is the chart's own element: a role (an asset type, a bucket) is read there, as `chartRoles` reads every role
 * of a chart, so a chart inside a forced `.light`/`.dark` subtree reads its own theme. Without it, the page's
 * (`pageRoles`): `<html>` when it shows the theme asked, the stand-ins otherwise.
 */
export function categoryColor(kind: CategoryKind, key: string, dark: boolean, scope?: Element | null): string {
    // `typeof` first: Vitest has no `define`, and the bare name would throw there. A release build turns the whole
    // condition into `false` and its minifier drops the branch (C3).
    if (typeof __LF_DESIGNER_LAB__ !== 'undefined' && __LF_DESIGNER_LAB__) {
        const edited = (globalThis as unknown as {__lfDesignerLab?: CategoryColorEditor}).__lfDesignerLab?.categoryColor?.(kind, key, dark);
        if (edited) return edited;
    }
    return sourceColor(LOOKUP[kind].get(lookupKey(key)) ?? UNCLASSIFIED_ROLE, dark, scope);
}

/**
 * The colour of the category ranked `rank` (0-based) in a sequence (GR5): the sequence in order, then the same sequence
 * one shade further at each round (`familyShade`), never a silent repeat. A sequence of 14 gives 98 distinct colours
 * before they cycle. Each colour is read through {@link categoryColor}, so it follows an edit of its table (C1).
 */
export function sequenceColor(sequence: readonly CategoryRef[], rank: number, dark: boolean, poles: ShadePoles, scope?: Element | null): string {
    const {kind, key} = sequence[rank % sequence.length];
    return familyShade(categoryColor(kind, key, dark, scope), Math.floor(rank / sequence.length), poles);
}

/**
 * Whether a category stands for missing data, the engine's `Unknown`: drawn hatched (`missingHatch`). Not `Other`, a
 * category of its own.
 */
export function isMissingCategory(key: string): boolean {
    return lookupKey(key) === 'UNKNOWN';
}

/** Whether a country key is the unclassified one of the geography: the engine's `Unknown`, or a provider's `Other`. */
export function isUnclassifiedCountry(key: string): boolean {
    const normalised = lookupKey(key);
    return normalised === 'UNKNOWN' || normalised === 'OTHER';
}

/**
 * The colours of countries drawn in the order `keys` gives (GR5, GR-D9): the n-th classified country takes
 * {@link COUNTRY_SEQUENCE} at rank n through {@link sequenceColor}, a shade of it past the fourteenth; the unclassified
 * ones (`Unknown`, `Other`) the Unknown colour, without taking a rank. A country has no colour of its own: the order
 * decides, so two charts that must agree are handed the same order (the geography history, the profile's bars).
 */
export function countryColors(keys: readonly string[], dark: boolean, poles: ShadePoles, scope?: Element | null): Map<string, string> {
    let rank = 0;
    return new Map(keys.map((key) => [key, isUnclassifiedCountry(key) ? categoryColor('sector', 'Unknown', dark, scope) : sequenceColor(COUNTRY_SEQUENCE, rank++, dark, poles, scope)]));
}
