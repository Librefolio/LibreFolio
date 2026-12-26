// @vitest-environment jsdom
/**
 * SchedulerConfigModal — component test (Vitest + jsdom).
 *
 * The dialog that decides when the scheduler runs: a polling frequency, a set of
 * history-sync times, the weekdays it runs on, a lookback horizon, and the IANA
 * timezone that defines those local wall-clock times. Times are stored exactly
 * as shown; the backend converts each local slot when deciding whether it is due.
 *
 * Why a component test. The interesting half of this file is local state:
 * duplicate times must be swallowed, a last weekday must refuse to switch off,
 * timezone changes must warn without mutating visible chips, and failed saves
 * must keep the dialog open. An E2E can reach the happy save; it cannot cover
 * those branches without changing global settings that every other test reads.
 *
 * On not asserting translated text. `$lib/i18n` is mocked with an identity
 * translator, so `$_('settings.global.scheduler.historyDaysMon')` renders as
 * that literal key. Assertions name keys, never sentences.
 *
 * On not asserting CSS. Day selection is read from `aria-pressed` or from the
 * saved `days` payload, never from visual classes.
 *
 * Changing the timezone changes schedule semantics, not chip digits. A warning
 * appears because the same local HH:MM now maps to a different UTC instant.
 */
import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {readable} from 'svelte/store';
import {tick} from 'svelte';
import {cleanup, fireEvent, render, screen, waitFor, within} from '$test/component';

vi.mock('$lib/i18n', () => ({DEFAULT_LOCALE: 'en', SUPPORTED_LOCALES: ['en'], _: readable((key: string, opts?: {values?: Record<string, unknown>}) => (opts?.values ? `${key} ${Object.values(opts.values).join(' ')}` : key))}));

const REMOVE = 'settings.global.scheduler.historyTimesRemove';
vi.mock('$lib/api', () => ({zodiosApi: {axios: {patch: vi.fn()}}}));
vi.mock('$lib/stores/app/notify.svelte', () => ({notify: vi.fn()}));

import SchedulerConfigModal from './SchedulerConfigModal.svelte';
import {zodiosApi} from '$lib/api';
import {notify} from '$lib/stores/app/notify.svelte';

const patch = vi.mocked(zodiosApi.axios.patch);
const notified = vi.mocked(notify);

/** −05:00 all year, and spelled the same in the picker's list as in ICU. */
const BOGOTA = 'America/Bogota';

const DEFAULTS = {
    frequency: 10,
    times: '09:00,17:30',
    days: 'mon,wed',
    horizon: 14,
};

interface Mounted {
    onsave: ReturnType<typeof vi.fn>;
    rerender: (props: Record<string, unknown>) => Promise<void>;
    container: HTMLElement;
}

function mount(overrides: Record<string, unknown> = {}): Mounted {
    const onsave = vi.fn();
    const result = render(SchedulerConfigModal, {
        open: true,
        serverTz: 'UTC',
        serverNowUtc: '2026-01-15 12:00:00',
        schedulerTimezone: 'UTC',
        currentValues: {...DEFAULTS},
        onsave,
        ...overrides,
    });
    return {onsave, rerender: result.rerender as Mounted['rerender'], container: result.container};
}

/** The time chips, in DOM order, read off the accessible name of their × button. */
function slots(): string[] {
    return screen.queryAllByRole('button', {name: new RegExp(`^${REMOVE} `)}).map((b) => (b.getAttribute('aria-label') ?? '').replace(`${REMOVE} `, ''));
}

function saveButton(): HTMLElement {
    return screen.getByTestId('scheduler-config-save');
}

function timeInput(): HTMLElement {
    return screen.getByTestId('scheduler-config-time-input');
}

function frequencyInput(): HTMLElement {
    return screen.getByLabelText('settings.global.scheduler.currentPriceFreqLabel');
}

function horizonInput(): HTMLElement {
    return within(screen.getByTestId('scheduler-config-horizon')).getByRole('spinbutton');
}

function tzSearchInput(): HTMLElement {
    return within(screen.getByTestId('scheduler-config-timezone')).getByRole('textbox');
}

function dayButton(day: string): HTMLElement {
    const label = `settings.global.scheduler.historyDays${day.charAt(0).toUpperCase()}${day.slice(1)}`;
    return screen.getByRole('button', {name: label});
}

/** The body of the single PATCH the modal sends, as a key → value map. */
function savedKeys(): Record<string, string> {
    expect(patch).toHaveBeenCalledOnce();
    const [url, body] = patch.mock.calls[0] as [string, {items: {key: string; value: string}[]}];
    expect(url).toBe('/api/v1/settings/global/bulk');
    return Object.fromEntries(body.items.map((i) => [i.key, i.value]));
}

/** Types into the `type="time"` field and lets Svelte's binding read it back. */
async function typeTime(value: string): Promise<void> {
    await fireEvent.input(timeInput(), {target: {value}});
}

beforeEach(() => {
    patch.mockReset();
    patch.mockResolvedValue({data: {}} as never);
    notified.mockReset();
});

afterEach(() => {
    cleanup();
    vi.useRealTimers();
});

describe('opening', () => {
    it('loads the values it was given', () => {
        mount();

        expect(slots()).toEqual(['09:00', '17:30']);
        expect(frequencyInput()).toHaveValue(10);
        expect(horizonInput()).toHaveValue(14);
        expect(tzSearchInput()).toHaveAttribute('placeholder', 'UTC');
    });

    it('leaves the form alone when the parent re-renders while it is already open', async () => {
        // `currentValues` is an inline object literal at the call site, so it is
        // a new reference on every parent render. `untrack` plus the `wasOpen`
        // latch is what stops that from wiping out what the user has typed.
        const m = mount();
        await fireEvent.input(frequencyInput(), {target: {value: '42'}});

        await m.rerender({currentValues: {frequency: 999, times: '01:00', days: 'sun', horizon: 7}});

        expect(frequencyInput()).toHaveValue(42);
        expect(slots()).toEqual(['09:00', '17:30']);
    });

    it('re-reads the values on the next open, so a cancelled edit does not survive', async () => {
        const m = mount();
        await fireEvent.input(frequencyInput(), {target: {value: '42'}});
        await fireEvent.click(screen.getByTestId('scheduler-config-cancel'));

        await m.rerender({open: true, currentValues: {frequency: 30, times: '06:15', days: 'fri', horizon: 90}});

        expect(frequencyInput()).toHaveValue(30);
        expect(slots()).toEqual(['06:15']);
        expect(horizonInput()).toHaveValue(90);
    });

    it('starts with no times and no days when the stored strings are empty', () => {
        mount({currentValues: {...DEFAULTS, times: '', days: ''}});

        expect(slots()).toEqual([]);
        expect(saveButton()).toBeDisabled();
    });

    it('drops the empty segments a trailing comma leaves behind', () => {
        mount({currentValues: {...DEFAULTS, times: '09:00,,17:30,'}});

        expect(slots()).toEqual(['09:00', '17:30']);
    });

    it('accepts the days in any case and with stray spaces', () => {
        mount({currentValues: {...DEFAULTS, days: ' MON , Tue '}});

        // Read through the payload, since selection has no accessible state.
        return fireEvent.click(saveButton()).then(async () => {
            await waitFor(() => expect(patch).toHaveBeenCalled());
            expect(savedKeys().scheduler_history_sync_days).toBe('mon,tue');
        });
    });

    it('falls back to UTC when none is configured', () => {
        mount({schedulerTimezone: ''});

        expect(tzSearchInput()).toHaveAttribute('placeholder', 'UTC');
    });

    it('shows a dash instead of a blank when the server clock is unknown', () => {
        mount({serverNowUtc: ''});

        expect(screen.getByText(/settings\.global\.scheduler\.serverUtc/)).toHaveTextContent('—');
    });
});

describe('time slots', () => {
    it('adds one, normalised to HH:MM, and clears the field', async () => {
        mount({currentValues: {...DEFAULTS, times: ''}});

        await typeTime('09:30:45');
        await fireEvent.click(screen.getByTestId('scheduler-config-time-add'));

        expect(slots()).toEqual(['09:30']);
        expect(timeInput()).toHaveValue('');
    });

    it('keeps the list in order however it is filled', async () => {
        mount({currentValues: {...DEFAULTS, times: ''}});

        for (const t of ['22:00', '06:00', '13:45']) {
            await typeTime(t);
            await fireEvent.click(screen.getByTestId('scheduler-config-time-add'));
        }

        expect(slots()).toEqual(['06:00', '13:45', '22:00']);
    });

    it('swallows a duplicate instead of listing it twice', async () => {
        mount();

        await typeTime('09:00');
        await fireEvent.click(screen.getByTestId('scheduler-config-time-add'));

        expect(slots()).toEqual(['09:00', '17:30']);
        // The field is cleared either way — the add is a no-op, not a refusal.
        expect(timeInput()).toHaveValue('');
    });

    it('will not add while the field is empty', async () => {
        mount();
        const add = screen.getByTestId('scheduler-config-time-add');

        expect(add).toBeDisabled();
        await fireEvent.click(add);

        expect(slots()).toEqual(['09:00', '17:30']);
    });

    it('adds on Enter', async () => {
        mount({currentValues: {...DEFAULTS, times: ''}});

        await typeTime('08:15');
        await fireEvent.keyDown(timeInput(), {key: 'Enter'});

        expect(slots()).toEqual(['08:15']);
    });

    it('ignores Enter on an empty field', async () => {
        // The keyboard is the only way to reach `addTimeSlot`'s own `!newTime`
        // guard: the button that would otherwise call it is disabled.
        mount();

        await fireEvent.keyDown(timeInput(), {key: 'Enter'});

        expect(slots()).toEqual(['09:00', '17:30']);
    });

    it('ignores any other key', async () => {
        mount({currentValues: {...DEFAULTS, times: ''}});

        await typeTime('08:15');
        await fireEvent.keyDown(timeInput(), {key: 'a'});

        expect(slots()).toEqual([]);
    });

    it('removes the slot the user pointed at', async () => {
        mount();

        await fireEvent.click(screen.getByRole('button', {name: `${REMOVE} 09:00`}));

        expect(slots()).toEqual(['17:30']);
    });

    it('blocks the save once the last slot is gone', async () => {
        mount({currentValues: {...DEFAULTS, times: '09:00'}});

        await fireEvent.click(screen.getByRole('button', {name: `${REMOVE} 09:00`}));

        expect(slots()).toEqual([]);
        expect(saveButton()).toBeDisabled();
    });
});

describe('weekdays', () => {
    async function saveAndRead(): Promise<Record<string, string>> {
        await fireEvent.click(saveButton());
        await waitFor(() => expect(patch).toHaveBeenCalled());
        return savedKeys();
    }

    it('adds a day the user switches on', async () => {
        mount();

        await fireEvent.click(dayButton('fri'));

        expect((await saveAndRead()).scheduler_history_sync_days).toBe('mon,wed,fri');
    });

    it('drops a day the user switches off', async () => {
        mount();

        await fireEvent.click(dayButton('mon'));

        expect((await saveAndRead()).scheduler_history_sync_days).toBe('wed');
    });

    it('refuses to switch off the last remaining day', async () => {
        // Without this guard the modal would let the user reach a state its own
        // `canSave` calls invalid — a dialog that disables its only exit.
        mount({currentValues: {...DEFAULTS, days: 'mon'}});

        await fireEvent.click(dayButton('mon'));

        expect(saveButton()).toBeEnabled();
        expect((await saveAndRead()).scheduler_history_sync_days).toBe('mon');
    });

    it('still lets the last day be switched off once a second one is on', async () => {
        // The presence barrier for the refusal above: it must be about being
        // last, not about that particular button never working.
        mount({currentValues: {...DEFAULTS, days: 'mon'}});

        await fireEvent.click(dayButton('sat'));
        await fireEvent.click(dayButton('mon'));

        expect((await saveAndRead()).scheduler_history_sync_days).toBe('sat');
    });

    it('keeps the days in the week order, not the order they were clicked', async () => {
        mount({currentValues: {...DEFAULTS, days: 'sun'}});

        await fireEvent.click(dayButton('tue'));

        expect((await saveAndRead()).scheduler_history_sync_days).toBe('tue,sun');
    });
});

describe('what makes the save button live', () => {
    const cases: [string, Record<string, unknown>, boolean][] = [
        ['the values it opened with', {}, true],
        ['frequency at its minimum', {frequency: '1'}, true],
        ['frequency below its minimum', {frequency: '0'}, false],
        ['frequency at its maximum', {frequency: '1440'}, true],
        ['frequency above its maximum', {frequency: '1441'}, false],
        ['horizon at its minimum', {horizon: '1'}, true],
        ['horizon below its minimum', {horizon: '0'}, false],
        ['horizon at its maximum', {horizon: '365'}, true],
        ['horizon above its maximum', {horizon: '366'}, false],
    ];

    it.each(cases)('%s → %o leaves it %s', async (_name, edit, enabled) => {
        mount();

        if ('frequency' in edit) await fireEvent.input(frequencyInput(), {target: {value: edit.frequency}});
        if ('horizon' in edit) await fireEvent.input(horizonInput(), {target: {value: edit.horizon}});

        if (enabled) expect(saveButton()).toBeEnabled();
        else expect(saveButton()).toBeDisabled();
    });

    it('goes dead when the number field is emptied altogether', async () => {
        mount();

        await fireEvent.input(frequencyInput(), {target: {value: ''}});

        expect(saveButton()).toBeDisabled();
    });

    it('needs a time as well as a day', () => {
        mount({currentValues: {...DEFAULTS, times: ''}});
        expect(saveButton()).toBeDisabled();

        cleanup();
        mount({currentValues: {...DEFAULTS, days: ''}});
        expect(saveButton()).toBeDisabled();
    });
});

describe('saving', () => {
    it('sends the seven keys the backend expects, and nothing else', async () => {
        // Adapted by design in lot B6b (plan 68): the profile read adds its two keys,
        // at their defaults here because DEFAULTS carries no profile values.
        const m = mount();

        await fireEvent.click(saveButton());
        await waitFor(() => expect(patch).toHaveBeenCalled());

        expect(savedKeys()).toEqual({
            scheduler_current_price_frequency_minutes: '10',
            scheduler_history_sync_times: '09:00,17:30',
            scheduler_history_sync_days: 'mon,wed',
            scheduler_history_sync_horizon_days: '14',
            scheduler_timezone: 'UTC',
            scheduler_profile_read_times: '03:00',
            scheduler_profile_read_days: 'sat',
        });
        expect(m.onsave).toHaveBeenCalledOnce();
    });

    it('announces the save as a structured event, not only as a toast', async () => {
        mount();

        await fireEvent.click(saveButton());
        await waitFor(() => expect(notified).toHaveBeenCalled());

        const [event] = notified.mock.calls[0];
        expect(event.name).toBe('settings.scheduler.saved');
        expect(event.detail).toEqual({frequencyMinutes: 10, horizonDays: 14, timezone: 'UTC', times: 2});
        expect(event.toast?.variant).toBe('success');
    });

    it('closes itself on success', async () => {
        mount();

        await fireEvent.click(saveButton());

        await waitFor(() => expect(screen.queryByTestId('scheduler-config-modal')).toBeNull());
    });

    it('echoes the reason the backend gave and stays open', async () => {
        // The one place the component shows the server's own words: asserting
        // the sentence here is asserting that it was not swallowed.
        patch.mockRejectedValue({response: {data: {detail: 'scheduler_timezone is not a known zone'}}});
        mount();

        await fireEvent.click(saveButton());

        await waitFor(() => expect(screen.getByTestId('info-banner-error')).toBeInTheDocument());
        expect(screen.getByTestId('info-banner-error')).toHaveTextContent('scheduler_timezone is not a known zone');
        expect(screen.getByTestId('scheduler-config-modal')).toBeInTheDocument();
    });

    it('says the sentence of a validation list, never «[object Object]»', async () => {
        patch.mockRejectedValue({response: {data: {detail: [{loc: ['body', 'items'], msg: 'fake reason of the schedule', type: 'value_error'}]}}});
        mount();

        await fireEvent.click(saveButton());

        await waitFor(() => expect(screen.getByTestId('info-banner-error')).toHaveTextContent('fake reason of the schedule'));
        expect(screen.getByTestId('info-banner-error')).not.toHaveTextContent('[object Object]');
    });

    it('falls back to the transport error when the backend said nothing', async () => {
        patch.mockRejectedValue(new Error('Network Error'));
        mount();

        await fireEvent.click(saveButton());

        await waitFor(() => expect(screen.getByTestId('info-banner-error')).toHaveTextContent('Network Error'));
    });

    it('has something to say even for an error with no message at all', async () => {
        patch.mockRejectedValue({});
        mount();

        await fireEvent.click(saveButton());

        await waitFor(() => expect(screen.getByTestId('info-banner-error')).toHaveTextContent('Save failed'));
    });

    it('reports the failure as an event too', async () => {
        patch.mockRejectedValue(new Error('Network Error'));
        const m = mount();

        await fireEvent.click(saveButton());
        await waitFor(() => expect(notified).toHaveBeenCalled());

        const [event] = notified.mock.calls[0];
        expect(event.name).toBe('settings.scheduler.save.failed');
        expect(event.detail).toEqual({reason: 'Network Error'});
        expect(event.toast?.variant).toBe('error');
        expect(m.onsave).not.toHaveBeenCalled();
    });

    it('lets the user dismiss the error and try again', async () => {
        patch.mockRejectedValue(new Error('Network Error'));
        mount();
        await fireEvent.click(saveButton());
        await waitFor(() => expect(screen.getByTestId('info-banner-error')).toBeInTheDocument());

        await fireEvent.click(within(screen.getByTestId('info-banner-error')).getByTestId('info-banner-dismiss'));

        expect(screen.queryByTestId('info-banner-error')).toBeNull();
    });

    it('clears a stale error when it is opened again', async () => {
        patch.mockRejectedValue(new Error('Network Error'));
        const m = mount();
        await fireEvent.click(saveButton());
        await waitFor(() => expect(screen.getByTestId('info-banner-error')).toBeInTheDocument());

        await fireEvent.click(screen.getByTestId('scheduler-config-cancel'));
        await m.rerender({open: true});

        expect(screen.queryByTestId('info-banner-error')).toBeNull();
    });

    it('holds the button down for the whole round trip', async () => {
        let release!: () => void;
        patch.mockReturnValue(new Promise<never>((_r, rej) => (release = () => rej(new Error('Network Error')))) as never);
        mount();

        await fireEvent.click(saveButton());
        await tick();
        expect(saveButton()).toBeDisabled();

        release();
        await waitFor(() => expect(saveButton()).toBeEnabled());
    });

    it('does nothing at all when the form is invalid', async () => {
        mount({currentValues: {...DEFAULTS, times: ''}});

        await fireEvent.click(saveButton());
        await tick();

        expect(patch).not.toHaveBeenCalled();
    });
});

describe('the timezone picker', () => {
    it('opens on focus and offers a bounded list', async () => {
        mount();

        await fireEvent.focus(tzSearchInput());

        const list = within(screen.getByTestId('scheduler-config-timezone')).getAllByRole('option');
        expect(list.length).toBeGreaterThan(0);
        expect(list.length).toBeLessThanOrEqual(30);
    });

    it('filters on what is typed, case-insensitively', async () => {
        mount();
        await fireEvent.focus(tzSearchInput());

        await fireEvent.input(tzSearchInput(), {target: {value: 'bOgOtA'}});

        const zone = screen.getByTestId('scheduler-config-timezone');
        expect(within(zone).getByRole('option', {name: BOGOTA})).toBeInTheDocument();
        expect(within(zone).getAllByRole('option')).toHaveLength(1);
    });

    it('offers nothing when nothing matches', async () => {
        mount();
        await fireEvent.focus(tzSearchInput());

        await fireEvent.input(tzSearchInput(), {target: {value: 'Not/AZone'}});

        expect(within(screen.getByTestId('scheduler-config-timezone')).queryAllByRole('option')).toHaveLength(0);
    });

    it('takes the pick, clears the search, and closes', async () => {
        mount();
        await fireEvent.focus(tzSearchInput());
        await fireEvent.input(tzSearchInput(), {target: {value: 'bogota'}});

        await fireEvent.click(screen.getByRole('option', {name: BOGOTA}));

        expect(tzSearchInput()).toHaveValue('');
        expect(tzSearchInput()).toHaveAttribute('placeholder', BOGOTA);
        expect(within(screen.getByTestId('scheduler-config-timezone')).queryAllByRole('option')).toHaveLength(0);

        // Reopened, the list marks the zone in force as the selected option.
        await fireEvent.input(tzSearchInput(), {target: {value: 'bogota'}});
        await fireEvent.focus(tzSearchInput());
        expect(screen.getByRole('option', {name: BOGOTA})).toHaveAttribute('aria-selected', 'true');
    });

    it('waits 150 ms after blur before closing, so a click on an option still lands', async () => {
        vi.useFakeTimers();
        mount();
        await fireEvent.focus(tzSearchInput());
        const zone = screen.getByTestId('scheduler-config-timezone');
        expect(within(zone).getAllByRole('option').length).toBeGreaterThan(0);

        await fireEvent.blur(tzSearchInput());
        await vi.advanceTimersByTimeAsync(140);
        expect(within(zone).getAllByRole('option').length).toBeGreaterThan(0);

        await vi.advanceTimersByTimeAsync(20);
        expect(within(zone).queryAllByRole('option')).toHaveLength(0);
    });
});

describe('local scheduler slots', () => {
    it('shows stored local times unchanged in the chosen zone', () => {
        mount({schedulerTimezone: BOGOTA, currentValues: {...DEFAULTS, times: '09:00,17:30'}});

        expect(slots()).toEqual(['09:00', '17:30']);
    });

    it('saves the visible local times as stored scheduler times', async () => {
        mount({schedulerTimezone: BOGOTA});

        await fireEvent.click(saveButton());
        await waitFor(() => expect(patch).toHaveBeenCalled());

        expect(savedKeys().scheduler_history_sync_times).toBe('09:00,17:30');
        expect(savedKeys().scheduler_timezone).toBe(BOGOTA);
    });

    it('does not change midnight-crossing digits on open', () => {
        mount({schedulerTimezone: BOGOTA, currentValues: {...DEFAULTS, times: '23:00'}});

        expect(slots()).toEqual(['23:00']);
    });

    it('saves midnight-crossing digits as shown', async () => {
        mount({schedulerTimezone: BOGOTA, currentValues: {...DEFAULTS, times: '23:00'}});

        await fireEvent.click(saveButton());
        await waitFor(() => expect(patch).toHaveBeenCalled());

        expect(savedKeys().scheduler_history_sync_times).toBe('23:00');
    });

    it('does not convert newly added local times before saving', async () => {
        mount({schedulerTimezone: BOGOTA, currentValues: {...DEFAULTS, times: ''}});
        await typeTime('20:00');
        await fireEvent.click(screen.getByTestId('scheduler-config-time-add'));

        await fireEvent.click(saveButton());
        await waitFor(() => expect(patch).toHaveBeenCalled());

        expect(savedKeys().scheduler_history_sync_times).toBe('20:00');
    });

    it('keeps visible chips unchanged when the timezone changes and saves them as shown', async () => {
        mount({schedulerTimezone: 'UTC', currentValues: {...DEFAULTS, times: '09:00'}});
        expect(slots()).toEqual(['09:00']);
        expect(screen.queryByTestId('scheduler-timezone-change-warning')).toBeNull();

        await fireEvent.focus(tzSearchInput());
        await fireEvent.input(tzSearchInput(), {target: {value: 'bogota'}});
        await fireEvent.click(screen.getByRole('option', {name: BOGOTA}));

        expect(slots()).toEqual(['09:00']);
        expect(screen.getByTestId('scheduler-timezone-change-warning')).toBeInTheDocument();

        await fireEvent.click(saveButton());
        await waitFor(() => expect(patch).toHaveBeenCalled());

        expect(savedKeys().scheduler_history_sync_times).toBe('09:00');
    });

    it('warns on timezone change even when local time crosses a UTC day boundary', async () => {
        mount({schedulerTimezone: 'UTC', currentValues: {...DEFAULTS, times: '01:00'}});
        expect(slots()).toEqual(['01:00']);

        await fireEvent.focus(tzSearchInput());
        await fireEvent.input(tzSearchInput(), {target: {value: 'bogota'}});
        await fireEvent.click(screen.getByRole('option', {name: BOGOTA}));

        expect(slots()).toEqual(['01:00']);
        expect(screen.getByTestId('scheduler-timezone-change-warning')).toBeInTheDocument();

        await fireEvent.click(saveButton());
        await waitFor(() => expect(patch).toHaveBeenCalled());

        expect(savedKeys().scheduler_history_sync_times).toBe('01:00');
    });

    it('stores a rectangular local schedule, so weekdays and visible times stay paired', async () => {
        mount({schedulerTimezone: BOGOTA, currentValues: {...DEFAULTS, times: '02:00', days: 'mon'}});

        expect(slots()).toEqual(['02:00']);
        expect(dayButton('mon')).toHaveAttribute('aria-pressed', 'true');
        expect(dayButton('sun')).toHaveAttribute('aria-pressed', 'false');

        await fireEvent.click(saveButton());
        await waitFor(() => expect(patch).toHaveBeenCalled());

        expect(savedKeys().scheduler_history_sync_times).toBe('02:00');
        expect(savedKeys().scheduler_history_sync_days).toBe('mon');
    });
});

describe('dismissing', () => {
    it('closes on Cancel without writing anything', async () => {
        mount();

        await fireEvent.click(screen.getByTestId('scheduler-config-cancel'));

        expect(screen.queryByTestId('scheduler-config-modal')).toBeNull();
        expect(patch).not.toHaveBeenCalled();
    });

    it('closes on the header cross', async () => {
        mount();
        // The cross is the standard `CloseButton` (project 85): named `common.close`, so it is found by its name.
        const cross = within(screen.getByTestId('scheduler-config-modal')).getByRole('button', {name: 'common.close'});

        await fireEvent.click(cross);

        expect(screen.queryByTestId('scheduler-config-modal')).toBeNull();
    });

    it('renders nothing at all while closed', () => {
        mount({open: false});

        expect(screen.queryByTestId('scheduler-config-modal')).toBeNull();
    });
});

/**
 * Lot B6b (plan 68) — the third job, `profile_read`: a weekly read of the asset profiles from their enrichers, with
 * its own times and its own weekdays (`scheduler_profile_read_times`, `scheduler_profile_read_days`; backend B6,
 * defaults `03:00` and `sat`, an empty list refused).
 *
 * The section is `scheduler-config-profile-read`, after the horizon. Its lists are its own state: nothing done to
 * the history lists moves them, and nothing done to them moves the history lists. That is why each test below
 * asserts both sides — the list it touched changed, the other did not.
 *
 * Handles. The chips' × buttons are named `profileReadTimesRemove <slot>` (never `historyTimesRemove`, so `slots()`
 * keeps seeing only the history chips); the day buttons are `scheduler-profile-day-<day>` with `aria-pressed`, named
 * `profileReadDay <historyDays<Day> label>`, so `dayButton()` (exact accessible name) still finds exactly one button.
 * `currentValues.profileTimes` / `profileDays` are optional: a parent that passes neither gets the backend defaults.
 */
describe('the profile read (lot B6b)', () => {
    const PROFILE_REMOVE = 'settings.global.scheduler.profileReadTimesRemove';
    const PROFILE = {profileTimes: '03:00,21:30', profileDays: 'sat,sun'};
    const WEEK = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'];

    function profileSection(): HTMLElement {
        return screen.getByTestId('scheduler-config-profile-read');
    }

    /** The profile chips, in DOM order, read off the accessible name of their × button. */
    function profileSlots(): string[] {
        return screen.queryAllByRole('button', {name: new RegExp(`^${PROFILE_REMOVE} `)}).map((b) => (b.getAttribute('aria-label') ?? '').replace(`${PROFILE_REMOVE} `, ''));
    }

    function profileTimeInput(): HTMLElement {
        return screen.getByTestId('scheduler-profile-time-input');
    }

    function profileAdd(): HTMLElement {
        return screen.getByTestId('scheduler-profile-time-add');
    }

    async function typeProfileTime(value: string): Promise<void> {
        await fireEvent.input(profileTimeInput(), {target: {value}});
    }

    async function addProfileTime(value: string): Promise<void> {
        await typeProfileTime(value);
        await fireEvent.click(profileAdd());
    }

    function profileDay(day: string): HTMLElement {
        return screen.getByTestId(`scheduler-profile-day-${day}`);
    }

    /** The profile days switched on, in week order, read off `aria-pressed`. */
    function profileDays(): string[] {
        return WEEK.filter((d) => profileDay(d).getAttribute('aria-pressed') === 'true');
    }

    /** The history days switched on, in week order, read off `aria-pressed`. */
    function historyDays(): string[] {
        return WEEK.filter((d) => dayButton(d).getAttribute('aria-pressed') === 'true');
    }

    async function saveAndRead(): Promise<Record<string, string>> {
        await fireEvent.click(saveButton());
        await waitFor(() => expect(patch).toHaveBeenCalled());
        return savedKeys();
    }

    describe('opening', () => {
        it('has its own section, after the horizon', () => {
            mount();

            const horizon = screen.getByTestId('scheduler-config-horizon');
            expect(horizon.compareDocumentPosition(profileSection()) & Node.DOCUMENT_POSITION_FOLLOWING, 'the profile section follows the horizon').toBeTruthy();
            expect(within(profileSection()).getByTestId('scheduler-profile-time-input')).toHaveAttribute('type', 'time');
        });

        it('loads the profile values it was given, beside the history ones', () => {
            mount({currentValues: {...DEFAULTS, ...PROFILE}});

            expect(profileSlots()).toEqual(['03:00', '21:30']);
            expect(profileDays()).toEqual(['sat', 'sun']);
            expect(slots(), 'the history chips are their own').toEqual(['09:00', '17:30']);
            expect(historyDays(), 'the history days are their own').toEqual(['mon', 'wed']);
        });

        it('falls back to 03:00 on Saturday when the parent passes no profile values', () => {
            mount();

            expect(profileSlots()).toEqual(['03:00']);
            expect(profileDays()).toEqual(['sat']);
        });

        it('names each profile day after the history day label, so the history day buttons stay one per name', () => {
            mount();

            expect(profileDay('sat')).toHaveAttribute('aria-label', 'settings.global.scheduler.profileReadDay settings.global.scheduler.historyDaysSat');
            // getByRole throws on two matches: one history button per exact name, and not the profile one.
            expect(dayButton('sat')).not.toBe(profileDay('sat'));
        });

        it('names each profile chip with its own key, never the history one', () => {
            mount({currentValues: {...DEFAULTS, ...PROFILE}});

            expect(screen.getByRole('button', {name: `${PROFILE_REMOVE} 21:30`})).toBeInTheDocument();
            expect(screen.queryByRole('button', {name: `${REMOVE} 21:30`})).toBeNull();
        });

        it('leaves the profile values alone when the parent re-renders while it is already open', async () => {
            const m = mount({currentValues: {...DEFAULTS, ...PROFILE}});
            await addProfileTime('22:00');
            await fireEvent.click(profileDay('mon'));

            await m.rerender({currentValues: {...DEFAULTS, profileTimes: '12:00', profileDays: 'wed'}});

            expect(profileSlots()).toEqual(['03:00', '21:30', '22:00']);
            expect(profileDays()).toEqual(['mon', 'sat', 'sun']);
        });

        it('re-reads the profile values on the next open, so a cancelled edit does not survive', async () => {
            const m = mount({currentValues: {...DEFAULTS, ...PROFILE}});
            await addProfileTime('22:00');
            await fireEvent.click(screen.getByTestId('scheduler-config-cancel'));

            await m.rerender({open: true, currentValues: {...DEFAULTS, profileTimes: '04:15', profileDays: 'tue'}});

            expect(profileSlots()).toEqual(['04:15']);
            expect(profileDays()).toEqual(['tue']);
        });

        it('re-reads the defaults on the next open when the parent then passes no profile values', async () => {
            const m = mount({currentValues: {...DEFAULTS, ...PROFILE}});
            await fireEvent.click(screen.getByTestId('scheduler-config-cancel'));

            await m.rerender({open: true, currentValues: {...DEFAULTS}});

            expect(profileSlots()).toEqual(['03:00']);
            expect(profileDays()).toEqual(['sat']);
        });
    });

    describe('profile times', () => {
        it('adds one, normalised to HH:MM, kept in order, and clears the field — the history chips untouched', async () => {
            mount({currentValues: {...DEFAULTS, ...PROFILE}});

            await addProfileTime('22:15:40');
            expect(profileTimeInput()).toHaveValue('');
            await addProfileTime('01:00');

            expect(profileSlots()).toEqual(['01:00', '03:00', '21:30', '22:15']);
            expect(slots()).toEqual(['09:00', '17:30']);
        });

        it('swallows a duplicate and still clears the field', async () => {
            mount({currentValues: {...DEFAULTS, ...PROFILE}});

            await addProfileTime('03:00');

            expect(profileSlots()).toEqual(['03:00', '21:30']);
            expect(profileTimeInput()).toHaveValue('');
        });

        it('takes a time the history list already has: the two lists do not share a duplicate check', async () => {
            mount({currentValues: {...DEFAULTS, ...PROFILE}});

            await addProfileTime('09:00');

            expect(profileSlots()).toEqual(['03:00', '09:00', '21:30']);
            expect(slots()).toEqual(['09:00', '17:30']);
        });

        it('adds on Enter', async () => {
            mount({currentValues: {...DEFAULTS, ...PROFILE}});

            await typeProfileTime('05:45');
            await fireEvent.keyDown(profileTimeInput(), {key: 'Enter'});

            expect(profileSlots()).toEqual(['03:00', '05:45', '21:30']);
            expect(slots()).toEqual(['09:00', '17:30']);
        });

        it('is not reached by the history time input', async () => {
            mount({currentValues: {...DEFAULTS, ...PROFILE}});

            await typeTime('06:00');
            await fireEvent.click(screen.getByTestId('scheduler-config-time-add'));

            expect(slots()).toEqual(['06:00', '09:00', '17:30']);
            expect(profileSlots()).toEqual(['03:00', '21:30']);
        });

        it('removes the profile chip the user pointed at', async () => {
            mount({currentValues: {...DEFAULTS, ...PROFILE}});

            await fireEvent.click(screen.getByRole('button', {name: `${PROFILE_REMOVE} 21:30`}));

            expect(profileSlots()).toEqual(['03:00']);
            expect(slots()).toEqual(['09:00', '17:30']);
        });

        it('keeps a profile chip when the history chip with the same time is removed', async () => {
            mount({currentValues: {...DEFAULTS, times: '03:00,17:30', ...PROFILE}});

            await fireEvent.click(screen.getByRole('button', {name: `${REMOVE} 03:00`}));

            expect(slots()).toEqual(['17:30']);
            expect(profileSlots()).toEqual(['03:00', '21:30']);
        });
    });

    describe('profile days', () => {
        it('switches a profile day on and off without touching the history days', async () => {
            mount({currentValues: {...DEFAULTS, ...PROFILE}});

            await fireEvent.click(profileDay('mon'));
            expect(profileDays()).toEqual(['mon', 'sat', 'sun']);
            await fireEvent.click(profileDay('sun'));
            expect(profileDays()).toEqual(['mon', 'sat']);

            expect(historyDays()).toEqual(['mon', 'wed']);
        });

        it('is not reached by the history day buttons', async () => {
            mount({currentValues: {...DEFAULTS, ...PROFILE}});

            await fireEvent.click(dayButton('fri'));
            await fireEvent.click(dayButton('mon'));

            expect(historyDays()).toEqual(['wed', 'fri']);
            expect(profileDays()).toEqual(['sat', 'sun']);
        });

        it('refuses to switch off the last remaining profile day', async () => {
            mount();

            await fireEvent.click(profileDay('sat'));

            expect(profileDays()).toEqual(['sat']);
            expect(saveButton()).toBeEnabled();
        });

        it('still lets the last profile day be switched off once a second one is on', async () => {
            // The presence barrier for the refusal above: it is about being last.
            mount();

            await fireEvent.click(profileDay('sun'));
            await fireEvent.click(profileDay('sat'));

            expect(profileDays()).toEqual(['sun']);
        });

        it('guards each list on its own: a lone history day does not lock the profile days, nor the reverse', async () => {
            mount({currentValues: {...DEFAULTS, days: 'mon', profileTimes: '03:00', profileDays: 'sat,sun'}});

            await fireEvent.click(profileDay('sat'));
            expect(profileDays(), 'two profile days: one may go').toEqual(['sun']);
            await fireEvent.click(dayButton('mon'));
            expect(historyDays(), 'the lone history day stays').toEqual(['mon']);

            await fireEvent.click(dayButton('fri'));
            await fireEvent.click(dayButton('mon'));
            expect(historyDays(), 'two history days: one may go').toEqual(['fri']);
            await fireEvent.click(profileDay('sun'));
            expect(profileDays(), 'the lone profile day stays').toEqual(['sun']);
        });
    });

    describe('what the save needs', () => {
        it('blocks the save once the last profile time is gone', async () => {
            mount();
            expect(saveButton(), 'premise: the defaults are saveable').toBeEnabled();

            await fireEvent.click(screen.getByRole('button', {name: `${PROFILE_REMOVE} 03:00`}));

            expect(profileSlots()).toEqual([]);
            expect(saveButton()).toBeDisabled();
            await fireEvent.click(saveButton());
            await tick();
            expect(patch).not.toHaveBeenCalled();
        });

        it('blocks the save when the stored profile days are empty', () => {
            // An empty string is an empty list, as for the history days; only a missing value falls back to `sat`.
            mount({currentValues: {...DEFAULTS, profileDays: ''}});

            expect(profileDays()).toEqual([]);
            expect(saveButton()).toBeDisabled();
        });
    });

    describe('saving', () => {
        it('sends the edited profile times and days, while the history keys stay as they were', async () => {
            mount({currentValues: {...DEFAULTS, ...PROFILE}});

            await addProfileTime('01:00');
            await fireEvent.click(profileDay('mon'));
            await fireEvent.click(profileDay('sun'));

            const saved = await saveAndRead();
            expect(saved.scheduler_profile_read_times).toBe('01:00,03:00,21:30');
            expect(saved.scheduler_profile_read_days).toBe('mon,sat');
            expect(saved.scheduler_history_sync_times).toBe('09:00,17:30');
            expect(saved.scheduler_history_sync_days).toBe('mon,wed');
            expect(Object.keys(saved)).toHaveLength(7);
        });

        it('keeps the profile days in the week order, not the order they were clicked', async () => {
            mount({currentValues: {...DEFAULTS, profileTimes: '03:00', profileDays: 'sun'}});

            await fireEvent.click(profileDay('tue'));

            expect((await saveAndRead()).scheduler_profile_read_days).toBe('tue,sun');
        });

        it('keeps the saved event as it was: the history time count, no profile field', async () => {
            mount({currentValues: {...DEFAULTS, ...PROFILE}});
            await addProfileTime('01:00');

            await fireEvent.click(saveButton());
            await waitFor(() => expect(notified).toHaveBeenCalled());

            const [event] = notified.mock.calls[0];
            expect(event.name).toBe('settings.scheduler.saved');
            expect(event.detail).toEqual({frequencyMinutes: 10, horizonDays: 14, timezone: 'UTC', times: 2});
        });
    });
});
