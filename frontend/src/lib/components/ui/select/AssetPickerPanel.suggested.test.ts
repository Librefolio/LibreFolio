// @vitest-environment jsdom
/**
 * AssetPickerPanel `mode="single"`, what the import's review step needs from it (FS-B6), beside
 * `AssetPickerPanel.test.ts`: the caller's proposed assets (`suggestedIds`) lead the list, each with its
 * badge and the badge's explanation; the foot action keeps a test id of the caller's choosing; and an open
 * list consumes its Escape, so the modal around the picker stays open.
 *
 * Conventions, the suite's own: invented fixtures, strings asserted are the ones handed in, no class is a
 * selector, lookups are scoped to the instance.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import type {ComponentProps} from 'svelte';

import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import {longPress, touch} from '$test/longPress';
import AssetPickerInModalHarness from '$test/harness/AssetPickerInModalHarness.svelte';
import AssetPickerPanel from './AssetPickerPanel.svelte';
import type {PickerAsset} from './assetPicker';

vi.mock('$lib/stores/reference/currencyStore', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/stores/reference/currencyStore')>()),
    ensureCurrenciesLoaded: vi.fn(async () => {}),
}));

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
});

function asset(id: number, name: string, overrides: Partial<PickerAsset> = {}): PickerAsset {
    return {id, display_name: name, currency: 'EUR', asset_type: 'ETF', icon_url: null, active: true, identifier_isin: null, identifier_ticker: null, identifier_other: null, ...overrides};
}

const ASSETS: readonly PickerAsset[] = [asset(1, 'Alpha Fund'), asset(2, 'Beta Fund'), asset(3, 'Gamma Fund'), asset(4, 'Delta Fund')];

const HINT = 'probe: matched by ISIN';
const PROPOSALS = [
    {id: 4, badge: 'probe-hint-4'},
    {id: 3, badge: 'probe-hint-3', badgeTooltip: HINT},
];

const TEST_ID = 'proposals';

function mount(extra: Partial<ComponentProps<typeof AssetPickerPanel>> = {}) {
    const onchange = vi.fn();
    render(AssetPickerPanel, {props: {mode: 'single', assets: ASSETS, blockedLabel: '', testId: TEST_ID, onchange, ...extra}});
    return {onchange};
}

const root = (): HTMLElement => screen.getByTestId(TEST_ID);
const trigger = (): HTMLElement => within(root()).getByTestId(`${TEST_ID}-trigger`);
const choice = (id: number): HTMLElement => within(root()).getByTestId(`search-select-option-${id}`);

async function open(): Promise<HTMLInputElement> {
    await fireEvent.click(trigger());
    return within(root()).getByTestId(`${TEST_ID}-search`) as HTMLInputElement;
}

/** The option and section-title ids in screen order. */
function order(): string[] {
    return within(root())
        .queryAllByTestId(/^search-select-(option|header)-/)
        .map((element) => (element.getAttribute('data-testid') ?? '').replace('search-select-', ''));
}

describe('AssetPickerPanel single: the proposed assets (`suggestedIds`)', () => {
    it('lead the list in the catalogue order, not in the order of the proposals', async () => {
        mount({suggestedIds: PROPOSALS});
        await open();

        expect(order()).toEqual(['option-3', 'option-4', 'option-1', 'option-2']);
    });

    it('lead above every section, and are not repeated inside it', async () => {
        const held = [asset(1, 'Alpha Fund', {held_by_me: true}), asset(2, 'Beta Fund', {held_by_me: true}), asset(3, 'Gamma Fund', {held_by_me: true})];
        mount({assets: held, suggestedIds: [{id: 3, badge: 'probe-hint-3'}]});
        await open();

        expect(order()).toEqual(['option-3', 'header-__section:scope-own', 'option-1', 'option-2']);
    });

    it('wear their badge, and no other row has one', async () => {
        mount({suggestedIds: PROPOSALS});
        await open();

        expect(choice(3)).toHaveTextContent('probe-hint-3');
        expect(choice(4)).toHaveTextContent('probe-hint-4');
        expect(choice(1)).not.toHaveTextContent(/probe-hint/);
    });

    it('a click on the badge chooses the option (the tooltip is part of the row)', async () => {
        const {onchange} = mount({suggestedIds: PROPOSALS});
        await open();

        await fireEvent.click(within(choice(3)).getByText('probe-hint-3'));
        expect(onchange).toHaveBeenCalledExactlyOnceWith(3);
    });

    it('a long press shows the explanation and chooses nothing; a tap chooses; it is the option description', async () => {
        const {onchange} = mount({suggestedIds: PROPOSALS});
        const search = await open();
        const option = choice(3);

        expect(await longPress(option)).toContain(HINT);
        expect(onchange).not.toHaveBeenCalled();
        expect(option).toHaveAccessibleDescription(HINT);
        // The arrows leave the focus in the search: it points at the option they stand on, which carries the hint.
        const highlighted = root().querySelector<HTMLElement>('[data-highlighted="true"]')!;
        expect(search.getAttribute('aria-activedescendant')).toBe(highlighted.id);
        // Tab reaches the option itself, and shows the hint.
        await fireEvent.keyDown(document, {key: 'Tab'});
        option.focus();
        await waitFor(() => expect(document.querySelector('[role="tooltip"]')?.textContent).toBe(HINT));
        touch(option, 'pointerdown');
        touch(option, 'pointerup');
        await fireEvent.click(option);
        expect(onchange).toHaveBeenCalledExactlyOnceWith(3);
    });
});

describe('AssetPickerPanel single: the foot action’s test id', () => {
    it('is `{testId}-create-new` unless the caller names another', async () => {
        const onCreateNew = vi.fn();
        mount({createLabel: 'probe: create', onCreateNew});
        await open();
        expect(within(root()).getByTestId(`${TEST_ID}-create-new`)).toBeInTheDocument();
        cleanup();

        mount({createLabel: 'probe: create', onCreateNew, createTestId: 'search-select-create-new'});
        await open();
        await fireEvent.click(within(root()).getByTestId('search-select-create-new'));
        expect(onCreateNew).toHaveBeenCalledOnce();
    });
});

describe('AssetPickerPanel single inside a modal: Escape closes the list, not the modal', () => {
    function mountInModal() {
        const onRequestClose = vi.fn();
        render(AssetPickerInModalHarness, {props: {assets: ASSETS, onRequestClose}});
        const picker = screen.getByTestId('modal-picker');
        const pickerTrigger = within(picker).getByTestId('modal-picker-trigger');
        return {onRequestClose, picker, pickerTrigger};
    }

    it('from the search box', async () => {
        const {onRequestClose, picker, pickerTrigger} = mountInModal();
        await fireEvent.click(pickerTrigger);

        await fireEvent.keyDown(within(picker).getByTestId('modal-picker-search'), {key: 'Escape'});

        expect(pickerTrigger).toHaveAttribute('aria-expanded', 'false');
        expect(onRequestClose).not.toHaveBeenCalled();
    });

    it('from a row and from the trigger, while the list is open', async () => {
        const {onRequestClose, picker, pickerTrigger} = mountInModal();
        await fireEvent.click(pickerTrigger);
        await fireEvent.keyDown(within(picker).getByTestId('search-select-option-1'), {key: 'Escape'});
        expect(pickerTrigger).toHaveAttribute('aria-expanded', 'false');

        await fireEvent.click(pickerTrigger);
        await fireEvent.keyDown(pickerTrigger, {key: 'Escape'});
        expect(pickerTrigger).toHaveAttribute('aria-expanded', 'false');
        expect(onRequestClose).not.toHaveBeenCalled();
    });

    it('leaves a closed picker’s Escape to the modal', async () => {
        const {onRequestClose, pickerTrigger} = mountInModal();

        await fireEvent.keyDown(pickerTrigger, {key: 'Escape'});

        expect(onRequestClose).toHaveBeenCalledOnce();
    });
});
