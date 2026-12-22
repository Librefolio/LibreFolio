/**
 * «Download my data» in Profile, for real (release 1.5, lot PV-X1): the browser follows a plain link, the ZIP it saves
 * opens, and a broker taken out of it goes back in through the import wizard.
 *
 * - MYD-E-01: the press publishes `settings.profile.data.started` and saves `librefolio-<username>-<day>.zip`; the ZIP
 *   holds the README, the account and the broker's transactions and report, the report byte by byte.
 * - MYD-E-02: a second press at once is refused as «recent», with the wait in minutes, and saves nothing.
 * - MYD-E-03: `transactions.csv`, imported to a second broker with the wizard, reads the same operations, without a notice.
 *
 * One test in three steps, since the server allows one download every five minutes per user: a retry or a neighbour on a
 * shared account would be refused. So the account is this test's own, deleted at the end with its brokers.
 */
import {readFileSync} from 'node:fs';
import {inflateRawSync} from 'node:zlib';
import {expect, test} from '../fixtures/playwright';
import {eventSeq, waitForEvent, waitForSettled} from '../fixtures/app-events';
import {navigateTo} from '../fixtures/auth-helpers';
import {continueToReview, parseSelectedFile, selectBrokerFile} from '../fixtures/import-wizard';
import {createOwnedBroker, deleteDisposableUser, prepareOnboardingAccount, registerDisposableUser} from '../fixtures/onboarding-accounts';
import {openSettingsTab} from '../fixtures/settings-tabs';

const API = '/api/v1';
/** From a navigation to a settled page, and from a press to a saved file. */
const LOAD_MS = 20_000;
/** The reaction to a click on something already on screen. */
const UI_MS = 5_000;

const REPORT = ['date;type;quantity;amount;currency;description;ref;parent_ref', '2025-02-01;DEPOSIT;0;1000.00;EUR;=start;;', '2025-02-02;WITHDRAWAL;0;-100.00;EUR;out;w1;', '2025-02-02;FEE;0;-1.50;EUR;fee of out;;w1', ''].join('\n');

/** The files of a ZIP, read through its central directory (the entries are written with their size after the data). */
function unzip(archive: Buffer): Map<string, Buffer> {
    const end = archive.lastIndexOf(Buffer.from('PK\x05\x06', 'latin1'));
    expect(end, 'the ZIP is whole: its last record is there').toBeGreaterThan(0);
    const files = new Map<string, Buffer>();
    let at = archive.readUInt32LE(end + 16);
    for (let left = archive.readUInt16LE(end + 10); left > 0; left--) {
        const [size, nameLength, extraLength, commentLength, start] = [archive.readUInt32LE(at + 20), archive.readUInt16LE(at + 28), archive.readUInt16LE(at + 30), archive.readUInt16LE(at + 32), archive.readUInt32LE(at + 42)];
        const name = archive.toString('utf8', at + 46, at + 46 + nameLength);
        const data = start + 30 + archive.readUInt16LE(start + 26) + archive.readUInt16LE(start + 28);
        files.set(name, inflateRawSync(archive.subarray(data, data + size)));
        at += 46 + nameLength + extraLength + commentLength;
    }
    return files;
}

type Row = {date: string; type: string; cash: {code: string; amount: string} | null; description: string | null};
const read = (rows: Row[]) => rows.map((row) => [row.date, row.type, row.cash?.code, Number(row.cash?.amount), row.description].join('|')).sort();

test('MYD-E: my data saved as a ZIP, refused twice in a row, and a broker of it imported back', async ({page, request}) => {
    test.setTimeout(120_000);
    const user = await registerDisposableUser(request, 'mydata');
    const brokers: number[] = [];
    try {
        await prepareOnboardingAccount(page, user, []);
        const first = await createOwnedBroker(page, 'mydata', brokers);
        const upload = await page.request.post(`${API}/brokers/import/upload`, {multipart: {broker_id: String(first.id), file: {name: 'february.csv', mimeType: 'text/csv', buffer: Buffer.from(REPORT)}}});
        expect(upload.ok(), await upload.text()).toBe(true);
        const {file_id} = (await upload.json()) as {file_id: string};
        const parsed = await page.request.post(`${API}/brokers/import/files/${file_id}/parse`, {data: {plugin_code: 'broker_generic_csv', broker_id: first.id}});
        expect(parsed.ok(), await parsed.text()).toBe(true);
        const original = ((await parsed.json()) as {transactions: Row[]}).transactions;
        const commit = await page.request.post(`${API}/transactions/commit`, {data: {creates: original}});
        expect(commit.ok() && ((await commit.json()) as {committed: boolean}).committed, await commit.text()).toBe(true);

        const files = await test.step('MYD-E-01: the ZIP is saved and holds the data', async () => {
            await navigateTo(page, '/settings');
            await openSettingsTab(page, 'profile');
            await waitForSettled(page.getByTestId('profile-tab'), LOAD_MS);
            const since = await eventSeq(page);
            const [download] = await Promise.all([page.waitForEvent('download', {timeout: LOAD_MS}), page.getByTestId('personal-data-export-button').click()]);
            await waitForEvent(page, 'settings.profile.data.started', {since, timeout: UI_MS});
            expect(download.suggestedFilename()).toMatch(new RegExp(`^librefolio-${user.username}-\\d{4}-\\d{2}-\\d{2}\\.zip$`));
            const root = download.suggestedFilename().replace(/\.zip$/, '');
            const saved = unzip(readFileSync(await download.path()));
            for (const name of ['README.md', 'account/account.json', 'account/plugin_settings.json', `brokers/${first.name}/transactions.csv`, `brokers/${first.name}/reports.zip`]) {
                expect([...saved.keys()], name).toContain(`${root}/${name}`);
            }
            expect(
                unzip(saved.get(`${root}/brokers/${first.name}/reports.zip`)!)
                    .get('february.csv')
                    ?.toString(),
            ).toBe(REPORT);
            return saved.get(`${root}/brokers/${first.name}/transactions.csv`)!;
        });

        await test.step('MYD-E-02: another one at once is refused, with the wait', async () => {
            const started: string[] = [];
            page.on('download', (download) => started.push(download.suggestedFilename()));
            await page.getByTestId('personal-data-export-button').click();
            await expect(page.getByTestId('personal-data-export')).toHaveAttribute('data-refused', 'recent', {timeout: UI_MS});
            await expect(page.getByTestId('personal-data-export-refused')).toHaveAttribute('data-minutes', /^[1-5]$/);
            expect(started).toEqual([]);
        });

        await test.step('MYD-E-03: the broker goes back in through the wizard', async () => {
            const second = await createOwnedBroker(page, 'mydata-back', brokers);
            const back = await page.request.post(`${API}/brokers/import/upload`, {multipart: {broker_id: String(second.id), file: {name: 'transactions.csv', mimeType: 'text/csv', buffer: files}}});
            expect(back.ok(), await back.text()).toBe(true);
            const fileId = ((await back.json()) as {file_id: string}).file_id;
            await navigateTo(page, '/transactions');
            await waitForSettled(page.getByTestId('transactions-page'), LOAD_MS);
            await page.getByTestId('tx-import-button').click();
            const step1 = page.getByTestId('import-wizard-step1');
            await expect(step1).toBeVisible({timeout: UI_MS});
            await waitForSettled(step1, LOAD_MS);
            await page.getByTestId('import-wizard-next').click();
            await selectBrokerFile(page, {brokerId: second.id, fileId});
            const readBack = await parseSelectedFile(page, fileId);
            expect(readBack.plugin_code).toBe('broker_generic_csv');
            expect(readBack.warnings ?? []).toEqual([]);
            expect(read(readBack.transactions as Row[])).toEqual(read(original));
            await continueToReview(page, readBack);
        });
    } finally {
        await deleteDisposableUser(request, user, brokers);
    }
});
