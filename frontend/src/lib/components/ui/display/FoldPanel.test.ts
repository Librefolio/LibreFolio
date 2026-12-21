// @vitest-environment jsdom
/**
 * FoldPanel — component test (Vitest + jsdom).
 *
 * A native `<details>` that starts closed. It publishes `data-open` and keeps its body mounted while closed, so what was
 * typed in it survives a fold (K-2, K-3).
 */
import {afterEach, describe, expect, it, vi} from 'vitest';
import {createRawSnippet, type ComponentProps} from 'svelte';
import {createSubscriber} from 'svelte/reactivity';
import {cleanup, fireEvent, render, screen, waitFor} from '$test/component';
import FoldPanel from './FoldPanel.svelte';

afterEach(cleanup);

const children = createRawSnippet(() => ({render: () => '<input data-testid="inside" />'}));

const panel = () => screen.getByTestId('fold') as HTMLDetailsElement;

describe('FoldPanel', () => {
    it('starts closed, and says so', () => {
        render(FoldPanel, {title: 'Advanced', testId: 'fold', children});

        expect(panel().open).toBe(false);
        expect(panel()).toHaveAttribute('data-open', 'false');
        expect(screen.getByTestId('fold-toggle')).toHaveTextContent('Advanced');
    });

    it('opens and closes from its title line, and data-open follows', async () => {
        render(FoldPanel, {title: 'Advanced', testId: 'fold', children});

        await fireEvent.click(screen.getByTestId('fold-toggle'));
        // jsdom does not toggle a <details> on a click: it is toggled as a browser does, through the attribute.
        panel().open = true;
        await fireEvent(panel(), new Event('toggle'));
        expect(panel()).toHaveAttribute('data-open', 'true');

        panel().open = false;
        await fireEvent(panel(), new Event('toggle'));
        expect(panel()).toHaveAttribute('data-open', 'false');
    });

    it('draws a count at the right of the title line when given, and nothing when not', () => {
        const {unmount} = render(FoldPanel, {title: 'Classes', testId: 'fold', children});
        expect(screen.queryByTestId('fold-count'), 'no count, no element').not.toBeInTheDocument();
        unmount();

        render(FoldPanel, {title: 'Classes', testId: 'fold', children, count: '1 of 6'});
        expect(screen.getByTestId('fold-count')).toHaveTextContent('1 of 6');
        expect(screen.getByTestId('fold-toggle'), 'the count is part of the title line').toContainElement(screen.getByTestId('fold-count'));
    });

    it('can start open, and keeps its body in the page while closed', () => {
        render(FoldPanel, {title: 'Advanced', testId: 'fold', children, open: true});
        expect(panel().open).toBe(true);
        cleanup();

        render(FoldPanel, {title: 'Advanced', testId: 'fold', children});
        expect(screen.getByTestId('inside'), 'the body stays mounted: a typed value survives a fold').toBeInTheDocument();
    });

    it('a control sits beside the title line, outside the fold, so it works while the panel is closed; none when not given', () => {
        const control = createRawSnippet(() => ({render: () => '<button data-testid="all">All</button>'}));
        const {unmount} = render(FoldPanel, {title: 'Classes', testId: 'fold', children, control});
        expect(panel().open).toBe(false);
        expect(panel(), 'not inside the folded details').not.toContainElement(screen.getByTestId('all'));
        expect(screen.getByTestId('fold-toggle')).toHaveClass('pr-[4.5rem]');
        unmount();

        render(FoldPanel, {title: 'Classes', testId: 'fold', children});
        expect(screen.queryByTestId('all')).toBeNull();
        expect(screen.getByTestId('fold-toggle')).toHaveClass('pr-3');
    });

    it('publishes no data-expanded in the default look, closed or open', () => {
        for (const open of [false, true]) {
            render(FoldPanel, {title: 'Advanced', testId: 'fold', children, open});
            expect(panel()).toHaveAttribute('data-open', String(open));
            expect(panel()).not.toHaveAttribute('data-expanded');
            expect(screen.getByTestId('fold-toggle')).not.toHaveAttribute('data-expanded');
            cleanup();
        }
    });

    it.each([
        {look: 'default', filled: false},
        {look: 'filled', filled: true},
    ])('lazy, $look look: the body is mounted only while the panel is open', async ({filled}) => {
        render(FoldPanel, {title: 'Advanced', testId: 'fold', children, filled, lazy: true});
        // The filled title line opens from state; the default look is toggled through the attribute, as above.
        const toggle = async () => {
            if (filled) return void (await fireEvent.click(screen.getByTestId('fold-toggle')));
            panel().open = !panel().open;
            await fireEvent(panel(), new Event('toggle'));
        };
        expect(screen.queryByTestId('inside')).not.toBeInTheDocument();

        await toggle();
        await waitFor(() => expect(screen.getByTestId('inside')).toBeInTheDocument());

        await toggle();
        await waitFor(() => expect(screen.queryByTestId('inside')).not.toBeInTheDocument());
        expect(panel()).toHaveAttribute('data-open', 'false');
    });
});

/** `bind:open` as a parent holds it: writing it invalidates the panel, as a parent's state would. */
function boundOpen(initial = false) {
    let current = initial;
    let update = () => {};
    const subscribe = createSubscriber((notify) => {
        update = notify;
        return () => {
            update = () => {};
        };
    });
    return {
        get value(): boolean {
            subscribe();
            return current;
        },
        set value(next: boolean) {
            if (next === current) return;
            current = next;
            update();
        },
    };
}

/** A filled panel whose `open` is bound to the returned state. */
function renderFilled(props: Partial<ComponentProps<typeof FoldPanel>> = {}, initial = false) {
    const open = boundOpen(initial);
    render(FoldPanel, {
        title: 'Advanced',
        testId: 'fold',
        filled: true,
        children,
        ...props,
        get open() {
            return open.value;
        },
        set open(next: boolean) {
            open.value = next;
        },
    });
    return open;
}

describe('FoldPanel — the filled look', () => {
    const titleLine = () => screen.getByTestId('fold-toggle');

    function expectExpanded(expanded: boolean, line: () => HTMLElement = titleLine) {
        expect(panel().open).toBe(expanded);
        expect(panel()).toHaveAttribute('data-open', String(expanded));
        expect(panel()).toHaveAttribute('data-expanded', String(expanded));
        expect(line()).toHaveAttribute('data-expanded', String(expanded));
    }

    it('publishes data-expanded on the root and on the title line', () => {
        renderFilled();
        expect(titleLine()).toHaveTextContent('Advanced');
        expectExpanded(false);
        cleanup();

        renderFilled({}, true);
        expectExpanded(true);
    });

    it('gives the title line the toggleTestId in place of the default one', async () => {
        renderFilled({toggleTestId: 'own-header'});
        const header = () => screen.getByTestId('own-header');
        expect(screen.queryByTestId('fold-toggle')).not.toBeInTheDocument();
        expectExpanded(false, header);

        await fireEvent.click(header());

        expectExpanded(true, header);
    });

    it('opens and closes on a click on its title line, and the bound open follows', async () => {
        const open = renderFilled();

        await fireEvent.click(titleLine());
        expect(open.value).toBe(true);
        expectExpanded(true);

        await fireEvent.click(titleLine());
        expect(open.value).toBe(false);
        expectExpanded(false);
    });

    it('keeps its body mounted while closed, unless lazy', () => {
        renderFilled();

        expect(screen.getByTestId('inside')).toBeInTheDocument();
    });

    it('lazy, open from the start: the body is there', () => {
        renderFilled({lazy: true}, true);

        expect(screen.getByTestId('inside')).toBeInTheDocument();
    });

    it('locked: the title line does not open it, and there is no body', async () => {
        const open = renderFilled({locked: true});
        expect(screen.queryByTestId('inside')).not.toBeInTheDocument();

        await fireEvent.click(titleLine());

        expect(open.value).toBe(false);
        expectExpanded(false);
        expect(screen.queryByTestId('inside')).not.toBeInTheDocument();
    });

    it('locked renders no body even when told to be open', () => {
        renderFilled({locked: true}, true);

        expect(screen.queryByTestId('inside')).not.toBeInTheDocument();
    });

    it('draws titleExtra inside the title line', () => {
        const titleExtra = createRawSnippet(() => ({render: () => '<span data-testid="extra">ok</span>'}));
        renderFilled({titleExtra});

        expect(titleLine()).toContainElement(screen.getByTestId('extra'));
    });

    describe('aside', () => {
        const aside = createRawSnippet(() => ({
            render: () => '<div data-testid="aside-area"><input type="checkbox" id="aside-switch" data-testid="aside-switch" /><label for="aside-switch" data-testid="aside-label">None</label></div>',
        }));
        const asideSwitch = () => screen.getByTestId('aside-switch') as HTMLInputElement;

        it('sits inside the title line', () => {
            renderFilled({aside});

            expect(titleLine()).toContainElement(screen.getByTestId('aside-area'));
        });

        it.each([
            {target: 'aside-switch', start: false},
            {target: 'aside-switch', start: true},
            {target: 'aside-label', start: false},
            {target: 'aside-label', start: true},
        ])('a click on $target acts on the control and leaves the panel as it was (open: $start)', async ({target, start}) => {
            const open = renderFilled({aside}, start);

            await fireEvent.click(screen.getByTestId(target));

            expect(asideSwitch().checked, 'the control keeps its own action').toBe(true);
            expect(open.value).toBe(start);
            expectExpanded(start);
        });

        it.each([{start: false}, {start: true}])('a click between its controls does nothing: the title line’s own action is cancelled (open: $start)', async ({start}) => {
            const open = renderFilled({aside}, start);

            // `false`: the default action, which is the <details>' own toggle, was prevented.
            expect(await fireEvent.click(screen.getByTestId('aside-area'))).toBe(false);

            expect(asideSwitch().checked).toBe(false);
            expect(open.value).toBe(start);
            expectExpanded(start);
        });

        it('keeps its key presses to itself', async () => {
            const open = renderFilled({aside});
            const heard = vi.fn();
            document.addEventListener('keydown', heard);
            try {
                await fireEvent.keyDown(asideSwitch(), {key: 'Enter'});
                await fireEvent.keyDown(asideSwitch(), {key: ' '});
                expect(heard).not.toHaveBeenCalled();
                expect(open.value).toBe(false);
                expectExpanded(false);

                // The same key from the title line does travel: the silence above is the aside's.
                await fireEvent.keyDown(titleLine(), {key: 'Enter'});
                expect(heard).toHaveBeenCalledOnce();
            } finally {
                document.removeEventListener('keydown', heard);
            }
        });
    });
});
