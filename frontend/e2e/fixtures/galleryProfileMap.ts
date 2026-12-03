/**
 * Gallery, Assets — a history of the countries for the «Storia del dato» shot of a distribution (87 B3).
 *
 * ## Why it is served
 *
 * The seeded fund (`PROFILE_HISTORY_FUND` in `populate_mock_data.py`) has one value of its countries, from before the
 * profile: its history would show every country coming in, not a change. Seeding more steps would move the countries
 * of a held fund, which the Dashboard's allocations and other suites read. {@link serveGalleryCountryHistory} answers
 * instead the two reads of that window for the countries only — the steps from the first day (`keys: ['geography']`) and
 * the page of changes (`changes.key: 'geography'`) — and lets every other read of the profile reach the server.
 *
 * Synthetic weights of a world equity fund: three values, the first from before the profile, then two readings of
 * justETF, each one moving a few countries.
 */
import type {Page} from '@playwright/test';
import {schemas} from '../../src/lib/api/generated';

const COUNTRY_STEPS: Array<Record<string, string>> = [
    {USA: '0.70', JPN: '0.055', GBR: '0.037', CAN: '0.03', FRA: '0.027', CHE: '0.025', DEU: '0.022', AUS: '0.017', NLD: '0.012', SWE: '0.009', DNK: '0.008', ITA: '0.008', ESP: '0.008', HKG: '0.005', SGP: '0.037'},
    {USA: '0.712', JPN: '0.052', GBR: '0.036', CAN: '0.031', FRA: '0.026', CHE: '0.024', DEU: '0.022', AUS: '0.017', NLD: '0.012', SWE: '0.009', DNK: '0.007', ITA: '0.008', ESP: '0.008', HKG: '0.005', SGP: '0.031'},
    {USA: '0.721', JPN: '0.054', GBR: '0.034', CAN: '0.031', FRA: '0.024', CHE: '0.023', DEU: '0.021', AUS: '0.016', NLD: '0.013', SWE: '0.009', DNK: '0.006', ITA: '0.008', ESP: '0.008', HKG: '0.005', SGP: '0.027'},
];

function isoDaysAgo(days: number): string {
    const day = new Date();
    day.setDate(day.getDate() - days);
    return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`;
}

/** Serves the countries' steps and changes of whatever asset the window asks (only this shot opens it). */
export async function serveGalleryCountryHistory(page: Page): Promise<void> {
    const days = [120, 60, 14].map(isoDaysAgo);
    const today = isoDaysAgo(0);
    const sources = ['legacy', 'justetf', 'justetf'];
    const steps = COUNTRY_STEPS.map((value, index) => ({date: days[index], through: index + 1 < days.length ? isoDaysAgo([120, 60, 14][index + 1] + 1) : today, value, source: sources[index], update_id: 990_001 + index, opened_on: days[index]}));
    const changes = COUNTRY_STEPS.map((value, index) => ({
        id: 990_001 + index,
        key: 'geography',
        value,
        previous: index ? COUNTRY_STEPS[index - 1] : null,
        has_previous: index > 0,
        source: sources[index],
        user_id: null,
        user_name: null,
        user_avatar_url: null,
        read_on: days[index],
        source_date: sources[index] === 'legacy' ? null : days[index],
        created_at: `${days[index]}T03:00:00Z`,
        previous_source: index ? sources[index - 1] : null,
        previous_user_id: null,
        previous_user_name: null,
        previous_read_on: index ? days[index - 1] : null,
        previous_source_date: index > 1 ? days[index - 1] : null,
    })).reverse();
    await page.route('**/api/v1/assets/profile/query', async (route) => {
        const items = (route.request().postDataJSON() ?? []) as Array<{asset_id: number; keys?: string[]; changes?: {key?: string}}>;
        const item = items[0];
        const wantsSteps = item?.keys?.length === 1 && item.keys[0] === 'geography';
        const wantsChanges = item?.changes?.key === 'geography';
        if (items.length !== 1 || !(wantsSteps || wantsChanges)) return route.fallback();
        const answer = wantsSteps ? {asset_id: item.asset_id, voices: {geography: steps}, changes: null, error: null} : {asset_id: item.asset_id, voices: {}, changes: {items: changes, total: changes.length, page: 0, page_size: 20}, error: null};
        // Checked against the API's own schema: a field the answer lacks fails here, not as a window that «failed»
        const response = schemas.FAProfileQueryResponse.parse({as_of: `${today}T12:00:00Z`, items: [answer]});
        return route.fulfill({status: 200, contentType: 'application/json', body: JSON.stringify(response)});
    });
}
