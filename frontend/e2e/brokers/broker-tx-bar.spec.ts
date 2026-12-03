/**
 * The bar of commands above the broker page's Transactions tab: every command as tall as «Columns» (lane 66, TL-13a).
 *
 * `PortfolioTransactionsBar.svelte` puts «Uploaded reports», «View in Transactions» (a link), the columns toggle, and for
 * who can write «Import» and «Add transaction» above the table. The rule (the developer, 01/12/2026): every command of
 * the bar has the height of «Columns» (`column-visibility-toggle`), on a phone and on a computer, whatever its variant or
 * whether its word shows.
 *
 *   (a) 1280×800 — the owner sees the five commands; each one's box is as tall as «Columns» (±0.5 px) and lies inside
 *       0..1280.
 *   (b) 375×812 — the same, inside 0..375 (the words are hidden below `sm`, the icons stay).
 *
 * The measuring is `expectCommandsAsTallAsColumns(bar, commandIds)`: the bar's root and the test ids of its commands, so
 * the Dashboard's bar (TL-13b, prefix `dashboard-`) can reuse it with its own list.
 *
 * testids relied on: broker-detail-page[data-busy] · broker-tab-transazioni · broker-transactions-tab ·
 * broker-transactions · tx-table · tr[data-row-id="tx-<id>"] · broker-transactions-actions ·
 * broker-show-import-history · broker-view-in-transactions · column-visibility-toggle · broker-import-transactions ·
 * broker-new-transaction. Never the translated words.
 *
 * Every test works on an account of its own (`../fixtures/linked-charges.ts`): a disposable user, a broker it owns and a
 * funding DEPOSIT, whose row is the barrier that the table has loaded. The afterEach deletes what of its rows is left,
 * then the account.
 */
import {expect, test, type Locator, type Page} from '../fixtures/playwright';
import {navigateTo} from '../fixtures/auth-helpers';
import {waitForSettled} from '../fixtures/app-events';
import {cleanupOwnedAccount, emptyOwnedAccount} from '../fixtures/owned-pair';
import {COMMIT_PATH, openFundedAccount, readByIds} from '../fixtures/linked-charges';

test.setTimeout(90_000);

const DESKTOP = {width: 1280, height: 800};
const PHONE = {width: 375, height: 812};
/** The same height, within half a pixel. */
const TOLERANCE_PX = 0.5;
const COLUMNS_ID = 'column-visibility-toggle';

/** The commands of the broker's bar for its owner, «Columns» among them. */
const BROKER_OWNER_COMMANDS = ['broker-show-import-history', 'broker-view-in-transactions', COLUMNS_ID, 'broker-import-transactions', 'broker-new-transaction'];

type Box = {x: number; y: number; width: number; height: number};

/** The box of every command of `bar`, by test id; null for a command without a box. */
async function commandBoxes(bar: Locator, commandIds: string[]): Promise<Map<string, Box | null>> {
    const boxes = new Map<string, Box | null>();
    for (const id of commandIds) boxes.set(id, await bar.getByTestId(id).boundingBox());
    return boxes;
}

/**
 * Every command of `bar` is visible, as tall as «Columns» (±0.5 px) and inside the viewport's width. `commandIds` are the
 * test ids of the commands, «Columns» may be among them; the toggle is looked up inside `bar`. The heights are read until
 * they agree (a one-shot read could catch the bar mid-layout); a red lists every command that differs, with both heights.
 */
async function expectCommandsAsTallAsColumns(bar: Locator, commandIds: string[]): Promise<void> {
    const viewport = bar.page().viewportSize();
    expect(viewport, 'the page has a viewport').not.toBeNull();
    const ids = commandIds.includes(COLUMNS_ID) ? commandIds : [...commandIds, COLUMNS_ID];
    // Presence barrier: the commands are all there before anything is measured.
    for (const id of ids) await expect(bar.getByTestId(id), `the bar shows ${id}`).toBeVisible({timeout: 10_000});

    /** The commands whose height differs from «Columns», each named with both heights; empty when they all agree. */
    const offenders = async (): Promise<string[]> => {
        const boxes = await commandBoxes(bar, ids);
        const columns = boxes.get(COLUMNS_ID);
        if (!columns) return [`${COLUMNS_ID}: no box`];
        const out: string[] = [];
        for (const [id, box] of boxes) {
            if (!box) out.push(`${id}: no box`);
            else if (Math.abs(box.height - columns.height) > TOLERANCE_PX) out.push(`${id}: ${box.height} px vs «Columns» ${columns.height} px`);
        }
        return out;
    };
    await expect.poll(offenders, {message: 'every command of the bar is as tall as «Columns» (±0.5 px)', timeout: 5_000}).toEqual([]);

    const boxes = await commandBoxes(bar, ids);
    for (const [id, box] of boxes) {
        expect(box, `${id} has a box`).not.toBeNull();
        const right = box!.x + box!.width;
        expect.soft(box!.x, `${id} starts inside the viewport (left ${box!.x})`).toBeGreaterThanOrEqual(0);
        expect.soft(right, `${id} ends inside the ${viewport!.width} px viewport (right edge ${right})`).toBeLessThanOrEqual(viewport!.width);
    }
}

/** The broker's page on the Transactions tab; ends with the row `anchorId` on screen and the page settled. */
async function openBrokerTransactionsTab(page: Page, brokerId: number, anchorId: number): Promise<Locator> {
    await navigateTo(page, `/brokers/${brokerId}`);
    await expect(page.getByTestId('broker-detail-page')).toBeVisible({timeout: 20_000});
    await page.getByTestId('broker-tab-transazioni').click();
    await expect(page.getByTestId('broker-transactions-tab')).toBeVisible({timeout: 10_000});
    const table = page.getByTestId('broker-transactions');
    await expect(table.getByTestId('tx-table')).toBeVisible({timeout: 20_000});
    await expect(table.locator(`tr[data-row-id="tx-${anchorId}"]`), `the row #${anchorId} is on the tab`).toBeVisible({timeout: 10_000});
    await waitForSettled(page.getByTestId('broker-detail-page'), 20_000);
    return page.getByTestId('broker-transactions-actions');
}

test.describe("Broker page, Transactions tab — the bar's commands are as tall as Columns (66 TL-13a)", () => {
    let owned = emptyOwnedAccount();
    let committedIds: number[] = [];

    test.beforeEach(() => {
        owned = emptyOwnedAccount();
        committedIds = [];
    });

    // afterEach, not `finally`: it runs after a timeout too. Only the rows still there are deleted, then the account and
    // its brokers.
    test.afterEach(async ({page, request}) => {
        try {
            if (owned.user && committedIds.length > 0) {
                const left = [...(await readByIds(page, committedIds)).keys()];
                if (left.length > 0) await page.request.post(COMMIT_PATH, {data: {deletes: left}});
            }
        } finally {
            await cleanupOwnedAccount(page, request, owned);
        }
    });

    for (const [label, size, tag] of [
        ['(a) on a computer, 1280 px', DESKTOP, 'tbard'],
        ['(b) on a phone, 375 px', PHONE, 'tbarp'],
    ] as const) {
        test(`${label}: the owner's five commands are as tall as «Columns», inside the screen`, async ({page, request}) => {
            // Before anything renders: the runner's projects are 1280×720 (desktop) and 430 px (mobile).
            await page.setViewportSize(size);
            const funded = await openFundedAccount(page, request, owned, committedIds, tag, 'TxBar');
            expect(await page.evaluate(() => window.innerWidth), `premise: the page is ${size.width} px wide`).toBe(size.width);

            const bar = await openBrokerTransactionsTab(page, funded.broker.id, funded.depositId);
            await expectCommandsAsTallAsColumns(bar, BROKER_OWNER_COMMANDS);
        });
    }
});
