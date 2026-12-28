/**
 * The marks of the operations as ECharts symbols (CO-1): a disc in the type's colour with its glyph in the card's.
 *
 * The glyphs are lucide's own files (`iconSvg`), so nothing is drawn by hand. A symbol is an SVG in a data URL, drawn twice as
 * large as it shows so it stays sharp; its colours are read when it is built, because an image cannot follow a `var()`.
 */
import arrowDownToLine from 'lucide-static/icons/arrow-down-to-line.svg?raw';
import arrowUpFromLine from 'lucide-static/icons/arrow-up-from-line.svg?raw';
import coins from 'lucide-static/icons/coins.svg?raw';
import gift from 'lucide-static/icons/gift.svg?raw';
import percent from 'lucide-static/icons/percent.svg?raw';
import triangle from 'lucide-static/icons/triangle.svg?raw';
import {iconSvg} from '$lib/utils/icons/iconSvg';
import {chartNeutrals, GROWTH_OPERATION_COLORS} from '$lib/theme/chartTheme';
import {themed} from '$lib/theme/themePair';
import type {OperationType} from './growthOperationMarks';

/** Side of the drawing; {@link glyph} is centred in it. */
const SIDE = 32;

interface Glyph {
    raw: string;
    size: number;
    /** Filled: a triangle this small is not read as an outline. */
    filled?: boolean;
    flipped?: boolean;
}

const GLYPHS: Record<OperationType, Glyph> = {
    BUY: {raw: triangle, size: 13, filled: true},
    SELL: {raw: triangle, size: 13, filled: true, flipped: true},
    DIVIDEND: {raw: coins, size: 18},
    INTEREST: {raw: percent, size: 16},
    REWARD: {raw: gift, size: 18},
    DEPOSIT: {raw: arrowDownToLine, size: 18},
    WITHDRAWAL: {raw: arrowUpFromLine, size: 18},
};

function disc({raw, size, filled, flipped}: Glyph, fill: string, ink: string): string {
    const at = (SIDE - size) / 2;
    const turn = flipped ? `rotate(180 ${SIDE / 2} ${SIDE / 2}) ` : '';
    const icon = iconSvg(raw, {width: size, style: filled ? 'fill:currentColor' : undefined});
    const svg =
        `<svg xmlns="http://www.w3.org/2000/svg" width="${SIDE}" height="${SIDE}" viewBox="0 0 ${SIDE} ${SIDE}">` +
        `<circle cx="16" cy="16" r="15" fill="${fill}" stroke="${ink}" stroke-width="2"/>` +
        `<g transform="${turn}translate(${at} ${at})" color="${ink}" style="color:${ink}">${icon}</g></svg>`;
    return `image://data:image/svg+xml,${encodeURIComponent(svg)}`;
}

/** The symbol of a type in the theme on screen; `off`: greyed, for the legend entry of a type switched off. */
export function operationSymbol(type: OperationType, isDark: boolean, scope?: Element | null, off = false): string {
    const neutrals = chartNeutrals(isDark, scope);
    return disc(GLYPHS[type], off ? neutrals.legendPageIconInactive : themed(GROWTH_OPERATION_COLORS[type], isDark), neutrals.lots.markerRing);
}
