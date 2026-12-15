// @vitest-environment jsdom
/**
 * DF-8h-6b: the value of a scheduled event is an exact decimal. The field was a native number input holding a float:
 * it ignored the app's locale, had no digit limit, and wrote 0.0000001 as `1e-7`, which `toString()` then sent to the
 * backend as the amount. Now the field keeps the decimal text (`ExactDecimalInput`, no cap on the decimal places), sends
 * it as typed, and refuses a value past the 15 significant digits the backend stores, as the transaction form does.
 * English UI on an en-US browser: the digits are typed.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';
import type {Mock} from 'vitest';

vi.hoisted(() => {
    vi.stubGlobal('navigator', {language: 'en-US', languages: ['en-US']});
});

import {fireEvent, render, screen, setupI18n} from '$test/component';
import ScheduledInvestmentEditor from './ScheduledInvestmentEditor.svelte';
import {deserializeEvents} from './scheduleSerialization';

beforeAll(async () => {
    await setupI18n();
});

function withEvent(amount: string): Record<string, unknown> {
    return {
        initial_value: {code: 'EUR', amount: '5000'},
        schedule: [{start_date: '2024-01-01', end_date: '2024-12-31', annual_rate: '0.0500', maturation_frequency: 'MONTHLY', generate_interest: false}],
        late_interest: null,
        asset_events: [{date: '2024-03-31', type: 'INTEREST', value: {code: 'EUR', amount}, notes: ''}],
    };
}

function mount(value: Record<string, unknown>) {
    const onchange = vi.fn();
    render(ScheduledInvestmentEditor, {value, onchange});
    return onchange;
}

function lastAmount(onchange: Mock): string | undefined {
    const payload = onchange.mock.calls.at(-1)?.[0] as {asset_events?: Array<{value: {amount: string}}>} | undefined;
    return payload?.asset_events?.[0]?.value.amount;
}

function field(): HTMLInputElement {
    return screen.getByTestId('schedule-event-value-0') as HTMLInputElement;
}

describe('ScheduledInvestmentEditor — an event value is an exact decimal (DF-8h-6b)', () => {
    it('a stored 0.0000001 reads 0.0000001 in its field, never 1e-7', () => {
        mount(withEvent('0.0000001'));
        expect(field().value).toBe('0.0000001');
    });

    it('a typed 0.00000012345 is sent as 0.00000012345, never in exponent form', async () => {
        const onchange = mount(withEvent('10'));
        await fireEvent.input(field(), {target: {value: '0.00000012345'}});
        expect(lastAmount(onchange)).toBe('0.00000012345');
    });

    it('a value past 15 significant digits is refused, and says so: the field is invalid, the reason under it, the payload keeps the last valid amount', async () => {
        const onchange = mount(withEvent('10'));
        await fireEvent.input(field(), {target: {value: '12.5'}});
        expect(lastAmount(onchange)).toBe('12.5');
        expect(field()).not.toHaveAttribute('aria-invalid', 'true');
        expect(screen.queryByTestId('schedule-event-value-significant-error-0')).toBeNull();

        await fireEvent.input(field(), {target: {value: '1.23456789012345678'}});
        expect(lastAmount(onchange)).toBe('12.5');
        expect(field()).toHaveAttribute('aria-invalid', 'true');
        expect(screen.getByTestId('schedule-event-value-significant-error-0')).toBeInTheDocument();
    });
});

describe('ScheduledInvestmentEditor — the field’s text is normalized before it is sent (DF-8h-6b)', () => {
    it('a decimal comma or a group separator reaches the payload as a canonical decimal: 0,5 → 0.5, 1,234.5 → 1234.5', async () => {
        const onchange = mount(withEvent('10'));
        await fireEvent.input(field(), {target: {value: '0,5'}});
        expect(lastAmount(onchange)).toBe('0.5');
        await fireEvent.input(field(), {target: {value: '1,234.5'}});
        expect(lastAmount(onchange)).toBe('1234.5');
    });

    it('a half-typed value (a lone minus, an empty field) never reaches the payload: it keeps the last decimal', async () => {
        const onchange = mount(withEvent('10'));
        await fireEvent.input(field(), {target: {value: '12.5'}});
        await fireEvent.input(field(), {target: {value: '-'}});
        expect(lastAmount(onchange)).toBe('12.5');
        await fireEvent.input(field(), {target: {value: ''}});
        expect(lastAmount(onchange)).toBe('12.5');
    });

    it('a refused value followed by a valid one shows no refusal any more', async () => {
        mount(withEvent('10'));
        await fireEvent.input(field(), {target: {value: '1.23456789012345678'}});
        expect(screen.getByTestId('schedule-event-value-significant-error-0')).toBeInTheDocument();
        await fireEvent.input(field(), {target: {value: '7'}});
        expect(screen.queryByTestId('schedule-event-value-significant-error-0')).toBeNull();
    });
});

describe('deserializeEvents — the value stays a decimal text (DF-8h-6b)', () => {
    it('a stored text is kept as it is; a number from an older payload becomes its shortest decimal', () => {
        expect(deserializeEvents([{value: {amount: '0.0000001', code: 'EUR'}}], '2024-09-01')[0].value).toBe('0.0000001');
        expect(deserializeEvents([{value: 1e-7, currency: 'EUR'}], '2024-09-01')[0].value).toBe('0.0000001');
        expect(deserializeEvents([{}], '2024-09-01')[0].value).toBe('0');
    });
});
