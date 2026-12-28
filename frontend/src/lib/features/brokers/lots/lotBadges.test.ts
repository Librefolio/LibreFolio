/**
 * @vitest-environment node
 *
 * The badges of the lots table, each in the role of its meaning (round 5 of the designer, D3): LONG and SHORT are sides,
 * not a success and an error; a closed lot is a quiet category, a distributed one takes the stock's violet, and only a
 * real state keeps a state's tint. No badge writes a palette class, so both themes follow the roles.
 */
import {describe, expect, it} from 'vitest';
import type {HtmlCell} from '$lib/components/table/types';
import {directionBadgeHtml} from './directionBadge';
import {createLotCells} from './unifiedLotsCells';
import type {DisplayRow} from './unifiedLotsRows';

/** The roles a piece of HTML draws, without property, variant or opacity: `bg-lf-info-soft` → `info-soft`. */
function rolesOf(html: string): Set<string> {
    return new Set([...html.matchAll(/(?:bg|text|border)-lf-([a-z-]+)/g)].map((match) => match[1]));
}

const PALETTE = /\bdark:|-(?:violet|purple|emerald|green|red|rose|amber|sky|blue|gray|slate)-\d/;

const cells = createLotCells({
    label: (_key: string, fallback: string) => fallback,
    translate: () => (key: string) => key,
    currency: () => 'EUR',
    quoteBaseQuantity: () => 1,
    brokers: () => [],
    brokerName: (id: number) => `Broker ${id}`,
    openCustody: () => {},
} as unknown as Parameters<typeof createLotCells>[0]);

const statusHtml = (primaryState: string) => (cells.statusCell({primaryState, secondaryStates: []} as unknown as DisplayRow) as HtmlCell).html;

describe('the direction badge', () => {
    it.each([
        ['LONG', 'side-long'],
        ['SHORT', 'side-short'],
    ] as const)('%s takes its own side: the text and the edge in its colour, on its tint', (direction, side) => {
        const html = directionBadgeHtml(direction, 'label');
        expect(rolesOf(html)).toEqual(new Set([side, `${side}-soft`]));
        expect(html).toContain(`border-lf-${side}/40`);
    });
});

describe('the state badge', () => {
    it.each([
        ['OPEN', ['success-line', 'success-soft', 'success-on-soft']],
        ['PARTIALLY_CLOSED', ['warning-line', 'warning-soft', 'warning-on-soft']],
        ['CLOSED', ['cat-other', 'cat-other-soft', 'cat-other-on-soft']],
        ['DISTRIBUTED', ['cat-stock', 'cat-stock-soft', 'cat-stock-on-soft']],
        ['IN_TRANSIT', ['info-line', 'info-soft', 'info-on-soft']],
        ['DEGRADED', ['danger-line', 'danger-soft', 'danger-on-soft']],
    ])('%s', (state, roles) => {
        const html = statusHtml(state);
        expect(rolesOf(html)).toEqual(new Set(roles));
        expect(html).not.toMatch(PALETTE);
    });
});

describe('the custody of a lot in more than one place', () => {
    const slice = (broker_id: number) => ({broker_id, custody_type: 'BROKER', quantity: '1'});

    it('is told in the colour of a distributed lot, as its state badge', () => {
        const row = {lotId: 1, custodySlices: [slice(1), slice(2)]} as unknown as DisplayRow;
        const html = (cells.custodyCell(row) as HtmlCell).html;
        expect([...rolesOf(html)]).toEqual(expect.arrayContaining(['cat-stock', 'cat-stock-soft', 'cat-stock-on-soft']));
        expect(html).not.toMatch(PALETTE);
    });
});
