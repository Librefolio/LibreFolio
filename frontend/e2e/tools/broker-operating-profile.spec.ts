/**
 * «Save to broker profile» from the Rebalancer, written and read back through the Broker's API — scenario S15 of lot T1a
 * (project 67).
 *
 * The component tests prove what the save plans and that it asks before writing (planner/brokerProfileSave.test.ts,
 * planner/steps/BrokerEditor.profile.test.ts). This one proves the round trip on real data, on two Brokers the test owns:
 *   - one has a profile with rules in euros and in dollars: saving a new euro purchase fee announces the euros only, as
 *     updated, writes them, and leaves the dollars as they were;
 *   - the other has no profile: saving announces the euros as created, and writes them.
 *
 * Read through `data-testid`s (prefix `rebalancer-planner-`) and the states the planner publishes, never a text.
 */

import {expect, type APIRequestContext, type Locator, type Page} from '../fixtures/playwright';
import {daysAgoIso} from '../fixtures/dates';
import {prepareOnboardingAccount, registerDisposableUser} from '../fixtures/onboarding-accounts';
import {attr, UI_TIMEOUT_MS} from '../fixtures/plannerCompute';
import {chooseCurrency, commitTransactions, continueTo, createBroker, plannerTest as test, type Owned} from '../fixtures/plannerSeed';
import {brokerKey, copyCash, openRebalancer, PREFIX, readOperatingProfile, saveOperatingProfile, type StoredProfile} from '../fixtures/rebalancerWizard';
import {uniqueSuffix} from '../fixtures/unique';

const EUR = 'EUR';
const USD = 'USD';

/** A rule with a fixed purchase fee, in the shape the profile is stored in. */
function rule(currency: string, fixed: string) {
    return {
        currency,
        capability: {kind: 'whole_quantity', capability_id: `mode:${currency}`, quantity_unit: 'asset_unit', quantity_step: '1'},
        fees: [{fee_schedule_id: `fee:${currency}:buy`, capability_id: `mode:${currency}`, side: 'buy', fixed_fee: {amount: fixed, currency}}],
    };
}

async function signUp(page: Page, request: APIRequestContext, owned: Owned): Promise<void> {
    const user = await registerDisposableUser(request, 'rebp');
    owned.user = user;
    await prepareOnboardingAccount(page, user, []);
}

/** What the stored profile charges on a euro purchase; `null` without such a rule. */
function euroBuyFee(profile: StoredProfile | null): number | null {
    const amount = profile?.order_modes.find((mode) => mode.currency === EUR)?.fees.find((fee) => fee.side === 'buy')?.fixed_fee?.amount;
    return amount === undefined ? null : Number(amount);
}

/** Open a Broker's editor, type a new fixed purchase fee, save it to the profile and confirm what the window announces. */
async function saveEuroFee(page: Page, planner: Locator, brokerId: number, fee: string, announced: 'created' | 'updated'): Promise<void> {
    const card = planner.locator(`[data-testid="${PREFIX}-broker"][data-broker-key="${attr(brokerKey(brokerId))}"]`);
    await card.getByTestId(`${PREFIX}-broker-edit`).click();
    const profile = page.getByTestId(`${PREFIX}-broker-editor-profile`);
    const input = profile.locator(`[data-testid="${PREFIX}-mode"][data-currency="${EUR}"]`).getByTestId(`${PREFIX}-mode-fee-fixed`);
    await input.fill(fee);
    await expect(input).toHaveValue(fee);
    await page.getByTestId(`${PREFIX}-broker-editor-profile-save`).click();

    const changes = page.getByTestId(`${PREFIX}-profile-save-change`);
    const euros = changes.and(page.locator(`[data-currency="${EUR}"]`));
    await expect(euros, 'the window says what it will write, before writing').toHaveAttribute('data-change', announced, {timeout: UI_TIMEOUT_MS});
    await expect(changes.and(page.locator(`[data-currency="${USD}"]`)), 'a rule left as it was is not announced').toHaveCount(0);
    await page.getByTestId('confirm-modal-confirm').click();
    await expect(page.getByTestId(`${PREFIX}-profile-save`), 'the save is done').toHaveAttribute('data-phase', 'saved', {timeout: UI_TIMEOUT_MS});
    await page.getByTestId(`${PREFIX}-broker-editor-cancel`).click();
    await expect(page.getByTestId(`${PREFIX}-broker-editor`)).toHaveCount(0, {timeout: UI_TIMEOUT_MS});
}

test.describe('Portfolio rebalancer — the Broker profile saved from the Tool (S15)', () => {
    test('the broker profile is saved from the tool and read back from the broker', async ({page, request, owned}) => {
        test.setTimeout(180_000);

        const seeded = await test.step('seed: a Broker with a profile in euros and dollars, a Broker with none, cash on both', async () => {
            await signUp(page, request, owned);
            const suffix = uniqueSuffix();
            const known = await createBroker(page, owned, `reb-profile-known-${suffix}`);
            const blank = await createBroker(page, owned, `reb-profile-blank-${suffix}`);
            await saveOperatingProfile(page, known, {profile_version: 1, order_modes: [rule(EUR, '2'), rule(USD, '3')]});
            await commitTransactions(
                page,
                [known, blank].map((brokerId) => ({broker_id: brokerId, type: 'DEPOSIT', date: daysAgoIso(12), cash: {code: EUR, amount: '1000'}, description: `reb-profile deposit ${suffix}`})),
                'deposit on both Brokers',
            );
            const before = await readOperatingProfile(page, known);
            expect(euroBuyFee(before), 'the seeded euro fee').toBe(2);
            expect(await readOperatingProfile(page, blank), 'the second Broker has no profile').toBeNull();
            return {known, blank, before};
        });

        const {planner} = await openRebalancer(page);
        await test.step('Scenario → Liquidity → Brokers: both Brokers copied with their cash', async () => {
            await chooseCurrency(planner.getByTestId(`${PREFIX}-scenario`), `${PREFIX}-scenario-currency`, EUR);
            await continueTo(planner, PREFIX, 'liquidity');
            await copyCash(page, planner, [seeded.known, seeded.blank]);
            await continueTo(planner, PREFIX, 'brokers');
        });

        await test.step('a currency already in the profile is announced as updated, and only it changes', async () => {
            await saveEuroFee(page, planner, seeded.known, '4', 'updated');
            const after = await readOperatingProfile(page, seeded.known);
            expect(euroBuyFee(after), 'the new euro fee is stored').toBe(4);
            const dollars = (profile: StoredProfile | null) => profile?.order_modes.find((mode) => mode.currency === USD);
            expect(dollars(after), 'the dollar rule is as it was').toEqual(dollars(seeded.before));
        });

        await test.step('a currency the profile does not have is announced as created, and written', async () => {
            await saveEuroFee(page, planner, seeded.blank, '6', 'created');
            const after = await readOperatingProfile(page, seeded.blank);
            expect(after?.order_modes.map((mode) => mode.currency)).toEqual([EUR]);
            expect(euroBuyFee(after)).toBe(6);
        });
    });
});
