// @vitest-environment jsdom
/**
 * backupDownload — the date in the fallback file name (FE-B1, D0 duplicates).
 *
 * When the server sends no `Content-Disposition`, the saved file is named `<stem>_<today>.<format>`. «Today» is the
 * user's calendar day: the UTC day differs from it after midnight east of Greenwich (in Europe/Rome, from 00:00 to
 * 01:00 or 02:00) and before midnight west of it, and the file would carry yesterday's or tomorrow's date.
 *
 * The network is a local spy and the clock is a fake: nothing is owned in a database, and only the name handed to the
 * browser's download is asserted.
 */
import {afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {axiosInstance} from '$lib/api';

vi.mock('$lib/api', () => ({
    axiosInstance: {get: vi.fn()},
}));

import {downloadAssetBackup, downloadFxRatesBackup} from './backupDownload';

const get = vi.mocked(axiosInstance.get);

/** The file names the browser was asked to save, in order. */
const savedNames: string[] = [];

let previousTimeZone: string | undefined;

beforeAll(() => {
    previousTimeZone = process.env.TZ;
    process.env.TZ = 'Europe/Rome';
});

afterAll(() => {
    if (previousTimeZone === undefined) delete process.env.TZ;
    else process.env.TZ = previousTimeZone;
});

beforeEach(() => {
    savedNames.length = 0;
    get.mockReset();
    get.mockResolvedValue({data: new Blob(['x']), headers: {}});
    // jsdom has no object URLs and does not navigate on an anchor's click: record the name instead.
    URL.createObjectURL = vi.fn(() => 'blob:test');
    URL.revokeObjectURL = vi.fn();
    vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (this: HTMLAnchorElement) {
        savedNames.push(this.download);
    });
    vi.useFakeTimers({toFake: ['Date']});
});

afterEach(() => {
    vi.useRealTimers();
    vi.restoreAllMocks();
});

describe('backupDownload — the fallback name carries the local day (FE-B1)', () => {
    it.each([
        ['just after local midnight, still the day before in UTC', '2024-06-10T22:30:00Z', 'prices_asset-7_2024-06-11.csv'],
        ['mid-day, the same day everywhere (control)', '2024-06-10T10:00:00Z', 'prices_asset-7_2024-06-10.csv'],
    ])('asset prices, %s', async (_label, now, expected) => {
        vi.setSystemTime(new Date(now));
        await downloadAssetBackup(7, 'prices', 'csv');
        expect(savedNames).toEqual([expected]);
    });

    it('FX rates on New Year’s night: the new year, not the old one', async () => {
        vi.setSystemTime(new Date('2024-12-31T23:30:00Z'));
        await downloadFxRatesBackup('EUR', 'USD', 'json');
        expect(savedNames).toEqual(['rates_fx-EUR-USD_2025-01-01.json']);
    });

    it('the server’s own name wins over the fallback (control)', async () => {
        vi.setSystemTime(new Date('2024-06-10T22:30:00Z'));
        get.mockResolvedValue({data: new Blob(['x']), headers: {'content-disposition': 'attachment; filename="server_name.csv"'}});
        await downloadAssetBackup(7, 'events', 'csv');
        expect(savedNames).toEqual(['server_name.csv']);
    });
});
