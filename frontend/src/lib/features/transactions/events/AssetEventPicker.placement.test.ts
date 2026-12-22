// @vitest-environment jsdom
/**
 * Where the event picker puts its list, and the keys that close it (FS-P2: the picker moved onto `SelectPopover`,
 * which places it with the shared engine, `utils/layout/anchoredPlacement.ts`).
 *
 * The grid was written against the picker's own hand-made placement before the move: the snapshot is what the old
 * code answered, so a difference after the move is a parameter missing. The rules: 20 px from every edge of a
 * 1000 × 800 viewport; above when below is under 200 px and larger above; at least 240 px wide; the height between
 * 140 and 280 px. jsdom lays nothing out, so the trigger's box is stubbed (200 × 36 at each grid point) and so is
 * the list's (`PANEL_HEIGHT` high); the geometry is read from the list's inline style, and a list anchored by its
 * `bottom` edge is reported with the `top` its height gives.
 *
 * The keys: an open list consumes its Escape, from the trigger or from inside the list, so the transaction form's
 * modal around it stays open (the developer's decision, as the asset picker's); a closed list leaves Escape to the
 * page. The modal cases mount the real `ModalBase`, whose delegated handler is the one an Escape would reach.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import AssetEventPickerInModalHarness from '$test/harness/AssetEventPickerInModalHarness.svelte';

vi.mock('$lib/api', () => ({
    zodiosApi: {query_events_bulk_api_v1_assets_events_query_post: vi.fn(async () => ({items: [{events: []}]})), get_events_by_ids_api_v1_assets_events_get: vi.fn(async () => ({items: []}))},
    ApiError: class ApiError extends Error {},
    axiosInstance: {},
}));

vi.mock('$lib/features/transactions/transactionTypeStore', async () => {
    const {writable} = await import('svelte/store');
    return {ensureTypesLoaded: vi.fn(async () => undefined), getEventTypeEmoji: () => '·', typesVersion: writable(0)};
});

import AssetEventPicker from './AssetEventPicker.svelte';

const VIEWPORT = {width: 1000, height: 800};
const TRIGGER = {width: 200, height: 36};
const PANEL_HEIGHT = 180;
const TRIGGER_ID = 'tx-form-event-picker-trigger';
const PANEL_ID = 'tx-form-event-picker-dropdown';

/** Trigger tops: the top edge, the middle, the band where the side changes (below is under 200 px from 545), the bottom edge. */
const TOPS = [20, 300, 530, 544, 545, 560, 700, 760];
/** Trigger lefts: against the left edge, the middle, against the right edge. */
const LEFTS = [4, 300, 900];

let triggerAt = {left: 0, top: 0};

function rect(left: number, top: number, width: number, height: number): DOMRect {
    return {left, top, width, height, right: left + width, bottom: top + height, x: left, y: top, toJSON: () => ({})} as DOMRect;
}

/** The trigger, or the box whose first child is the trigger: either may be the anchor the list is measured against. */
function isAnchor(el: HTMLElement): boolean {
    return el.dataset.testid === TRIGGER_ID || (el.firstElementChild as HTMLElement | null)?.dataset?.testid === TRIGGER_ID;
}

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    vi.stubGlobal('innerWidth', VIEWPORT.width);
    vi.stubGlobal('innerHeight', VIEWPORT.height);
    vi.spyOn(HTMLElement.prototype, 'getBoundingClientRect').mockImplementation(function (this: HTMLElement) {
        if (isAnchor(this)) return rect(triggerAt.left, triggerAt.top, TRIGGER.width, TRIGGER.height);
        return rect(0, 0, 300, PANEL_HEIGHT);
    });
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
});

const px = (value: string): number | null => (value === '' ? null : Number.parseFloat(value));

/** The list's geometry on screen, as one line: side, top, left, width, max-height. */
function geometry(): string {
    const panel = screen.getByTestId(PANEL_ID);
    const top = px(panel.style.top);
    const bottom = px(panel.style.bottom);
    const panelTop = top ?? window.innerHeight - (bottom ?? 0) - PANEL_HEIGHT;
    const side = panelTop < triggerAt.top ? 'above' : 'below';
    return `${triggerAt.left},${triggerAt.top} → ${side} top=${panelTop} left=${panel.style.left} w=${panel.style.width} maxH=${panel.style.maxHeight}`;
}

function renderPicker() {
    render(AssetEventPicker, {props: {assetId: 7, txDate: '2024-06-10', value: null, onChange: vi.fn()}});
    return screen.getByTestId(TRIGGER_ID);
}

async function openAt(left: number, top: number): Promise<string> {
    triggerAt = {left, top};
    const trigger = renderPicker();
    await fireEvent.click(trigger);
    const line = geometry();
    cleanup();
    return line;
}

describe('AssetEventPicker — where the list opens', () => {
    it('keeps the old geometry over the grid', async () => {
        const lines: string[] = [];
        for (const top of TOPS) for (const left of LEFTS) lines.push(await openAt(left, top));
        expect(lines).toMatchInlineSnapshot(`
          [
            "4,20 → below top=60 left=20px w=240px maxH=280px",
            "300,20 → below top=60 left=300px w=240px maxH=280px",
            "900,20 → below top=60 left=740px w=240px maxH=280px",
            "4,300 → below top=340 left=20px w=240px maxH=280px",
            "300,300 → below top=340 left=300px w=240px maxH=280px",
            "900,300 → below top=340 left=740px w=240px maxH=280px",
            "4,530 → below top=570 left=20px w=240px maxH=214px",
            "300,530 → below top=570 left=300px w=240px maxH=214px",
            "900,530 → below top=570 left=740px w=240px maxH=214px",
            "4,544 → below top=584 left=20px w=240px maxH=200px",
            "300,544 → below top=584 left=300px w=240px maxH=200px",
            "900,544 → below top=584 left=740px w=240px maxH=200px",
            "4,545 → above top=361 left=20px w=240px maxH=280px",
            "300,545 → above top=361 left=300px w=240px maxH=280px",
            "900,545 → above top=361 left=740px w=240px maxH=280px",
            "4,560 → above top=376 left=20px w=240px maxH=280px",
            "300,560 → above top=376 left=300px w=240px maxH=280px",
            "900,560 → above top=376 left=740px w=240px maxH=280px",
            "4,700 → above top=516 left=20px w=240px maxH=280px",
            "300,700 → above top=516 left=300px w=240px maxH=280px",
            "900,700 → above top=516 left=740px w=240px maxH=280px",
            "4,760 → above top=576 left=20px w=240px maxH=280px",
            "300,760 → above top=576 left=300px w=240px maxH=280px",
            "900,760 → above top=576 left=740px w=240px maxH=280px",
          ]
        `);
    });

    it('stays above its trigger when the page scrolls (declared: the old list did not follow it)', async () => {
        triggerAt = {left: 300, top: 700};
        await fireEvent.click(renderPicker());
        triggerAt = {left: 300, top: 600};
        await fireEvent.scroll(window);
        expect(geometry()).toBe('300,600 → above top=416 left=300px w=240px maxH=280px');
    });
});

describe('AssetEventPicker — the keys', () => {
    it('Escape closes the open list and stops there (declared: before, it went on up and closed the modal too)', async () => {
        const outside = vi.fn<(event: KeyboardEvent) => void>();
        document.addEventListener('keydown', outside);
        try {
            const trigger = renderPicker();
            await fireEvent.click(trigger);
            expect(screen.getByTestId(PANEL_ID)).toBeInTheDocument();
            await fireEvent.keyDown(trigger, {key: 'Escape'});
            expect(screen.queryByTestId(PANEL_ID)).toBeNull();
            expect(trigger).toHaveAttribute('aria-expanded', 'false');
            expect(outside).not.toHaveBeenCalled();
        } finally {
            document.removeEventListener('keydown', outside);
        }
    });

    it('Escape with the list closed is left to the page', async () => {
        const outside = vi.fn<(event: KeyboardEvent) => void>();
        document.addEventListener('keydown', outside);
        try {
            const trigger = renderPicker();
            await fireEvent.keyDown(trigger, {key: 'Escape'});
            expect(outside).toHaveBeenCalledTimes(1);
        } finally {
            document.removeEventListener('keydown', outside);
        }
    });

    it('ArrowDown opens it, the arrows move the highlight, Enter picks', async () => {
        const onChange = vi.fn();
        render(AssetEventPicker, {props: {assetId: 7, txDate: '2024-06-10', value: 5, onChange}});
        const trigger = screen.getByTestId(TRIGGER_ID);
        await fireEvent.keyDown(trigger, {key: 'ArrowDown'});
        expect(screen.getByTestId(PANEL_ID)).toBeInTheDocument();
        await fireEvent.keyDown(trigger, {key: 'ArrowDown'});
        await fireEvent.keyDown(trigger, {key: 'Enter'});
        expect(onChange).toHaveBeenCalledWith(null);
        expect(screen.queryByTestId(PANEL_ID)).toBeNull();
    });
});

describe('AssetEventPicker inside a modal: Escape closes the list, not the modal', () => {
    function mountInModal() {
        const onRequestClose = vi.fn<() => void>();
        render(AssetEventPickerInModalHarness, {props: {onRequestClose, onCreateNew: vi.fn<() => void>()}});
        const panelOf = () => screen.getByTestId(PANEL_ID);
        return {onRequestClose, trigger: screen.getByTestId(TRIGGER_ID), panelOf};
    }

    it('from the trigger, and the next Escape closes the modal once', async () => {
        const {onRequestClose, trigger} = mountInModal();
        await fireEvent.click(trigger);

        await fireEvent.keyDown(trigger, {key: 'Escape'});
        expect(screen.queryByTestId(PANEL_ID)).toBeNull();
        expect(onRequestClose).not.toHaveBeenCalled();

        await fireEvent.keyDown(trigger, {key: 'Escape'});
        expect(onRequestClose).toHaveBeenCalledOnce();
    });

    it('from the days slider, with the focus back on the trigger', async () => {
        const {onRequestClose, trigger} = mountInModal();
        await fireEvent.click(trigger);
        const slider = within(screen.getByTestId('tx-form-event-slider')).getByRole('slider');
        slider.focus();

        await fireEvent.keyDown(slider, {key: 'Escape'});

        expect(screen.queryByTestId(PANEL_ID)).toBeNull();
        expect(trigger).toHaveAttribute('aria-expanded', 'false');
        expect(trigger).toHaveFocus();
        expect(onRequestClose).not.toHaveBeenCalled();
    });

    it('from an option and from the «new event» foot', async () => {
        const {onRequestClose, trigger, panelOf} = mountInModal();
        await fireEvent.click(trigger);
        const option = await within(panelOf()).findByRole('option');
        option.focus();
        await fireEvent.keyDown(option, {key: 'Escape'});
        expect(screen.queryByTestId(PANEL_ID)).toBeNull();
        expect(trigger).toHaveFocus();

        await fireEvent.click(trigger);
        const foot = within(panelOf()).getByTestId('tx-form-event-create-new');
        foot.focus();
        await fireEvent.keyDown(foot, {key: 'Escape'});
        expect(screen.queryByTestId(PANEL_ID)).toBeNull();
        expect(trigger).toHaveFocus();
        expect(onRequestClose).not.toHaveBeenCalled();
    });

    it('leaves a closed picker’s Escape to the modal', async () => {
        const {onRequestClose, trigger} = mountInModal();

        await fireEvent.keyDown(trigger, {key: 'Escape'});

        expect(onRequestClose).toHaveBeenCalledOnce();
    });
});
