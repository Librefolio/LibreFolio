/**
 * Assets, the «Versioni nel tempo» panel of the classification (PF-T2, plan PF) — three versions of the countries and the
 * sectors, served over the real read.
 *
 * ## Why it is served
 *
 * The seeded assets hold one version of their classification, from before the profile: the panel and the stepper
 * show only from two. Seeding more would move the countries of a held asset, which the Dashboard's allocations and other
 * suites read. {@link serveProfileVersions} lets the tab's own read reach the server, then replaces only the countries'
 * and the sectors' steps in its answer, so every other card of the tab stays the real one.
 *
 * Synthetic weights. The countries: the value from before the profile, a reading of a source, a correction by hand.
 * The sectors: the value from before the profile, and a reading of a source. Days are counted from today, so the period
 * of the page («1 anno» and wider) always holds them.
 */
import type {Page} from '@playwright/test';
import {schemas} from '../../src/lib/api/generated';

/** The days of the three versions of the countries, newest first the way the stepper lists them: today minus these. */
export const VERSION_DAYS_AGO = [14, 60, 120] as const;

function isoDaysAgo(days: number): string {
    const day = new Date();
    day.setDate(day.getDate() - days);
    return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`;
}

/** The days of the versions, newest first (what `data-chosen-day` and the chart's `data-cursor` say). */
export function versionDays(): string[] {
    return VERSION_DAYS_AGO.map(isoDaysAgo);
}

type Step = {date: string; through: string; value: Record<string, string>; source: string; update_id: number; opened_on: string};

function steps(values: Array<{daysAgo: number; value: Record<string, string>; source: string}>, firstId: number): Step[] {
    const ordered = [...values].sort((a, b) => b.daysAgo - a.daysAgo);
    return ordered.map((entry, index) => {
        const next = ordered[index + 1];
        const date = isoDaysAgo(entry.daysAgo);
        return {date, through: next ? isoDaysAgo(next.daysAgo + 1) : isoDaysAgo(0), value: entry.value, source: entry.source, update_id: firstId + index, opened_on: date};
    });
}

/**
 * Replaces the countries' and the sectors' steps of the tab's read (`POST /assets/profile/query`, one item, no `keys`, no
 * `changes`) with three versions of the countries and two of the sectors, and lets every other read pass untouched.
 */
export async function serveProfileVersions(page: Page): Promise<void> {
    await page.route('**/api/v1/assets/profile/query', async (route) => {
        const items = (route.request().postDataJSON() ?? []) as Array<{keys?: string[]; changes?: unknown}>;
        const item = items[0];
        if (items.length !== 1 || item?.keys !== undefined || item?.changes !== undefined) return route.fallback();
        const response = await route.fetch();
        const body = (await response.json()) as {items?: Array<{voices?: Record<string, unknown>}>};
        const answer = body.items?.[0];
        if (!answer?.voices) return route.fulfill({response});
        answer.voices.geography = steps(
            [
                {daysAgo: 120, value: {USA: '0.6', JPN: '0.4'}, source: 'legacy'},
                {daysAgo: 60, value: {USA: '0.65', JPN: '0.35'}, source: 'justetf'},
                {daysAgo: 14, value: {USA: '0.7', JPN: '0.3'}, source: 'user'},
            ],
            991_001,
        );
        answer.voices.sector = steps(
            [
                {daysAgo: 120, value: {Technology: '0.5', Financials: '0.5'}, source: 'legacy'},
                {daysAgo: 60, value: {Technology: '0.4', Financials: '0.6'}, source: 'justetf'},
            ],
            991_101,
        );
        // Checked against the API's own schema: a field the answer lacks fails here, not as a tab that «failed»
        schemas.FAProfileQueryResponse.parse(body);
        return route.fulfill({response, body: JSON.stringify(body)});
    });
}
