// @vitest-environment jsdom
/**
 * DetailSignalsPanel — component test (Vitest + jsdom), FE5c, shared by the two detail pages since FS-D5.
 *
 * The foldable frame of a detail page's signals. Folded, it renders neither its panel nor the section the page puts
 * inside it (its children); its toggle unfolds it. The page keeps `open` with a binding — it reads it, and opens the
 * panel itself to configure a signal — so the binding is followed both ways, through a host that binds it as the page
 * does (`$test/harness/DetailSignalsPanelHarness.svelte`). The test ids follow `idPrefix`: each page keeps its own.
 */
import {beforeAll, describe, expect, it} from 'vitest';
import {createRawSnippet} from 'svelte';
import {fireEvent, render, screen, setupI18n, within} from '$test/component';
import Host from '$test/harness/DetailSignalsPanelHarness.svelte';
import DetailSignalsPanel from './DetailSignalsPanel.svelte';

/** The page's signals section, as a stand-in the test owns. */
const signalsSection = createRawSnippet(() => ({render: () => '<div data-testid="probe-signals-section">signals</div>'}));

describe.each(['asset', 'fx'] as const)('DetailSignalsPanel on the %s page: folded, no panel and no children; its toggle unfolds it; open is bound both ways', (idPrefix) => {
    const toggleId = `${idPrefix}-detail-signals-toggle`;
    const panelId = `${idPrefix}-detail-signals-panel`;

    function expectUnfolded(): void {
        expect(screen.getByTestId(toggleId)).toHaveAttribute('aria-expanded', 'true');
        expect(within(screen.getByTestId(panelId)).getByTestId('probe-signals-section')).toBeInTheDocument();
    }

    function expectFolded(): void {
        expect(screen.getByTestId(toggleId)).toHaveAttribute('aria-expanded', 'false');
        expect(screen.queryByTestId(panelId)).toBeNull();
        expect(screen.queryByTestId('probe-signals-section')).toBeNull();
    }

    beforeAll(async () => {
        await setupI18n();
    });

    it('carries the page’s own test ids on its header', () => {
        render(DetailSignalsPanel, {props: {idPrefix, open: false, children: signalsSection}});

        expect(within(screen.getByTestId(`${idPrefix}-detail-signals-header`)).getByTestId(toggleId)).toBeInTheDocument();
    });

    it('renders neither its panel nor its children while folded', () => {
        render(DetailSignalsPanel, {props: {idPrefix, open: false, children: signalsSection}});

        expectFolded();
    });

    it('renders its children inside its panel while unfolded', () => {
        render(DetailSignalsPanel, {props: {idPrefix, open: true, children: signalsSection}});

        expectUnfolded();
    });

    it('unfolds on a click of its toggle, and folds on the next one', async () => {
        render(DetailSignalsPanel, {props: {idPrefix, open: false, children: signalsSection}});

        await fireEvent.click(screen.getByTestId(toggleId));
        expectUnfolded();

        await fireEvent.click(screen.getByTestId(toggleId));
        expectFolded();
    });

    it('binds open: the host sees its toggle, and the panel follows the host', async () => {
        render(Host, {props: {idPrefix}});
        expect(screen.getByTestId('probe-signals-open')).toHaveTextContent('false');

        await fireEvent.click(screen.getByTestId(toggleId));
        expect(screen.getByTestId('probe-signals-open')).toHaveTextContent('true');
        expectUnfolded();

        await fireEvent.click(screen.getByTestId('probe-signals-host-toggle'));
        expect(screen.getByTestId('probe-signals-open')).toHaveTextContent('false');
        expectFolded();

        await fireEvent.click(screen.getByTestId('probe-signals-host-toggle'));
        expect(screen.getByTestId('probe-signals-open')).toHaveTextContent('true');
        expectUnfolded();
    });
});
