/**
 * Transaction Tooltip E2E Tests — Phase 07 Bugfix Round 1, realigned by 85 BTN-3
 *
 * Covers:
 * - Bug 8:      the 🔗 of a linked pair names the partner broker and, in words, the user's role on it
 * - Enhancement: a partner broker the user cannot open is named with «no access» in words
 *
 * 85 BTN-3: the 🔗 is a standard `Button` (`TxLinksCell`). Its name is «Go to the linked transaction»; the long text is
 * its `help`, plain text: the button's description (`aria-describedby`) and, under its name, the design system's
 * tooltip on a resting mouse. The old HTML tooltip (favicon, the name in `<strong>`, a role SVG or a lock) is gone: the
 * role and the lock became words, `brokers.sharing.role*Short` and `transactions.linkTooltip.noAccess`.
 *
 * Prerequisites: backend test mode (port 6041), mock data populated
 * with asymmetric broker access pairs.
 *
 * Mock data contract: populate_mock_data.py creates Asym-a through Asym-d
 * pairs. e2e_test_user is OWNER of Interactive Brokers and EDITOR of Directa SIM,
 * and has no access to Hidden Admin Broker. If a test fails because expected rows
 * are missing, fix populate_mock_data.py — never skip.
 */
import {expect, test, type Locator, type Page} from '../fixtures/playwright';
import {login, navigateTo} from '../fixtures/auth-helpers';
import {TEST_USER} from '../fixtures/test-users';
import {waitForSettled} from '../fixtures/app-events';
import {t} from '../fixtures/i18n-data';
import {pageLanguage} from '../fixtures/sync-overwrite';

// 45 s: login and the 20 s transactions-page gate share this budget; the old 15 s could not even fit the gate under load.
test.setTimeout(45_000);

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

async function goToTransactions(page: Page) {
    await navigateTo(page, '/transactions');
    // The table being VISIBLE is not the table being LOADED: it renders empty
    // and fills in. The page publishes data-busy, so wait on that instead.
    await waitForSettled(page.getByTestId('transactions-page'), 20_000);
    await page.getByTestId('tx-table').waitFor({state: 'visible', timeout: 20_000});
}

/** Find a row containing ALL given substrings. Throws if not found. */
async function findRow(page: Page, ...substrings: string[]) {
    const rows = page.locator('[data-testid="tx-table"] tbody tr[data-row-id]');
    const count = await rows.count();
    for (let i = 0; i < count; i++) {
        const row = rows.nth(i);
        const text = (await row.textContent()) ?? '';
        if (substrings.every((s) => text.includes(s))) {
            return row;
        }
    }
    throw new Error(`Row matching [${substrings.join(', ')}] not found. Check populate_mock_data.py.`);
}

/** `key` in `lang`'s catalogue; fails by name when the catalogue has no message for it. */
function catalogue(lang: string, key: string): string {
    const text = t(lang, key);
    expect(text, `the "${lang}" catalogue has a message for ${key}`).not.toBe(key);
    return text;
}

/** A literal text as a regular expression. */
function literal(text: string): RegExp {
    return new RegExp(text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
}

/**
 * The 🔗 of `row` says where it leads: its name is «Go to the linked transaction», its description (the help) holds
 * `partner` — the partner broker and the user's role on it, in words — and a resting mouse shows the same text in the
 * design system's tooltip. Every check retries.
 */
async function expectLinkNamesPartner(page: Page, row: Locator, lang: string, partner: string): Promise<void> {
    // The button itself (its test id), never the slot around it: the slot's centre may be the ⬆/⬇ arrow.
    const linkIcon = row.locator('[data-testid^="tx-link-icon-"]');
    await linkIcon.scrollIntoViewIfNeeded();
    await expect(linkIcon).toBeVisible({timeout: 5_000});
    await expect(linkIcon, 'the 🔗 is named by the catalogue').toHaveAccessibleName(catalogue(lang, 'transactions.linkTooltip.goToLinked'));
    await expect(linkIcon, `the 🔗's help names «${partner}»`).toHaveAccessibleDescription(literal(partner), {timeout: 5_000});

    // The same help where a mouse rests: the pointer comes from elsewhere, so the button sees it arrive.
    await page.mouse.move(0, 0);
    await linkIcon.hover();
    const tooltip = page.getByTestId('tooltip-content').filter({hasText: partner});
    await expect(tooltip, `a rest on the 🔗 shows «${partner}»`).toBeVisible({timeout: 5_000});
}

// ---------------------------------------------------------------------------
// Tests
// ---------------------------------------------------------------------------

test.describe('Transaction Linked Pair Tooltips', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
        await goToTransactions(page);
    });

    // === Bug 8 — the 🔗 names the partner broker and the user's role on it, in words ===
    test('paired tooltip names the partner broker with its role in words for OWNER↔EDITOR pair', async ({page}) => {
        const lang = await pageLanguage(page);
        // Asym-a: Apple Inc. on IB→Directa (OWNER↔EDITOR=full). The leg on Interactive Brokers (its broker column), so its
        // partner is Directa SIM, where the user is EDITOR. "Asym-a" picks the TRANSFER, not a BUY on Directa/Apple.
        const row = await findRow(page, 'Asym-a', 'Interactive Brokers');
        await expectLinkNamesPartner(page, row, lang, `Directa SIM (${catalogue(lang, 'brokers.sharing.roleEditorShort')})`);
    });

    // === A partner broker the user cannot open: its name and «no access», in words (was a lock icon) ===
    test('paired tooltip for hidden broker says no access', async ({page}) => {
        const lang = await pageLanguage(page);
        // Asym-d: IB→Hidden Admin Broker (OWNER↔none). Only the IB leg is listed: the other one is on a broker the user
        // cannot see. The row is found by its description, never by its position.
        const row = await findRow(page, 'Asym-d');
        await expectLinkNamesPartner(page, row, lang, `Hidden Admin Broker (${catalogue(lang, 'transactions.linkTooltip.noAccess')})`);
    });
});
