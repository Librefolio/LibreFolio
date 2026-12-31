/**
 * What the pictures of «Demo» need and «Demo» does not have, added to the server's own answers in the page's routes, never
 * to a file: the data-quality warnings of the Dashboard, and an administrator's role for the sidebar's security line.
 *
 * Every figure stays the one the engine computed. An answer that carries no summary (the positions' contribution, the
 * candles) goes through as it came.
 */
import type {Page} from '@playwright/test';
import {schemas} from '../../src/lib/api/generated';
import {daysAgoIso} from './dates';
import {ANSWER_TIMEOUT, fulfillWith, type Injection, isRecord, jsonOf} from './galleryRiskLab';
import {assetIdNamed} from './galleryRiskDashboard';
import {expect} from './playwright';

const REPORT = '**/api/v1/portfolio/report';
const ME = '/api/v1/auth/me';

type Issue = ReturnType<typeof schemas.DataQualityIssue.parse>;

/** Two shares of «Demo» with an old price, and a pair nobody configured: `dashboard/data-quality-banner`. */
export async function oldPricesAndMissingPair(page: Page): Promise<Issue[]> {
    const names = ['Apple Inc.', 'Microsoft Corporation'];
    const ids = await Promise.all(names.map((name) => assetIdNamed(page, name)));
    return [
        {
            domain: 'portfolio',
            code: 'STALE_PRICE',
            severity: 'warning',
            message_i18n_key: 'dataQuality.stalePrice',
            message_params: {count: ids.length},
            count: ids.length,
            affected_asset_ids: ids,
            affected_asset_names: names,
            cta_action: 'navigate_asset',
            cta_target: String(ids[0]),
            group_key: 'stale_price',
        },
        {
            domain: 'portfolio',
            code: 'MISSING_FX_MARKET',
            severity: 'info',
            message_i18n_key: 'dataQuality.missingFx',
            message_params: {count: 1},
            count: 1,
            affected_fx_pairs: ['USD-CHF'],
            cta_action: 'add_fx_pair',
            cta_target: 'USD-CHF',
            group_key: 'missing_fx_market',
        },
    ];
}

/**
 * Two configured pairs without the rates of three days: `dashboard/data-quality-sync-rates`. The shape portfolio_engine.py
 * builds for pairs that have a provider: the pairs in its sorted order, the first one the target of Sync rates.
 */
export function missingRates(): Issue[] {
    return [
        {
            domain: 'portfolio',
            code: 'MISSING_FX_RATES',
            severity: 'warning',
            message_i18n_key: 'dataQuality.missingFxRates',
            message_params: {count: 2, date_from: daysAgoIso(88), date_to: daysAgoIso(86), dates_count: 3},
            count: 2,
            affected_fx_pairs: ['EUR-GBP', 'EUR-USD'],
            cta_action: 'sync_fx_pair',
            cta_target: 'EUR-GBP',
            group_key: 'missing_fx_rates',
        },
    ];
}

/**
 * Hand the page its own report with `issues` as the whole list of warnings. Only the list is written: the backend derives
 * `data_quality_status` from other fields, never from the issues. Read the log once the shots are taken
 * ({@link expectIssuesServed}).
 */
export async function serveIssues(page: Page, issues: Issue[]): Promise<Injection> {
    // Checked once, here: a schema that moved fails the test now, with Zod's own message.
    const served = issues.map((issue) => schemas.DataQualityIssue.parse(issue));
    const log: Injection = {edited: 0, problems: []};
    await page.route(REPORT, async (route) => {
        const response = await route.fetch({timeout: ANSWER_TIMEOUT});
        const body = await jsonOf(response);
        if (!response.ok() || !isRecord(body)) {
            log.problems.push(`the report answered HTTP ${response.status()}: it went through unedited`);
            return route.fulfill({response});
        }
        if (!isRecord(body.summary)) return route.fulfill({response});
        const quality = body.summary.data_quality;
        if (!isRecord(quality) || !Array.isArray(quality.issues) || quality.issues.length > 0) {
            log.problems.push('the report of «Demo» has warnings of its own, or no list of them (demo_year.py): it went through unedited');
            return route.fulfill({response});
        }
        body.summary.data_quality = {...quality, issues: served};
        log.edited += 1;
        await fulfillWith(route, response, body);
    });
    return log;
}

/** The warnings of the shots came from {@link serveIssues}, on every report the page asked. */
export function expectIssuesServed(log: Injection): void {
    expect(log.problems, 'a report the warnings could not be written into').toEqual([]);
    expect(log.edited, 'no report reached the page with the warnings: does the route still match what it asks for?').toBeGreaterThan(0);
}

/**
 * The page takes its user for an administrator: «Demo» is an ordinary one (demo_year.py), and the sidebar counts the security
 * findings for administrators alone. Only the page is told; the server's own answers stay a member's, so what an
 * administrator's page asks beyond a member's must be served by the caller: the security checks, on every page of the
 * gallery (gallerySecurity.ts).
 *
 * Read once, on the baseURL where the user is signed in, and served under any name of the lane: Node cannot reach the others.
 * Call it once the page is signed in under its own name: the answer stands for a session.
 */
export async function showAsAdministrator(page: Page): Promise<void> {
    const response = await page.request.get(ME);
    expect(response.ok(), `precondition: signed in on the baseURL (GET ${ME} answered HTTP ${response.status()})`).toBe(true);
    const me = schemas.AuthMeResponse.parse(await response.json());
    const body = {...me, user: {...me.user, is_superuser: true}};
    await page.route(
        (url) => url.pathname === ME,
        (route) => (route.request().method() === 'GET' ? route.fulfill({json: body}) : route.fallback()),
    );
}
