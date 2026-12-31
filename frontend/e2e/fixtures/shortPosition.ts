/**
 * The one portfolio of the mock data with an asset still sold short: `TEST_SHORT`'s margin broker
 * (`populate_mock_data.py::populate_short_position`). Its spec and the gallery find its rows here, by name.
 */
import type {Page} from '@playwright/test';
import {assetIdNamed} from './galleryRiskDashboard';

/** `SHORT_BROKER` of `populate_mock_data.py`. */
export const SHORT_BROKER = 'Margin Account (short sales)';
/** Sold and never bought: the position below zero. */
export const SHORT_ASSET = 'Tesla, Inc.';
/** Bought: the positions beside it. */
export const LONG_ASSETS = ['Apple Inc.', 'Microsoft Corporation'] as const;

export interface ShortPortfolio {
    brokerId: number;
    shortId: number;
    longIds: number[];
}

/** The ids of the signed-in short seller's broker and assets; a name found zero or several times is a broken seed. */
export async function shortPortfolio(page: Page): Promise<ShortPortfolio> {
    const response = await page.request.get('/api/v1/brokers');
    if (!response.ok()) throw new Error(`GET /api/v1/brokers answered HTTP ${response.status()}`);
    const {items} = (await response.json()) as {items: Array<{id: number; name: string}>};
    const brokers = items.filter((broker) => broker.name === SHORT_BROKER);
    if (brokers.length !== 1) throw new Error(`Broker "${SHORT_BROKER}" found ${brokers.length} times, expected once. Check populate_mock_data.py seeding.`);
    const longIds: number[] = [];
    for (const name of LONG_ASSETS) longIds.push(await assetIdNamed(page, name));
    return {brokerId: brokers[0].id, shortId: await assetIdNamed(page, SHORT_ASSET), longIds};
}
