/**
 * Broker Colors — Deterministic, infinite-palette color assignment for brokers.
 *
 * Uses the shared `getIndexColor()` golden-ratio generator from `colors.ts`.
 * The index is the broker's position in the broker list sorted by id ascending,
 * which gives a stable assignment for the lifetime of the broker list.
 *
 * Used by: TransactionsTable (color band + broker badge), TransactionStagingModal,
 *          future BRIM staging.
 *
 * @module utils/brokerColors
 */

import {getIndexColor, type ColorSet} from '../colors';

/** Minimal shape required for broker color resolution and icon display. */
export interface BrokerLike {
    id: number;
    name?: string;
    /** Custom icon URL (highest priority in icon chain) */
    icon_url?: string | null;
    portal_url?: string | null;
    /** The portal site's icon, served by the instance */
    portal_icon_url?: string | null;
    /** Default import plugin code for plugin-icon fallback */
    default_import_plugin?: string | null;
}

/**
 * Resolve a deterministic ColorSet for a broker.
 *
 * Index is the broker's position in `brokers` sorted by id ascending.
 * If `brokerId` is not in `brokers`, falls back to `getIndexColor(brokerId)`
 * so the color is still deterministic by id even when the broker list is empty
 * (unlikely but defensive).
 */
export function getBrokerColor(brokerId: number, brokers: ReadonlyArray<BrokerLike>): ColorSet {
    const sorted = [...brokers].sort((a, b) => a.id - b.id);
    const idx = sorted.findIndex((b) => b.id === brokerId);
    // Fallback: hash by id directly so the color is stable even without context.
    return getIndexColor(idx >= 0 ? idx : brokerId, /* startHue */ 200);
}

/**
 * A broker's colours as the CSS custom properties of a row's `style`: the row tint, the broker badge and the dot.
 * `--broker-vivid` tints the rows of the dark theme, `--broker-vivid-light` those of the light one.
 */
export function brokerColorVars(brokerId: number, brokers: ReadonlyArray<BrokerLike>): string {
    const color = getBrokerColor(brokerId, brokers);
    return `--broker-bg:${color.bg};--broker-text:${color.text};--broker-dark-bg:${color.darkBg};--broker-dark-text:${color.darkText};--broker-vivid:${color.vivid};--broker-vivid-light:${color.vividLight};`;
}
