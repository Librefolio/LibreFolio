/**
 * The colour a chart signal is drawn in (designer's round 5, GR-D8).
 *
 * The signals are saved in the browser with a hex. A hex of the designer's lists (either theme's), or one of the six
 * colours proposed before round 5, is a **position** of the lists and is drawn with the value of the theme in use; any
 * other hex is the user's own choice and stays as it is. Nothing saved is rewritten.
 *
 * Convert the **saved** hexes only (a signal's, a part's, a slice's), before any role colour is resolved: the parts of an
 * indicator take role colours of their own, and one of them may equal an old proposed colour (the dark warning is the old
 * amber).
 *
 * @module lib/features/signals/signalColour
 */
import {legacySignalPosition, SIGNAL_DEFAULT_PALETTE} from '$lib/theme/chartPalettes';
import {pairNow} from '$lib/theme/seriesRoles';

import type {SignalConfig, SignalStyle} from './ChartSignal';

const COUNT = SIGNAL_DEFAULT_PALETTE.light.length;

/** Every hex of either list, lower case, to its position from 0. */
const POSITIONS: ReadonlyMap<string, number> = new Map([...SIGNAL_DEFAULT_PALETTE.light, ...SIGNAL_DEFAULT_PALETTE.dark].map((hex, index) => [hex.toLowerCase(), index % COUNT]));

/** The position (from 0) of a proposed colour, or `null` for a colour of the user's own. */
export function signalPosition(hex: string): number | null {
    return POSITIONS.get(hex.toLowerCase()) ?? legacySignalPosition(hex);
}

/**
 * The colour to draw for a saved hex. A proposed one is read at each call, in the theme in use: a `$derived`, an `$effect`
 * or a template that calls it follows a theme switch (`pairNow`).
 */
export function drawnSignalColour(hex: string): string {
    const position = signalPosition(hex);
    if (position === null) return hex;
    return pairNow({light: SIGNAL_DEFAULT_PALETTE.light[position], dark: SIGNAL_DEFAULT_PALETTE.dark[position]});
}

/** A saved style as it is drawn: a copy with the colour of the theme in use. */
export function drawnSignalStyle(style: SignalStyle): SignalStyle {
    return {...style, color: drawnSignalColour(style.color)};
}

function drawnStyles(styles: Record<string, SignalStyle> | undefined): Record<string, SignalStyle> | undefined {
    return styles && Object.fromEntries(Object.entries(styles).map(([key, style]) => [key, drawnSignalStyle(style)]));
}

/** A saved config as it is drawn: a copy with every saved colour, its parts' and slices' too, in the theme in use. */
export function drawnSignalConfig(config: SignalConfig): SignalConfig {
    return {
        ...config,
        style: drawnSignalStyle(config.style),
        ...(config.componentStyles ? {componentStyles: drawnStyles(config.componentStyles)} : {}),
        ...(config.partitionStyles ? {partitionStyles: drawnStyles(config.partitionStyles)} : {}),
    };
}

/**
 * The colour of a new signal, as it is saved (the light value): the first position, in order, held by the fewest of the
 * colours in use. So a free position comes first, removing a signal frees its own, and past twenty the list starts again.
 * A colour of the user's own holds no position.
 */
export function firstFreeSignalColour(used: readonly string[]): string {
    const held = new Array<number>(COUNT).fill(0);
    for (const hex of used) {
        const position = signalPosition(hex);
        if (position !== null) held[position] += 1;
    }
    return SIGNAL_DEFAULT_PALETTE.light[held.indexOf(Math.min(...held))];
}
