/**
 * Palettes and colour scales of the charts that are not categories with a key — the one home for them.
 *
 * The categories with a fixed colour (asset types, sectors) and the sequences of the charts that colour by order (the
 * owners of the semi-donut, the countries of the geography history) live in `./chartCategories`. What stays here are
 * the lists still read as they are: the signals' default line colours (S9, after the 1.3 moves), and the designer's
 * round-3 scales (§1.6) — the world maps' and the correlation matrix's; and the broker lines of the Growth chart (GR5),
 * read through `categoryColor` at each draw.
 *
 * A pair is read with `themed(pair, dark)` (`./themePair`).
 *
 * @module lib/theme/chartPalettes
 */

import {categoryColor, LINE_SEQUENCE, sequenceColor} from './chartCategories';
import {shadePoles, type ShadePoles} from './chartShades';
import {chartRoles} from './roleColors';
import type {ThemePair} from './themePair';

/**
 * The twenty line colours of the chart signals, in the designer's order (round 5, GR-D8), a list per theme. A new signal
 * takes the first free position; a saved hex of either list is drawn with the value of the theme in use. Made to be told
 * apart from the three before and the three after and from the price line: use them in order. No greens.
 * Read them through `$lib/features/signals/signalColour`.
 */
export const SIGNAL_DEFAULT_PALETTE: ThemePair<string[]> = {
    light: ['#1A5BB8', '#B82D22', '#882EA8', '#946B08', '#B52468', '#3B2CA8', '#73462C', '#0D6F9E', '#7A456A', '#2B2678', '#A84E14', '#0A6C8A', '#8F1D3A', '#632482', '#7D6210', '#244CC4', '#9E3B2E', '#961E7E', '#9E5E0E', '#1A3B7A'],
    dark: ['#64A0F8', '#F07466', '#D27EEB', '#E6C65A', '#ED6FA8', '#8F85F2', '#C99372', '#4EC0E8', '#C491B5', '#7E7BE0', '#E89656', '#40C2DC', '#E06884', '#B67AD6', '#D6BC5C', '#789BF5', '#DC8274', '#E374CA', '#E8AA54', '#6B8DD6'],
};

/**
 * The position (from 0) a signal saved with one of the six colours proposed before round 5 now has (GR-D8): blue 1,
 * amber 4, violet 6, pink 5, cyan 8, lime 15, counting from 1. `null` for any other hex.
 */
export function legacySignalPosition(hex: string): number | null {
    const positions: Readonly<Record<string, number>> = {'#3b82f6': 0, '#f59e0b': 3, '#8b5cf6': 5, '#ec4899': 4, '#06b6d4': 7, '#84cc16': 14};
    return positions[hex.toLowerCase()] ?? null;
}

/**
 * World maps, from little weight to the most: six steps of blue, a scale per theme (round 3, §1.6), the same for the
 * Dashboard, the asset page and the PAC planner. The countries with no data: `GEO_MAP_COLORS.land` (`./chartTheme`).
 */
export const GEO_CHOROPLETH_SCALE: ThemePair<string[]> = {
    light: ['#E9EFF8', '#C8D7EF', '#A1BCE4', '#7798D0', '#4E72B3', '#2B477F'],
    dark: ['#202A3A', '#293B57', '#36527B', '#456BA2', '#5D85C2', '#82A8E2'],
};

/**
 * The correlation matrix, from −1 through 0 to +1: a red, a neutral grey (round 5), a cobalt (round 3, §1.6). Values of
 * its own, no longer the danger, panel and info roles; ECharts interpolates between them in sRGB.
 */
export const CORRELATION_SCALE: ThemePair<readonly [string, string, string]> = {
    light: ['#C43D4D', '#85918B', '#2459B8'],
    dark: ['#FF8995', '#62716B', '#82ACF8'],
};

/**
 * The value in a correlation cell: whichever of pure black and pure white reads best on it (§1.6). At least 4.5:1 on the
 * whole scale, in both themes (4.58:1 at worst, near r = −0.58 in light and −0.15 in dark).
 */
export const CORRELATION_CELL_TEXT: readonly [string, string] = ['#000000', '#FFFFFF'];

/**
 * The colour of the Growth chart's P&L broker line `index`: eight asset types of the designer's table, in its order
 * and without the «hold» one, too near the total line (`LINE_SEQUENCE`, round 5), then the same eight one shade further at each round, never a silent repeat (GR5, `sequenceColor`; DV-8). Read
 * at each draw through `categoryColor`, so a Designer Lab edit of a category reaches the lines (C1, TD-1b).
 *
 * `poles` are the GR4 poles of the chart's theme. By default those of the page's card (`chartRoles` on `<html>`), read
 * only from the ninth line on, where a shade is needed: the Growth chart sits on the page's card, in no forced theme.
 */
export function growthBrokerColor(index: number, dark: boolean, poles?: ShadePoles): string {
    if (index < LINE_SEQUENCE.length) {
        const {kind, key} = LINE_SEQUENCE[index];
        return categoryColor(kind, key, dark);
    }
    return sequenceColor(LINE_SEQUENCE, index, dark, poles ?? shadePoles(dark, chartRoles(dark).color('--lf-surface-card')));
}
