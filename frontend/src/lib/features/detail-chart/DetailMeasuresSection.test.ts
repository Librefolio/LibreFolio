// @vitest-environment jsdom
/**
 * DetailMeasuresSection — component test (Vitest + jsdom), FE5c, shared by the two detail pages since FS-D5.
 *
 * The foldable frame of a detail page's measures. The page keeps the state and the measure panels; the frame publishes
 * the chart mode in `data-mode`, asks to fold or unfold with `ontoggle` — its toggle is a disclosure button, so a click,
 * Enter and Space reach it natively — and to add a measure with `onaddmeasure`. «Add measure» and the guide's icon sit
 * beside the toggle, never inside it, so their click never folds the section. The children, the page's measure panels,
 * always render: the page keeps their instances. The test ids follow `idPrefix`, and so does the guide page the icon
 * opens. Labels are translated, so nothing reads them.
 */
import {beforeAll, describe, expect, it, vi} from 'vitest';
import {createRawSnippet} from 'svelte';
import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import DetailMeasuresSection from './DetailMeasuresSection.svelte';

/** The page's measure panels, as a stand-in the test owns. */
const measurePanels = createRawSnippet(() => ({render: () => '<div data-testid="probe-measure-panels">measures</div>'}));

const PAGES = [
    {idPrefix: 'asset', guide: '/mkdocs/user/assets/detail/measures/'},
    {idPrefix: 'fx', guide: '/mkdocs/user/fx/detail/measures/'},
] as const;

describe.each(PAGES)('DetailMeasuresSection on the $idPrefix page: publishes the mode, asks to fold, adds a measure without folding', ({idPrefix, guide}) => {
    const sectionId = `${idPrefix}-detail-measures-section`;
    const toggleId = `${idPrefix}-detail-measures-toggle`;
    const addId = `${idPrefix}-detail-add-measure-btn`;

    /** The section in the price view, folded, with something to measure, and a spy for each callback. */
    function renderSection(overrides: {mode?: string; open?: boolean; canAddMeasure?: boolean} = {}) {
        const ontoggle = vi.fn();
        const onaddmeasure = vi.fn();
        const view = render(DetailMeasuresSection, {props: {idPrefix, mode: 'price', open: false, measureModeActive: false, canAddMeasure: true, ontoggle, onaddmeasure, children: measurePanels, ...overrides}});
        return {rerender: view.rerender, ontoggle, onaddmeasure};
    }

    beforeAll(async () => {
        await setupI18n();
    });

    it('publishes the chart mode it is given as data-mode', async () => {
        const {rerender} = renderSection({mode: 'price'});
        expect(screen.getByTestId(sectionId)).toHaveAttribute('data-mode', 'price');

        await rerender({mode: 'calendar-return'});

        expect(screen.getByTestId(sectionId)).toHaveAttribute('data-mode', 'calendar-return');
    });

    it('calls ontoggle on a click of its toggle', async () => {
        const {ontoggle, onaddmeasure} = renderSection();

        await fireEvent.click(screen.getByTestId(toggleId));

        expect(ontoggle).toHaveBeenCalledTimes(1);
        expect(onaddmeasure).not.toHaveBeenCalled();
    });

    it.each([false, true])('its toggle is a disclosure button whose aria-expanded follows open %s', (open) => {
        renderSection({open});
        const toggle = screen.getByTestId(toggleId);

        expect(toggle.tagName).toBe('BUTTON');
        expect(toggle).toHaveAttribute('aria-expanded', String(open));
    });

    it('shows the «measuring» badge only while measuring, inside the word, before the ▾, and keeps «Measures» as the name', async () => {
        const {rerender} = renderSection({open: true});
        expect(screen.queryByTestId(`${idPrefix}-detail-measures-active`)).toBeNull();

        await rerender({measureModeActive: true});

        const toggle = screen.getByTestId(toggleId);
        const badge = within(toggle).getByTestId(`${idPrefix}-detail-measures-active`);
        // With `spread` a Button's `badge` sits after the word, at the right edge: here it rides inside the word.
        expect(badge.closest('[data-lf-word]')).not.toBeNull();
        const chevron = toggle.querySelector('[data-lf-chevron]');
        expect(chevron, 'the disclosure draws its ▾').not.toBeNull();
        expect(badge.compareDocumentPosition(chevron as Element) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
        // The name stays the label alone: the badge's words are not part of it.
        const name = toggle.getAttribute('aria-label') ?? '';
        expect(name).not.toBe('');
        expect(name).not.toContain(badge.textContent?.trim() ?? '');
    });

    it('tells why «Add measure» is off (reason no-points), and its click neither adds nor folds (87 BTN-5b)', async () => {
        const {ontoggle, onaddmeasure} = renderSection({canAddMeasure: false});
        const addMeasure = screen.getByTestId(addId);
        expect(addMeasure).toBeDisabled();
        expect(addMeasure).toHaveAttribute('data-disabled-reason', 'no-points');

        await fireEvent.click(addMeasure);

        expect(onaddmeasure).not.toHaveBeenCalled();
        expect(ontoggle).not.toHaveBeenCalled();
    });

    it('calls onaddmeasure, and not ontoggle, on a click of «Add measure» beside the toggle', async () => {
        const {ontoggle, onaddmeasure} = renderSection({canAddMeasure: true});
        const addMeasure = screen.getByTestId(addId);
        expect(addMeasure).toBeEnabled();
        expect(screen.getByTestId(toggleId).contains(addMeasure)).toBe(false);

        await fireEvent.click(addMeasure);

        expect(onaddmeasure).toHaveBeenCalledTimes(1);
        expect(ontoggle).not.toHaveBeenCalled();
    });

    it('opens its page’s measures guide from the docs icon, without folding the section (RN-13, B1)', async () => {
        const open = vi.spyOn(window, 'open').mockReturnValue(null);
        const {ontoggle} = renderSection();
        const icon = screen.queryByTestId(`${idPrefix}-detail-measures-docs`);
        expect(icon, 'the measures header has no docs icon').not.toBeNull();
        expect(screen.getByTestId(toggleId).contains(icon)).toBe(false);

        await fireEvent.click(icon as HTMLElement);
        expect(await fireEvent.keyDown(icon as HTMLElement, {key: 'Enter'})).toBe(true);

        expect(open).toHaveBeenCalledWith(guide, '_blank', 'noopener');
        expect(ontoggle).not.toHaveBeenCalled();
        open.mockRestore();
    });

    it.each([false, true])('renders its children with open %s', (open) => {
        renderSection({open});

        expect(within(screen.getByTestId(sectionId)).getByTestId('probe-measure-panels')).toBeInTheDocument();
    });
});
