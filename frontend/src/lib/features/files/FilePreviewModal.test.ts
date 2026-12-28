// @vitest-environment jsdom
/**
 * FilePreviewModal — component test (Vitest + jsdom).
 *
 * Why a component test and not E2E: the modal is a pure controlled component. It
 * takes a `FilePreviewResponse` (or `loading` / `error`) in through props and
 * renders a header (icon + meta), a set of type-dependent action buttons, and one
 * of five bodies (image / pdf / table / markdown / text). The only things that
 * leave are `onRequestClose()` and `onSheetChange(name)`.
 *
 * The heavy renderers — EmbedPDF, cheetah-grid, marked+DOMPurify+KaTeX — all live
 * inside `$effect`s gated on `browser`, and the jsdom mock ships `browser = false`
 * (`src/__mocks__/$app/environment.ts`). So in this environment every async
 * renderer short-circuits and leaves its mount node empty, which is exactly what
 * makes the *synchronous* surface — the branch that picks a body per `preview_type`,
 * the meta line, the per-type action set, the zoom maths, the text/line split and
 * the encoding/label deriveds — reachable and deterministic from props alone.
 *
 * What it deliberately does NOT assert:
 *   - translated text. Titles, button labels and the "lines"/"sheet" captions come
 *     from the four-language catalogue. Every value asserted below is one the test
 *     itself passed in (`mime_type`, the "W × H" numbers, `error`) or a literal the
 *     component's own code returns (`Latin-1`, `Windows-1252`), never a translation.
 *   - the async-rendered content. The PDF canvas, the cheetah grid and the parsed
 *     markdown HTML are E2E's job (files.spec.ts already drives them in a real
 *     browser); here we assert only that the correct *mount node* is chosen.
 *   - CSS classes. Zoom is asserted through the <img> width attribute and its src,
 *     both semantic, neither a class.
 *
 * One renderer is reached on purpose: the PDF stage's *state*. The stage publishes
 * whether the pages in view are drawn (`data-state`, `aria-busy`), from the viewer's
 * own reports, and that wiring — subscribe once the viewer is up, decide on every
 * report, stop listening with the viewer — is the component's, not EmbedPDF's. So the
 * last block turns `browser` on for itself and hands the preview a fake EmbedPDF
 * (`@embedpdf/snippet` mocked): the fake records who listens and lets the test speak
 * for the viewer. What the reports mean is pdfPreviewState.test.ts's job; here only
 * that they reach the stage, and that nothing listens once the preview is gone. It
 * also checks what the preview hands the viewer — our engine and fonts, or nothing so
 * the viewer keeps its CDN defaults, and always the offline options — with the asset
 * resolution mocked (`pdfViewerAssets`: its HEAD probe would leave jsdom). And one
 * report leaves the preview as a request: a viewer left without a document asks to
 * close the preview — a viewer the preview drops itself never does.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi, type Mock} from 'vitest';
import {flushSync, tick} from 'svelte';
import {PdfErrorCode} from '@embedpdf/models';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor, within} from '$test/component';
import type {FilePreviewResponse} from '$lib/types';
import {chartRoles} from '$lib/theme/roleColors';
import FilePreviewModal from './FilePreviewModal.svelte';

/**
 * `$app/environment` with a `browser` the PDF block can turn on. Every other block runs
 * as the shared mock does (`browser = false`): their renderers must stay asleep.
 */
const environment = vi.hoisted(() => ({browser: false, dev: true, building: false, version: 'test'}));
vi.mock('$app/environment', () => environment);

/**
 * A fake EmbedPDF viewer: what the preview handed `init`, who subscribed to which report,
 * and one stop per subscription. The registry resolves at once unless a test holds it.
 *
 * Each `init` makes one viewer (`viewers`), as the real one does: one open document, its own
 * `documentClosed` report and document count, and an element in the stage.
 */
const viewer = vi.hoisted(() => {
    type Listener = (event?: unknown) => void;
    const opened: Listener[] = [];
    const failed: Listener[] = [];
    const tiles: Listener[] = [];
    const closed: Listener[] = [];
    const stops: Array<ReturnType<typeof vi.fn>> = [];
    const subscribe = (listeners: Listener[]) => (listener: Listener) => {
        listeners.push(listener);
        const stop = vi.fn();
        stops.push(stop);
        return stop;
    };

    /**
     * One viewer. Its `documentClosed` report behaves as the real one (`Uo` in the snippet): the document is gone before
     * anyone hears it closed (the core reducer runs before the listeners), the last document closed is handed at once to a
     * late subscriber, a repeat of it is dropped, and a stopped listener hears nothing more.
     */
    function makeViewer() {
        const documents = new Set(['doc']);
        const live = new Set<Listener>();
        let last: string | undefined;
        const made = {
            /** The documents open in this viewer: what `getDocumentCount` counts. */
            documents,
            /** Every close this viewer reported, in order. */
            closedReports: [] as string[],
            /** The viewer closes a document: «Cancel» on its password prompt, «Close» on its error card (`closeDocument`). */
            close(id: string) {
                documents.delete(id);
                if (last === id) return;
                last = id;
                made.closedReports.push(id);
                for (const listener of [...live]) listener(id);
            },
            registry: null as unknown,
        };
        const plugins: Record<string, unknown> = {
            'document-manager': {
                onDocumentOpened: subscribe(opened),
                onDocumentError: subscribe(failed),
                onDocumentClosed(listener: Listener) {
                    closed.push(listener);
                    if (last !== undefined) listener(last);
                    live.add(listener);
                    const stop = vi.fn(() => live.delete(listener));
                    stops.push(stop);
                    return stop;
                },
                getDocumentCount: () => documents.size,
            },
            tiling: {onTileRendering: subscribe(tiles)},
        };
        /** What `await viewer.registry` gives: the two plugins the preview asks for, by the ids the module exports. */
        made.registry = {getPlugin: (id: string) => (id in plugins ? {provides: () => plugins[id]} : null)};
        return made;
    }

    /**
     * The element a viewer puts in the stage, as the real `<embedpdf-container>`. Taken out of the DOM it closes what is
     * still open, as unmounting the real one does — and when the real one does: its unmount destroys the plugin registry,
     * which awaits before any plugin closes a document, so the report comes once the DOM change is over (a microtask
     * later), never inside it.
     */
    function stageElement(onLeave: () => void): HTMLElement {
        const tag = 'fake-embedpdf-container';
        if (!customElements.get(tag)) {
            customElements.define(
                tag,
                class extends HTMLElement {
                    leave: (() => void) | undefined;
                    disconnectedCallback() {
                        this.leave?.();
                    }
                },
            );
        }
        const element = document.createElement(tag) as HTMLElement & {leave?: () => void};
        element.leave = onLeave;
        return element;
    }

    const fake = {
        inits: [] as Array<Record<string, unknown>>,
        /** The viewers `init` made, in order. */
        viewers: [] as Array<ReturnType<typeof makeViewer>>,
        /** When set, `init` throws it: the viewer cannot start. */
        initError: null as Error | null,
        /** How many times the preview asked a viewer for its registry. */
        registryAsks: 0,
        /** The promise a viewer's `registry` answers: resolved at once, unless a test holds it. */
        resolveRegistry: (registry: unknown): Promise<unknown> => Promise.resolve(registry),
        opened,
        failed,
        tiles,
        closed,
        stops,
        reset() {
            fake.inits.length = 0;
            fake.viewers.length = 0;
            fake.initError = null;
            fake.registryAsks = 0;
            fake.resolveRegistry = (registry) => Promise.resolve(registry);
            for (const list of [opened, failed, tiles, closed, stops]) list.length = 0;
        },
        init(config: Record<string, unknown>) {
            fake.inits.push(config);
            // A preview that keeps restarting the viewer would spin the test forever (every step here is a microtask, so
            // nothing else would ever run): past a few starts the fake stops answering, and the test can count them.
            if (fake.inits.length > 10) return {registry: new Promise(() => {})};
            if (fake.initError) throw fake.initError;
            const made = makeViewer();
            fake.viewers.push(made);
            const leave = () =>
                queueMicrotask(() => {
                    for (const id of [...made.documents]) made.close(id);
                });
            (config.target as HTMLElement | undefined)?.append(stageElement(leave));
            return {
                get registry() {
                    fake.registryAsks += 1;
                    return fake.resolveRegistry(made.registry);
                },
            };
        },
    };
    return fake;
});
vi.mock('@embedpdf/snippet', () => ({
    default: {init: (config: Record<string, unknown>) => viewer.init(config)},
    DocumentManagerPlugin: {id: 'document-manager'},
    TilingPlugin: {id: 'tiling'},
}));

/**
 * Where the viewer's assets come from, as the preview resolves them: what the test hands back, and the bases it was
 * asked about. Only `pdfViewerAssets` is replaced — its HEAD probe would leave jsdom for the network; the options every
 * preview gets (`pdfViewerOfflineOptions`) stay the module's own, so the test checks the real ones reach the viewer.
 */
const viewerAssets = vi.hoisted(() => ({next: {} as Record<string, unknown>, bases: [] as string[]}));
vi.mock('$lib/features/files/pdfViewerAssets', async (importOriginal) => ({
    ...(await importOriginal<typeof import('$lib/features/files/pdfViewerAssets')>()),
    pdfViewerAssets: async (base: string) => {
        viewerAssets.bases.push(base);
        return viewerAssets.next;
    },
}));

/**
 * A fake cheetah-grid: every `ListGrid` the preview builds, with the `theme` it was given, its `makeVisibleCell` calls
 * and whether it was disposed. Both themes are the preview's own object (`buildSpreadsheetTheme`), on the roles: the
 * colour of a cell's field tells the two apart (`fieldOf`). The module has no `themes`: the library's are not used.
 *
 * `builds` counts the attempts, and a test can make the next `failures` of them throw: a bounded number, so that a
 * preview which keeps retrying ends on a grid that starts instead of hanging the test. A build that throws is not in
 * `grids`.
 */
const cheetah = vi.hoisted(() => {
    interface FakeGrid {
        options: {theme?: {defaultBgColor?: string}};
        dispose: ReturnType<typeof vi.fn>;
        makeVisibleCell: ReturnType<typeof vi.fn>;
    }
    const grids: FakeGrid[] = [];
    const builds = {attempts: 0, failures: 0};
    class ListGrid implements FakeGrid {
        options: FakeGrid['options'];
        dispose = vi.fn();
        makeVisibleCell = vi.fn();
        listen = vi.fn();
        // What a header double-click uses to widen a column: the autofit block sets the geometry and reads the calls.
        setColWidth = vi.fn();
        updateSize = vi.fn();
        updateScroll = vi.fn();
        invalidate = vi.fn();
        scrollLeft = 0;
        getElement = () => document.createElement('div');
        getCellRect = vi.fn((col: number, _row: number) => ({left: col * 140, width: 140}));
        constructor(options: FakeGrid['options']) {
            builds.attempts += 1;
            if (builds.failures > 0) {
                builds.failures -= 1;
                throw new Error('The grid cannot start');
            }
            this.options = options;
            grids.push(this);
        }
    }
    return {
        grids,
        builds,
        ListGrid,
        /** The grids built and not disposed yet. */
        live: () => grids.filter((grid) => grid.dispose.mock.calls.length === 0),
    };
});
vi.mock('cheetah-grid', () => ({ListGrid: cheetah.ListGrid}));

// jsdom does not implement Element.scrollTo; the image viewport reset calls it on
// mount. Real browsers have it (files.spec.ts drives the same path in Chromium), so
// this is an environment shim, not a product concern.
beforeAll(() => {
    HTMLElement.prototype.scrollTo = vi.fn();
});

/**
 * The clipboard surface, stubbed per test and put back after it. jsdom has none of
 * `navigator.clipboard`, `window.isSecureContext`, `document.execCommand`: each stub
 * is an own property, and `restoreStubs()` (in `afterEach`) deletes it again — or
 * restores what was there — newest first.
 */
const stubbed: {target: object; key: string; before: PropertyDescriptor | undefined}[] = [];

function stubProperty(target: object, key: string, value: unknown) {
    stubbed.push({target, key, before: Object.getOwnPropertyDescriptor(target, key)});
    Object.defineProperty(target, key, {value, configurable: true, writable: true});
}

function restoreStubs() {
    for (const {target, key, before} of stubbed.splice(0).reverse()) {
        if (before) Object.defineProperty(target, key, before);
        else Reflect.deleteProperty(target, key);
    }
}

/**
 * Plain HTTP as Chromium presents it: not a secure context, and no
 * `navigator.clipboard` at all. The legacy `execCommand('copy')` succeeds and
 * records what the hidden textarea held at that moment.
 */
function onPlainHttp() {
    const captured: (string | undefined)[] = [];
    const execCommand = vi.fn((_command: string) => {
        captured.push(document.querySelector('textarea')?.value);
        return true;
    });
    stubProperty(window, 'isSecureContext', false);
    stubProperty(navigator, 'clipboard', undefined);
    stubProperty(document, 'execCommand', execCommand);
    return {execCommand, captured};
}

afterEach(() => {
    restoreStubs();
});

/** Minimal-but-valid FilePreviewResponse per type; every builder is overridable. */
type Preview = Record<string, unknown>;

function imagePreview(over: Preview = {}): Preview {
    return {
        preview_type: 'image',
        filename: 'photo.png',
        mime_type: 'image/png',
        size_bytes: 2048,
        source_url: '/files/photo-full.png',
        preview_url: '/files/photo-thumb.png',
        download_url: '/download/photo.png',
        image_width: 100,
        image_height: 80,
        ...over,
    };
}

function textPreview(over: Preview = {}): Preview {
    return {
        preview_type: 'text',
        filename: 'notes.txt',
        mime_type: 'text/plain',
        size_bytes: 42,
        source_url: '/files/notes.txt',
        download_url: '/download/notes.txt',
        text_content: 'alpha\nbeta\ngamma',
        total_lines: 3,
        detected_encoding: 'utf-8',
        ...over,
    };
}

function markdownPreview(over: Preview = {}): Preview {
    return {
        preview_type: 'markdown',
        filename: 'readme.md',
        mime_type: 'text/markdown',
        size_bytes: 64,
        source_url: '/files/readme.md',
        download_url: '/download/readme.md',
        text_content: '# Title\n\nbody line',
        total_lines: 3,
        detected_encoding: 'utf-8',
        ...over,
    };
}

function tablePreview(over: Preview = {}): Preview {
    return {
        preview_type: 'table',
        filename: 'book.xlsx',
        mime_type: 'application/vnd.ms-excel',
        size_bytes: 512,
        source_url: '/files/book.xlsx',
        download_url: '/download/book.xlsx',
        table_rows: [
            ['a', 'b', 'c', 'd'],
            ['1', '2', '3', '4'],
        ],
        total_rows: 2,
        total_cols: 4,
        sheet_names: ['Sheet1', 'Sheet2'],
        active_sheet_name: 'Sheet1',
        ...over,
    };
}

function pdfPreview(over: Preview = {}): Preview {
    return {
        preview_type: 'pdf',
        filename: 'ebook.pdf',
        mime_type: 'application/pdf',
        size_bytes: 4096,
        source_url: '/files/ebook.pdf',
        download_url: '/download/ebook.pdf',
        ...over,
    };
}

function mount(props: Preview = {}) {
    const onRequestClose = vi.fn();
    const onSheetChange = vi.fn();
    const utils = render(FilePreviewModal, {open: true, onRequestClose, onSheetChange, ...props});
    return {onRequestClose, onSheetChange, ...utils};
}

const shell = () => screen.getByTestId('file-preview-shell');

describe('FilePreviewModal — body selection per type', () => {
    it('renders the image body and its meta, with no text-only actions', async () => {
        await setupI18n();
        mount({preview: imagePreview()});

        expect(screen.getByTestId('file-preview-modal')).toBeInTheDocument();
        const stage = screen.getByTestId('file-preview-image');
        // The <img> starts on the thumbnail (zoom 1) at the natural width we passed.
        const img = within(stage).getByRole('img');
        expect(img).toHaveAttribute('src', '/files/photo-thumb.png');
        expect(img).toHaveAttribute('width', '100');
        // Meta carries the mime and the dimensions the test itself supplied.
        expect(shell()).toHaveTextContent('image/png');
        expect(shell()).toHaveTextContent('100 × 80');
        // Image is neither text nor markdown → no copy button, no markdown toggle.
        expect(screen.queryByTestId('file-preview-copy')).toBeNull();
        expect(screen.queryByTestId('file-preview-markdown-toggle')).toBeNull();
    });

    it('renders the text body one node per line, with a copy button', async () => {
        await setupI18n();
        mount({preview: textPreview()});

        expect(screen.getByTestId('file-preview-text')).toBeInTheDocument();
        expect(within(screen.getByTestId('file-preview-text')).getAllByText(/alpha|beta|gamma/)).toHaveLength(3);
        expect(screen.getByTestId('file-preview-copy')).toBeInTheDocument();
        // No image/table/markdown bodies leak in.
        expect(screen.queryByTestId('file-preview-image')).toBeNull();
        expect(screen.queryByTestId('file-preview-grid')).toBeNull();
    });

    it('renders the markdown toggle and the rendered mount node by default', async () => {
        await setupI18n();
        mount({preview: markdownPreview()});

        expect(screen.getByTestId('file-preview-markdown-toggle')).toBeInTheDocument();
        // browser=false ⇒ the parse effect never runs, but the mount node is chosen.
        expect(screen.getByTestId('file-preview-markdown-rendered')).toBeInTheDocument();
        expect(screen.getByTestId('file-preview-copy')).toBeInTheDocument();
    });

    it('renders the table body: grid mount node, autofit hint and the sheet selector', async () => {
        await setupI18n();
        mount({preview: tablePreview()});

        expect(screen.getByTestId('file-preview-grid')).toBeInTheDocument();
        expect(screen.getByTestId('file-preview-autofit-hint')).toBeInTheDocument();
        // Two sheets ⇒ the selector is shown; its size label uses the numbers we passed.
        expect(screen.getByTestId('file-preview-sheet-select')).toBeInTheDocument();
        expect(shell()).toHaveTextContent('2 × 4');
    });

    it('hides the sheet selector when there is a single sheet', async () => {
        await setupI18n();
        mount({preview: tablePreview({sheet_names: ['Only']})});

        expect(screen.getByTestId('file-preview-grid')).toBeInTheDocument();
        expect(screen.queryByTestId('file-preview-sheet-select')).toBeNull();
    });

    it('derives the column count from the rows when total_cols is absent', async () => {
        await setupI18n();
        // No total_cols ⇒ tableCols = max row length = 3; total_rows drives the left number.
        mount({preview: tablePreview({total_cols: undefined, total_rows: 5, table_rows: [['a', 'b', 'c']]})});

        expect(shell()).toHaveTextContent('5 × 3');
    });
});

describe('FilePreviewModal — download and states', () => {
    it('points the download link at download_url and names it after the file', async () => {
        await setupI18n();
        mount({preview: imagePreview()});

        const link = screen.getByTestId('file-preview-download');
        expect(link).toHaveAttribute('href', '/download/photo.png');
        expect(link).toHaveAttribute('download', 'photo.png');
    });

    it('shows the loading state (busy shell, no body, no download)', async () => {
        await setupI18n();
        mount({preview: null, loading: true});

        expect(shell()).toHaveAttribute('data-busy', 'true');
        expect(screen.queryByTestId('file-preview-download')).toBeNull();
        expect(screen.queryByTestId('file-preview-image')).toBeNull();
        expect(screen.queryByTestId('file-preview-text')).toBeNull();
    });

    it('shows the error message verbatim (the error is a prop, not a translation)', async () => {
        await setupI18n();
        mount({preview: null, loading: false, error: 'Boom: could not read file'});

        expect(shell()).toHaveTextContent('Boom: could not read file');
        expect(screen.queryByTestId('file-preview-download')).toBeNull();
    });

    it('shows the no-data state when open with neither preview, loading nor error', async () => {
        await setupI18n();
        mount({preview: null, loading: false, error: null});

        // The shell mounts but nothing type-specific is chosen and no actions appear.
        expect(shell()).toHaveAttribute('data-busy', 'false');
        expect(screen.queryByTestId('file-preview-download')).toBeNull();
        expect(screen.queryByTestId('file-preview-image')).toBeNull();
        expect(screen.queryByTestId('file-preview-text')).toBeNull();
        expect(screen.queryByTestId('file-preview-grid')).toBeNull();
    });
});

describe('FilePreviewModal — encoding label branches', () => {
    it('renders "Latin-1" for latin-1', async () => {
        await setupI18n();
        mount({preview: textPreview({detected_encoding: 'latin-1'})});
        expect(shell()).toHaveTextContent('Latin-1');
    });

    it('renders "Windows-1252" for cp1252', async () => {
        await setupI18n();
        mount({preview: textPreview({detected_encoding: 'cp1252'})});
        expect(shell()).toHaveTextContent('Windows-1252');
    });

    it('uppercases an unknown encoding (ascii → ASCII)', async () => {
        await setupI18n();
        mount({preview: textPreview({detected_encoding: 'ascii'})});
        expect(shell()).toHaveTextContent('ASCII');
    });

    it('shows no encoding label for utf-8 (the empty branch, not an uppercased "UTF-8")', async () => {
        await setupI18n();
        mount({preview: textPreview({detected_encoding: 'utf-8'})});
        expect(shell()).not.toHaveTextContent('UTF-8');
    });
});

describe('FilePreviewModal — interactions', () => {
    it('zoom-in switches the image to the full source and grows it; reset restores both', async () => {
        await setupI18n();
        mount({preview: imagePreview()});

        const img = () => within(screen.getByTestId('file-preview-image')).getByRole('img');
        expect(img()).toHaveAttribute('src', '/files/photo-thumb.png');
        expect(img()).toHaveAttribute('width', '100');

        const zoomIn = screen.getByTestId('file-preview-zoom-in');
        await fireEvent.click(zoomIn);
        // zoom 1.25 ⇒ full-resolution source and width rounded up from 100 * 1.25.
        expect(img()).toHaveAttribute('src', '/files/photo-full.png');
        expect(img()).toHaveAttribute('width', '125');

        // The zoom cluster is [zoomOut, reset, zoomIn] in DOM order; index into that
        // already-filtered trio rather than its translated aria-label.
        const zoomButtons = within(zoomIn.parentElement as HTMLElement).getAllByRole('button');
        await fireEvent.click(zoomButtons[1]);
        expect(img()).toHaveAttribute('src', '/files/photo-thumb.png');
        expect(img()).toHaveAttribute('width', '100');
    });

    it('arrow keys move a zoomed image, and are left alone at zoom 1', async () => {
        await setupI18n();
        mount({preview: imagePreview()});
        const stage = screen.getByTestId('file-preview-image');
        // jsdom has no layout: the two offsets are plain values here, so the steps can be read back.
        Object.defineProperty(stage, 'scrollLeft', {value: 0, writable: true});
        Object.defineProperty(stage, 'scrollTop', {value: 0, writable: true});

        expect(await fireEvent.keyDown(window, {key: 'ArrowRight'}), 'unzoomed: the key is not taken').toBe(true);
        expect(stage.scrollLeft).toBe(0);

        await fireEvent.click(screen.getByTestId('file-preview-zoom-in'));
        expect(await fireEvent.keyDown(window, {key: 'ArrowRight'}), 'zoomed: the key is taken').toBe(false);
        await fireEvent.keyDown(window, {key: 'ArrowDown'});
        expect([stage.scrollLeft, stage.scrollTop]).toEqual([40, 40]);
        await fireEvent.keyDown(window, {key: 'ArrowLeft'});
        await fireEvent.keyDown(window, {key: 'ArrowUp'});
        expect([stage.scrollLeft, stage.scrollTop]).toEqual([0, 0]);
    });

    it('markdown toggle swaps the rendered mount node for the raw text body and back', async () => {
        await setupI18n();
        mount({preview: markdownPreview()});

        expect(screen.getByTestId('file-preview-markdown-rendered')).toBeInTheDocument();

        await fireEvent.click(screen.getByTestId('file-preview-markdown-raw-btn'));
        // Raw mode falls through to the shared text body.
        expect(screen.getByTestId('file-preview-text')).toBeInTheDocument();
        expect(screen.queryByTestId('file-preview-markdown-rendered')).toBeNull();

        await fireEvent.click(screen.getByTestId('file-preview-markdown-rendered-btn'));
        expect(screen.getByTestId('file-preview-markdown-rendered')).toBeInTheDocument();
    });

    it('copy writes the current text content to the clipboard', async () => {
        await setupI18n();
        const writeText = vi.fn().mockResolvedValue(undefined);
        stubProperty(navigator, 'clipboard', {writeText});
        // The browser exposes `navigator.clipboard` only in a secure context, and says so here.
        stubProperty(window, 'isSecureContext', true);

        mount({preview: textPreview({text_content: 'copy me\nsecond'})});
        await fireEvent.click(screen.getByTestId('file-preview-copy'));

        expect(writeText).toHaveBeenCalledWith('copy me\nsecond');
    });

    it('copy on plain HTTP goes through the legacy execCommand path with the current text', async () => {
        await setupI18n();
        mount({preview: textPreview({text_content: 'copy me\nsecond'})});
        // No textarea on the page before the click: the one the stub reads can only be the copy's.
        expect(document.querySelector('textarea')).toBeNull();
        const http = onPlainHttp();

        await fireEvent.click(screen.getByTestId('file-preview-copy'));

        await waitFor(() => expect(http.execCommand).toHaveBeenCalledTimes(1));
        expect(http.execCommand).toHaveBeenCalledWith('copy');
        expect(http.captured).toEqual(['copy me\nsecond']);
        expect(document.querySelector('textarea')).toBeNull();
    });

    it('changing the sheet calls onSheetChange with the chosen sheet name', async () => {
        await setupI18n();
        const {onSheetChange} = mount({preview: tablePreview()});

        const select = screen.getByTestId('file-preview-sheet-select');
        await fireEvent.change(select, {target: {value: 'Sheet2'}});

        expect(onSheetChange).toHaveBeenCalledWith('Sheet2');
    });

    it('Escape on the modal backdrop requests close', async () => {
        await setupI18n();
        const {onRequestClose} = mount({preview: imagePreview()});

        await fireEvent.keyDown(screen.getByTestId('file-preview-modal'), {key: 'Escape'});
        expect(onRequestClose).toHaveBeenCalledTimes(1);
    });
});

describe('FilePreviewModal — PDF stage state (fake EmbedPDF)', () => {
    /** Tiles as the viewer reports them for the pages in view (plugin-tiling's `visibleTiles`). */
    const ready = {status: 'ready', isFallback: false};
    const queued = {status: 'queued', isFallback: false};
    let scrollTo: ReturnType<typeof vi.spyOn>;

    /**
     * The budget of every wait on the viewer chain (the two imports, the assets, `init`, the registry, the subscriptions).
     * Alone the chain takes 66–276 ms: testing-library's default of 1 s left about 4× headroom, not enough with Vitest's
     * workers in parallel on a loaded machine. 3 s is over 10× the slowest case alone, and stays inside a test's 5 s budget.
     */
    const VIEWER_WAIT = {timeout: 3_000};

    // The first dynamic imports of a file are the slow part of the viewer chain: paid here, once, outside every wait.
    // Both modules are mocked above, so this returns the mocks and leaves them loaded for the preview's own `import()`s.
    beforeAll(async () => {
        await Promise.all([import('@embedpdf/snippet'), import('$lib/features/files/pdfViewerAssets')]);
    });

    beforeEach(async () => {
        await setupI18n();
        viewer.reset();
        viewerAssets.next = {};
        viewerAssets.bases.length = 0;
        environment.browser = true;
        // With `browser` on, ModalBase locks the page's scroll while open and puts it back on close: jsdom does not scroll.
        scrollTo = vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    });

    afterEach(() => {
        // Unmounted here, before `browser` goes off and scrollTo comes back: the teardown is part of what is tested.
        cleanup();
        environment.browser = false;
        scrollTo.mockRestore();
    });

    /** The stage, once the viewer is up and the preview listens to its three reports — once each. */
    async function listening(): Promise<HTMLElement> {
        await waitFor(() => {
            expect(viewer.opened).toHaveLength(1);
            expect(viewer.failed).toHaveLength(1);
            expect(viewer.tiles).toHaveLength(1);
        }, VIEWER_WAIT);
        return screen.getByTestId('file-preview-pdf');
    }

    it('starts loading and busy, and hands the viewer the file and the stage', async () => {
        mount({preview: pdfPreview()});

        const stage = screen.getByTestId('file-preview-pdf');
        expect(stage).toHaveAttribute('data-state', 'loading');
        expect(stage).toHaveAttribute('aria-busy', 'true');

        await listening();
        expect(viewer.inits).toHaveLength(1);
        expect(viewer.inits[0]).toMatchObject({type: 'container', target: stage, src: '/files/ebook.pdf'});
        // Listening is not drawing: nothing reported yet, so the stage still says loading.
        expect(stage).toHaveAttribute('data-state', 'loading');
        expect(stage).toHaveAttribute('aria-busy', 'true');
    });

    it('hands the viewer our engine and fonts when they answer, and turns off what a preview never loads', async () => {
        const fontFallback = {fonts: {204: [{url: 'http://localhost:3000/_app/immutable/assets/NotoSans-Regular.test.ttf', weight: 400}]}};
        viewerAssets.next = {wasmUrl: 'http://localhost:3000/_app/immutable/assets/pdfium.test.wasm', fontFallback};
        mount({preview: pdfPreview()});
        const stage = await listening();

        // Resolved against the page the preview is opened from: the URLs the viewer gets are absolute.
        expect(viewerAssets.bases).toEqual([document.baseURI]);
        const config = viewer.inits[0] as {wasmUrl?: unknown; fontFallback?: unknown; fonts?: {ui?: {family?: unknown; stylesheetUrl?: unknown}; signature?: unknown}; stamp?: {manifests?: unknown}};
        expect(config.wasmUrl).toBe('http://localhost:3000/_app/immutable/assets/pdfium.test.wasm');
        expect(config.fontFallback).toBe(fontFallback);
        // The interface in the app's own font, no stylesheet to fetch; no signature fonts; no stamp library.
        expect(config.fonts?.ui?.stylesheetUrl).toBeNull();
        expect(config.fonts?.ui?.family).toBe(getComputedStyle(stage).fontFamily);
        expect(config.fonts?.signature).toBeNull();
        expect(config.stamp?.manifests).toEqual([]);
    });

    it('leaves the viewer on its CDN defaults when our engine does not answer — and still turns off what a preview never loads', async () => {
        viewerAssets.next = {};
        mount({preview: pdfPreview()});
        await listening();

        const config = viewer.inits[0] as {fonts?: {ui?: {stylesheetUrl?: unknown}; signature?: unknown}; stamp?: {manifests?: unknown}};
        expect('wasmUrl' in config, 'a wasmUrl reached the viewer: it would not fall back on its own engine').toBe(false);
        expect('fontFallback' in config, 'a fontFallback reached the viewer: it would not fall back on its own fonts').toBe(false);
        expect(config.fonts?.ui?.stylesheetUrl).toBeNull();
        expect(config.fonts?.signature).toBeNull();
        expect(config.stamp?.manifests).toEqual([]);
    });

    it('is ready, and no longer busy, once the document opened and every tile in view is drawn', async () => {
        mount({preview: pdfPreview()});
        const stage = await listening();

        viewer.opened[0]();
        flushSync();
        expect(stage, 'opened, but no tile report yet').toHaveAttribute('data-state', 'loading');

        viewer.tiles[0]({documentId: 'doc', tiles: {0: [ready, queued]}});
        flushSync();
        expect(stage, 'a tile in view is still queued').toHaveAttribute('data-state', 'loading');
        expect(stage).toHaveAttribute('aria-busy', 'true');

        viewer.tiles[0]({documentId: 'doc', tiles: {0: [ready, ready], 1: [ready]}});
        flushSync();
        expect(stage).toHaveAttribute('data-state', 'ready');
        expect(stage).toHaveAttribute('aria-busy', 'false');
    });

    it('is error, and not busy, when the viewer reports the document failed — even after it was drawn', async () => {
        mount({preview: pdfPreview()});
        const stage = await listening();

        viewer.opened[0]();
        viewer.tiles[0]({documentId: 'doc', tiles: {0: [ready]}});
        flushSync();
        expect(stage).toHaveAttribute('data-state', 'ready');

        viewer.failed[0]({documentId: 'doc'});
        flushSync();
        expect(stage).toHaveAttribute('data-state', 'error');
        expect(stage).toHaveAttribute('aria-busy', 'false');
    });

    /**
     * A protected PDF: the engine cannot open it without its password, so the viewer reports the error — as it reports
     * it, with the Password code — and shows its own prompt; once the user types the password, it opens the document and
     * draws it. The error was the prompt, not the end (developer's decision: protected PDFs can be previewed).
     */
    const passwordMissing = {documentId: 'doc', message: 'Password required', code: PdfErrorCode.Password};

    it('is ready once a protected PDF opens after its password was asked', async () => {
        mount({preview: pdfPreview()});
        const stage = await listening();

        viewer.failed[0](passwordMissing);
        flushSync();
        expect(stage, 'the prompt is up: the document did not open').toHaveAttribute('data-state', 'error');

        // The password typed: the viewer opens the document, then draws the pages in view.
        viewer.opened[0]({id: 'doc', status: 'loaded'});
        flushSync();
        expect.soft(stage, 'opened after the password, not drawn yet').toHaveAttribute('data-state', 'loading');
        expect.soft(stage, 'opened after the password, not drawn yet').toHaveAttribute('aria-busy', 'true');

        viewer.tiles[0]({documentId: 'doc', tiles: {0: [ready, ready]}});
        flushSync();
        expect(stage, 'opened and drawn after the password').toHaveAttribute('data-state', 'ready');
        expect(stage, 'opened and drawn after the password').toHaveAttribute('aria-busy', 'false');
    });

    it('stays error when the viewer reports an error and nothing more: a PDF that does not open', async () => {
        mount({preview: pdfPreview()});
        const stage = await listening();

        viewer.failed[0](passwordMissing);
        flushSync();
        expect(stage).toHaveAttribute('data-state', 'error');
        expect(stage).toHaveAttribute('aria-busy', 'false');
    });

    it('stays error through a second error: a wrong password', async () => {
        mount({preview: pdfPreview()});
        const stage = await listening();

        viewer.failed[0](passwordMissing);
        flushSync();
        // The wrong password typed: the viewer tries again and reports the same error.
        viewer.failed[0]({...passwordMissing, message: 'Incorrect password'});
        flushSync();
        expect(stage).toHaveAttribute('data-state', 'error');
        expect(stage).toHaveAttribute('aria-busy', 'false');
    });

    it('stops listening to every report when the preview closes', async () => {
        const view = mount({preview: pdfPreview()});
        await listening();
        // One stop per report the preview listens to: opened, error and tiles at least.
        expect(viewer.stops.length).toBeGreaterThanOrEqual(3);
        for (const stop of viewer.stops) expect(stop).not.toHaveBeenCalled();

        await view.rerender({open: false});

        for (const stop of viewer.stops) expect(stop).toHaveBeenCalledTimes(1);
    });

    it('stops listening to every report when the preview is unmounted', async () => {
        const view = mount({preview: pdfPreview()});
        await listening();
        expect(viewer.stops.length).toBeGreaterThanOrEqual(3);
        for (const stop of viewer.stops) expect(stop).not.toHaveBeenCalled();

        view.unmount();

        for (const stop of viewer.stops) expect(stop).toHaveBeenCalledTimes(1);
    });

    /** A registry the test releases: the viewer is up, and the preview waits on it. */
    function holdRegistry(): () => void {
        let release: () => void = () => {};
        const held = new Promise<void>((resolve) => {
            release = resolve;
        });
        viewer.resolveRegistry = (registry) => held.then(() => registry);
        return release;
    }

    /**
     * Every job already queued has run: a task boundary, not a delay. What a release sets off in the
     * preview is a chain of microtasks only — longer than the source suggests, since Svelte's dev build
     * wraps each `await` of an effect in hops of its own (`$.track_reactivity_loss`) — and the event loop
     * runs every microtask before the next task. The positive case below proves the boundary is enough.
     */
    function queuedJobsRun(): Promise<void> {
        return new Promise((resolve) => setTimeout(resolve, 0));
    }

    it('listens to a viewer whose registry arrives late, while the preview is open', async () => {
        const release = holdRegistry();
        mount({preview: pdfPreview()});
        await waitFor(() => expect(viewer.registryAsks).toBe(1), VIEWER_WAIT);
        expect(viewer.opened, 'nothing subscribed before the registry').toHaveLength(0);

        release();
        await queuedJobsRun();

        expect(viewer.opened).toHaveLength(1);
        expect(viewer.failed).toHaveLength(1);
        expect(viewer.tiles).toHaveLength(1);
    });

    it('never listens to a viewer whose registry arrives after the preview is gone', async () => {
        const release = holdRegistry();
        const view = mount({preview: pdfPreview()});
        await waitFor(() => expect(viewer.registryAsks).toBe(1), VIEWER_WAIT);

        // The same late registry, behind the same boundary, as above; only, the preview is gone when it arrives.
        view.unmount();
        release();
        await queuedJobsRun();

        expect(viewer.opened).toHaveLength(0);
        expect(viewer.failed).toHaveLength(0);
        expect(viewer.tiles).toHaveLength(0);
        expect(viewer.closed).toHaveLength(0);
        expect(viewer.stops).toHaveLength(0);
    });

    /*
     * The viewer can be left with no document: «Cancel» on its password prompt and «Close» on its error card both close
     * the one it had (`closeDocument`), and all an empty viewer offers is to open a file of one's own — not what a
     * preview of this file is for. So the preview closes (developer's decision). Only the viewer emptying itself counts:
     * when the preview drops the viewer — closed, another file, the browser's own viewer as a fallback — the document
     * goes with it, and that is no request to close.
     */

    it('closes the preview when the viewer is left without a document', async () => {
        const view = mount({preview: pdfPreview()});
        await listening();
        await queuedJobsRun();
        const [shown] = viewer.viewers;

        shown.close('doc');

        await waitFor(() => expect(view.onRequestClose).toHaveBeenCalledTimes(1));
        // The page closes the preview, as the Files page does: the viewer leaving the stage is no second request.
        await view.rerender({open: false});
        await queuedJobsRun();
        expect(view.onRequestClose).toHaveBeenCalledTimes(1);
    });

    it('stays open when the viewer closes a document but still shows another', async () => {
        const {onRequestClose} = mount({preview: pdfPreview()});
        await listening();
        await queuedJobsRun();
        const [shown] = viewer.viewers;
        shown.documents.add('other');

        shown.close('doc');
        await queuedJobsRun();

        expect(shown.closedReports, 'the viewer reported the document closed').toEqual(['doc']);
        expect(shown.documents.size, 'and still shows one').toBe(1);
        expect(onRequestClose).not.toHaveBeenCalled();
    });

    it('stays open when it moves to another file: the viewer it drops closes its document on the way out', async () => {
        const view = mount({preview: pdfPreview()});
        await listening();
        await queuedJobsRun();

        // The builders are loose on purpose (any field, any value); `rerender` takes the component's own props.
        const otherFile = pdfPreview({filename: 'other.pdf', source_url: '/files/other.pdf'}) as unknown as FilePreviewResponse;
        await view.rerender({preview: otherFile});
        // The next viewer is up and listened to.
        await waitFor(() => expect(viewer.tiles).toHaveLength(2), VIEWER_WAIT);
        await queuedJobsRun();

        const [dropped, next] = viewer.viewers;
        expect(viewer.inits.map((config) => config.src)).toEqual(['/files/ebook.pdf', '/files/other.pdf']);
        expect(dropped.closedReports, 'the dropped viewer closed its document as it left the stage').toEqual(['doc']);
        expect(next.documents.size, 'the next viewer shows its own').toBe(1);
        expect(view.onRequestClose).not.toHaveBeenCalled();
    });

    it('does not ask to close when it is closed: the viewer it drops closes its document on the way out', async () => {
        const view = mount({preview: pdfPreview()});
        await listening();
        await queuedJobsRun();

        await view.rerender({open: false});
        await queuedJobsRun();

        expect(viewer.viewers[0].closedReports, 'the dropped viewer closed its document as it left the stage').toEqual(['doc']);
        expect(view.onRequestClose).not.toHaveBeenCalled();
    });

    it('does not ask to close when the viewer cannot start and the browser shows the file instead', async () => {
        viewer.initError = new Error('The viewer did not start');
        const {onRequestClose} = mount({preview: pdfPreview()});

        await screen.findByTestId('file-preview-pdf-fallback', {}, VIEWER_WAIT);
        await queuedJobsRun();

        // The fallback stays: the viewer was started once, and the browser keeps showing the file.
        expect(viewer.inits.length, 'times the preview started the viewer').toBe(1);
        expect(screen.queryByTestId('file-preview-pdf-fallback')).not.toBeNull();
        expect(screen.queryByTestId('file-preview-pdf')).toBeNull();
        expect(onRequestClose).not.toHaveBeenCalled();
    });
});

describe('FilePreviewModal — table preview follows the live theme', () => {
    const WAIT = {timeout: 3_000};
    let scrollTo: ReturnType<typeof vi.spyOn>;
    /** The observers that watch <html>: who asked to, and whether they were let go. */
    let htmlObservers: Array<{observer: MutationObserver; disconnect: Mock<() => void>}>;
    const OriginalObserver = globalThis.MutationObserver;

    beforeAll(async () => {
        await import('cheetah-grid');
    });

    beforeEach(async () => {
        await setupI18n();
        cheetah.grids.length = 0;
        environment.browser = true;
        scrollTo = vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
        document.documentElement.classList.remove('dark');
        htmlObservers = [];
        globalThis.MutationObserver = class extends OriginalObserver {
            constructor(callback: MutationCallback) {
                super(callback);
            }
            observe(target: Node, options?: MutationObserverInit) {
                const disconnect = vi.fn<() => void>();
                if (target === document.documentElement) htmlObservers.push({observer: this, disconnect});
                return super.observe(target, options);
            }
            disconnect() {
                htmlObservers.find((entry) => entry.observer === this)?.disconnect();
                return super.disconnect();
            }
        };
    });

    afterEach(() => {
        cleanup();
        globalThis.MutationObserver = OriginalObserver;
        document.documentElement.classList.remove('dark');
        environment.browser = false;
        scrollTo.mockRestore();
    });

    /** Switches the page to `dark` (or back) and waits until every observer of <html> and every pending import has run. */
    async function switchTheme(dark: boolean): Promise<void> {
        const heard = new Promise<void>((resolve) => {
            // Created after the preview's own observer, so it is called after it, in the same microtask checkpoint.
            const mine = new OriginalObserver(() => {
                mine.disconnect();
                resolve();
            });
            mine.observe(document.documentElement, {attributes: true, attributeFilter: ['class']});
        });
        document.documentElement.classList.toggle('dark', dark);
        await heard;
        await tick();
        await vi.dynamicImportSettled();
    }

    /** The cell's background in a theme: the field role, as the grid reads it. */
    const fieldOf = (dark: boolean) => chartRoles(dark, null).color('--lf-surface-field');

    async function firstGrid() {
        await waitFor(() => expect(cheetah.grids).toHaveLength(1), WAIT);
        return cheetah.grids[0];
    }

    it('rebuilds the grid with the other theme when the page switches theme, disposing the old one', async () => {
        mount({preview: tablePreview()});
        const first = await firstGrid();
        expect(fieldOf(true), 'premise: the two themes have two fields').not.toBe(fieldOf(false));
        expect(first.options.theme?.defaultBgColor, 'precondition: the light page builds the light theme').toBe(fieldOf(false));

        await switchTheme(true);

        await waitFor(() => expect(cheetah.grids).toHaveLength(2), WAIT);
        const second = cheetah.grids[1];
        expect(second.options.theme?.defaultBgColor, 'the dark page builds the dark theme').toBe(fieldOf(true));
        expect(second.options.theme).not.toBe(first.options.theme);
        expect(first.dispose, 'the grid of the old theme is let go').toHaveBeenCalled();
        expect(second.dispose).not.toHaveBeenCalled();
    });

    it('scrolls to the highlighted rows again on the rebuilt grid, as on a first build', async () => {
        mount({preview: tablePreview(), highlightRows: [2]});
        const first = await firstGrid();
        await waitFor(() => expect(first.makeVisibleCell).toHaveBeenCalledWith(0, 2), WAIT);

        await switchTheme(true);

        await waitFor(() => expect(cheetah.grids).toHaveLength(2), WAIT);
        await waitFor(() => expect(cheetah.grids[1].makeVisibleCell).toHaveBeenCalledWith(0, 2), WAIT);
    });

    it('keeps exactly one live grid across further switches', async () => {
        mount({preview: tablePreview()});
        await firstGrid();

        await switchTheme(true);
        await waitFor(() => expect(cheetah.grids).toHaveLength(2), WAIT);
        await switchTheme(false);
        await waitFor(() => expect(cheetah.grids).toHaveLength(3), WAIT);
        await switchTheme(true);
        await waitFor(() => expect(cheetah.grids).toHaveLength(4), WAIT);

        await waitFor(() => expect(cheetah.live()).toHaveLength(1), WAIT);
        expect(cheetah.live()[0], 'the live grid is the last one built').toBe(cheetah.grids[3]);
        // light, dark, light, dark: each switch changed the theme the grid is built with
        expect(cheetah.grids.map((grid) => grid.options.theme?.defaultBgColor)).toEqual([false, true, false, true].map(fieldOf));
    });

    it('builds nothing and lets the observer go once the modal closes', async () => {
        const view = mount({preview: tablePreview()});
        await firstGrid();
        // Barrier: the switch works while open, so "nothing built" below is not just a slow page.
        await switchTheme(true);
        await waitFor(() => expect(cheetah.grids).toHaveLength(2), WAIT);
        expect(htmlObservers.length, 'an open table preview watches <html>').toBeGreaterThan(0);

        await view.rerender({open: false});
        await waitFor(() => expect(cheetah.live()).toHaveLength(0), WAIT);
        const built = cheetah.grids.length;

        await switchTheme(false);
        await switchTheme(true);

        expect(cheetah.grids, 'a closed preview builds no grid').toHaveLength(built);
        for (const {disconnect} of htmlObservers) expect(disconnect, 'the observer of <html> is disconnected on close').toHaveBeenCalled();
    });

    it('builds nothing and lets the observer go once the component is destroyed', async () => {
        const view = mount({preview: tablePreview()});
        await firstGrid();
        await switchTheme(true);
        await waitFor(() => expect(cheetah.grids).toHaveLength(2), WAIT);
        expect(htmlObservers.length, 'an open table preview watches <html>').toBeGreaterThan(0);

        view.unmount();
        const built = cheetah.grids.length;
        expect(cheetah.live(), 'the grid is disposed with the component').toHaveLength(0);

        await switchTheme(false);
        await switchTheme(true);

        expect(cheetah.grids, 'a destroyed preview builds no grid').toHaveLength(built);
        for (const {disconnect} of htmlObservers) expect(disconnect, 'the observer of <html> is disconnected on destroy').toHaveBeenCalled();
    });

    it('builds no grid on a theme switch when the preview is not a table', async () => {
        mount({preview: textPreview()});
        // Presence barrier: the text body is there, so the absence of a grid is not a preview that has not rendered yet.
        expect(await screen.findByTestId('file-preview-text')).toBeInTheDocument();

        await switchTheme(true);
        await switchTheme(false);

        expect(cheetah.grids).toHaveLength(0);
        expect(screen.queryByTestId('file-preview-grid')).toBeNull();
    });
});

describe('FilePreviewModal — table preview whose grid cannot start', () => {
    const WAIT = {timeout: 3_000};
    let scrollTo: ReturnType<typeof vi.spyOn>;

    beforeAll(async () => {
        await import('cheetah-grid');
    });

    beforeEach(async () => {
        await setupI18n();
        cheetah.grids.length = 0;
        cheetah.builds.attempts = 0;
        environment.browser = true;
        scrollTo = vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    });

    afterEach(() => {
        cleanup();
        // Failures left unused must not reach the next test's grid.
        cheetah.builds.attempts = 0;
        cheetah.builds.failures = 0;
        environment.browser = false;
        scrollTo.mockRestore();
    });

    it('tries to build the grid once, then stays on the plain table that shows the rows', async () => {
        const rows = [
            ['north', '11', '12'],
            ['south', '21', '22'],
        ];
        cheetah.builds.failures = 5;
        mount({preview: tablePreview({table_rows: rows, total_rows: rows.length, total_cols: rows[0].length})});

        await waitFor(() => expect(cheetah.builds.attempts).toBeGreaterThanOrEqual(1), WAIT);
        // Settled: a retry is a chain of microtasks and imports, all run before the next task.
        await tick();
        await vi.dynamicImportSettled();
        await new Promise((resolve) => setTimeout(resolve, 0));

        expect.soft(cheetah.builds.attempts, 'grid build attempts').toBe(1);
        const table = within(shell()).queryByRole('table');
        expect.soft(table, 'the fallback table').not.toBeNull();
        const shown = Array.from(table?.querySelectorAll('tr') ?? [], (row) => Array.from(row.querySelectorAll('td'), (cell) => cell.textContent));
        expect.soft(shown, 'the rows in the fallback table').toEqual(rows);
        expect.soft(screen.queryByTestId('file-preview-grid'), 'the grid host is gone').toBeNull();
    });
});

describe('FilePreviewModal — zoom out and pan of a zoomed image', () => {
    const img = () => within(screen.getByTestId('file-preview-image')).getByRole('img');
    /** The zoom cluster is [zoomOut, reset, zoomIn] in DOM order (see the zoom-in test above). */
    const zoomOutButton = () => within(screen.getByTestId('file-preview-zoom-in').parentElement as HTMLElement).getAllByRole('button')[0];

    /** jsdom keeps no scroll position: the stage gets its own, so a pan can be read back. */
    function scrollableStage(): HTMLElement {
        const stage = screen.getByTestId('file-preview-image');
        Object.defineProperty(stage, 'scrollLeft', {value: 0, writable: true, configurable: true});
        Object.defineProperty(stage, 'scrollTop', {value: 0, writable: true, configurable: true});
        return stage;
    }

    const pointer = (pointerId: number, clientX: number, clientY: number, extra: Record<string, unknown> = {}) => ({pointerId, clientX, clientY, pointerType: 'mouse', button: 0, ...extra});

    it('zoom-out steps back by a quarter, and back at 100% returns to the thumbnail', async () => {
        await setupI18n();
        mount({preview: imagePreview()});
        const zoomIn = screen.getByTestId('file-preview-zoom-in');
        await fireEvent.click(zoomIn);
        await fireEvent.click(zoomIn);
        expect(img()).toHaveAttribute('width', '150');

        // zoomOut: 1.5 → 1.25, still above 1 → the full source stays
        await fireEvent.click(zoomOutButton());
        expect(img()).toHaveAttribute('width', '125');
        expect(img()).toHaveAttribute('src', '/files/photo-full.png');

        // zoomOut: 1.25 → 1, the `<= 1` branch resets the viewport → the thumbnail again
        await fireEvent.click(zoomOutButton());
        expect(img()).toHaveAttribute('width', '100');
        expect(img()).toHaveAttribute('src', '/files/photo-thumb.png');
    });

    it('zoom-out at 100% stays at 100%: the image never shrinks below its fitted size', async () => {
        await setupI18n();
        mount({preview: imagePreview()});

        // 1 → 0.75 would be the step; the `<= 1` branch brings it back to 1
        await fireEvent.click(zoomOutButton());
        expect(img()).toHaveAttribute('width', '100');
    });

    it('a zoomed image pans with the drag, and stops at the release of the same pointer', async () => {
        await setupI18n();
        mount({preview: imagePreview()});
        await fireEvent.click(screen.getByTestId('file-preview-zoom-in'));
        const stage = scrollableStage();

        await fireEvent.pointerDown(stage, pointer(1, 100, 100));
        await fireEvent.pointerMove(stage, pointer(1, 70, 60));
        // The content follows the hand: dragging left and up scrolls right and down
        expect(stage.scrollLeft).toBe(30);
        expect(stage.scrollTop).toBe(40);

        // A release by another pointer does not end this drag (stopImagePan's pointer check)
        await fireEvent.pointerUp(stage, pointer(2, 70, 60));
        await fireEvent.pointerMove(stage, pointer(1, 50, 60));
        expect(stage.scrollLeft, 'still dragging after another pointer let go').toBe(50);

        // The release of the same pointer ends it: a later move changes nothing
        await fireEvent.pointerUp(stage, pointer(1, 50, 60));
        await fireEvent.pointerMove(stage, pointer(1, 0, 0));
        expect(stage.scrollLeft).toBe(50);
        expect(stage.scrollTop).toBe(40);
    });

    it('no pan at 100%, and none with a mouse button other than the main one', async () => {
        await setupI18n();
        mount({preview: imagePreview()});
        const stage = scrollableStage();

        // canPanImage is false at zoom 1
        await fireEvent.pointerDown(stage, pointer(1, 100, 100));
        await fireEvent.pointerMove(stage, pointer(1, 50, 50));
        expect(stage.scrollLeft).toBe(0);

        // Zoomed, but a right-button press is not a drag
        await fireEvent.click(screen.getByTestId('file-preview-zoom-in'));
        const zoomedStage = scrollableStage();
        await fireEvent.pointerDown(zoomedStage, pointer(3, 100, 100, {button: 2}));
        await fireEvent.pointerMove(zoomedStage, pointer(3, 50, 50));
        expect(zoomedStage.scrollLeft).toBe(0);
    });
});

describe('FilePreviewModal — table rows in the nested shape', () => {
    it('reads a matrix nested one level deeper as the rows themselves', async () => {
        await setupI18n();
        // normalizeTableRows' nested branch: [[row, row]] → [row, row], 3 columns. Without it the outer
        // array would be one row of two non-string cells: «2 × 2».
        mount({
            preview: tablePreview({
                total_cols: undefined,
                total_rows: 2,
                table_rows: [
                    [
                        ['a', 'b', 'c'],
                        ['d', 'e', 'f'],
                    ],
                ],
            }),
        });

        expect(shell()).toHaveTextContent('2 × 3');
    });
});

describe('FilePreviewModal — formulas in a rendered markdown file', () => {
    const WAIT = {timeout: 3_000};
    let scrollTo: ReturnType<typeof vi.spyOn>;

    // The parser chain (marked, DOMPurify) is imported by the preview on demand: paid here, once, outside every wait.
    beforeAll(async () => {
        await Promise.all([import('marked'), import('dompurify')]);
    }, 60_000);

    beforeEach(async () => {
        await setupI18n();
        environment.browser = true;
        // With `browser` on, ModalBase locks the page's scroll while open: jsdom does not scroll.
        scrollTo = vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
    });

    afterEach(() => {
        cleanup();
        environment.browser = false;
        scrollTo.mockRestore();
    });

    /** The TeX source of each formula KaTeX drew, in order: its MathML keeps it in an annotation. */
    const formulas = (root: HTMLElement) => Array.from(root.querySelectorAll('annotation[encoding="application/x-tex"]')).map((node) => node.textContent);

    it('draws inline and block formulas, keeps the text around them, and leaves code alone', async () => {
        const markdown = ['The area is $x^2$ and the side $y$ here.', '', '$$a+b$$', '', 'Literal `$z$` in code.'].join('\n');
        mount({preview: markdownPreview({text_content: markdown})});
        const rendered = screen.getByTestId('file-preview-markdown-rendered');

        await waitFor(() => expect(formulas(rendered)).toHaveLength(3), WAIT);
        // Two inline formulas in one text node (replaceInlineMath's loop), then the block one
        expect(formulas(rendered)).toEqual(['x^2', 'y', 'a+b']);
        // The block paragraph is drawn in display mode, the inline ones are not
        expect(rendered.querySelectorAll('math[display="block"]')).toHaveLength(1);
        // The text before, between and after the formulas stays
        expect(rendered.textContent).toContain('The area is ');
        expect(rendered.textContent).toContain(' here.');
        // A `$` inside code is code: shouldRenderInlineMath skips it
        expect(rendered.querySelector('code')?.textContent).toBe('$z$');
    });
});

describe('FilePreviewModal — a header double-click fits the column to its content', () => {
    const WAIT = {timeout: 3_000};
    const LONG = 'a much longer value than the column';
    /** Text ruler of the fake canvas: 10 px per character, so a width is the length of the text. */
    const PX = 10;
    /** fitColumnWidth's own constants: padding, floor and ceiling. */
    const PADDING = 24;
    let scrollTo: ReturnType<typeof vi.spyOn>;
    let getContext: ReturnType<typeof vi.spyOn>;

    beforeAll(async () => {
        await import('cheetah-grid');
    });

    beforeEach(async () => {
        await setupI18n();
        cheetah.grids.length = 0;
        environment.browser = true;
        scrollTo = vi.spyOn(window, 'scrollTo').mockImplementation(() => {});
        // jsdom has no canvas: a ruler whose width is the number of characters
        getContext = vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockImplementation((() => ({font: '', measureText: (text: string) => ({width: text.length * PX})})) as never);
    });

    afterEach(() => {
        cleanup();
        environment.browser = false;
        scrollTo.mockRestore();
        getContext.mockRestore();
    });

    type Grid = (typeof cheetah.grids)[number] & {
        listen: Mock;
        setColWidth: Mock;
        invalidate: Mock;
        getCellRect: Mock;
        scrollLeft: number;
    };

    /** The grid the preview built, and the handler it gave the grid for a double-click. */
    async function gridAndDoubleClick(rows: string[][]) {
        mount({preview: tablePreview({table_rows: rows, total_rows: rows.length, total_cols: rows[0].length, sheet_names: ['Only']})});
        await waitFor(() => expect(cheetah.grids).toHaveLength(1), WAIT);
        const grid = cheetah.grids[0] as Grid;
        const entry = grid.listen.mock.calls.find(([type]) => type === 'dblclick_cell');
        expect(entry, 'the preview listens to double-clicks on the grid').toBeDefined();
        const doubleClick = entry![1] as (event: {col: number; row: number; event: MouseEvent}) => void;
        /** A double-click on the header cell `col`, `offset` px right of that cell's left border. */
        const onHeader = (col: number, offset: number, row = 0) => doubleClick({col, row, event: new MouseEvent('dblclick', {clientX: col * 140 + offset - grid.scrollLeft})});
        return {grid, onHeader};
    }

    it('widens the column to its longest value, header included', async () => {
        const {grid, onHeader} = await gridAndDoubleClick([
            ['x', LONG],
            ['y', 'short'],
        ]);

        // Column 2 is the file's column B (column 0 is the row number); a click well inside its header
        onHeader(2, 50);
        expect(grid.setColWidth).toHaveBeenCalledWith(2, LONG.length * PX + PADDING);
        // The grid is told to re-measure and redraw, or the columns after it keep their old place on screen
        expect(grid.invalidate).toHaveBeenCalled();
    });

    it('a click on the border belongs to the column on its left', async () => {
        const {grid, onHeader} = await gridAndDoubleClick([['x', LONG, 'z']]);

        // 3 px right of column 3's left border, within the 6 px grab: column 2 is the one resized
        onHeader(3, 3);
        expect(grid.setColWidth).toHaveBeenCalledWith(2, LONG.length * PX + PADDING);
    });

    it('a scrolled grid counts its scroll for the columns that move', async () => {
        const {grid, onHeader} = await gridAndDoubleClick([['x', 'y', LONG]]);
        grid.scrollLeft = 500;

        // 10 px inside column 3, after a 500 px scroll: without the scroll the pointer would read as far left of the
        // border, and the click would go to column 2
        onHeader(3, 10);
        expect(grid.setColWidth).toHaveBeenCalledWith(3, LONG.length * PX + PADDING);
    });

    it('keeps a short column at the floor and a huge one at the ceiling', async () => {
        const {grid, onHeader} = await gridAndDoubleClick([['x', 'y'.repeat(200)]]);

        // The row numbers and «#» are a few characters: the 56 px floor (and column 0 is never moved left)
        onHeader(0, 2);
        expect(grid.setColWidth).toHaveBeenLastCalledWith(0, 56);
        // 200 characters would be 2024 px: the 720 px ceiling
        onHeader(2, 50);
        expect(grid.setColWidth).toHaveBeenLastCalledWith(2, 720);
    });

    it('a double-click on a data row resizes nothing', async () => {
        const {grid, onHeader} = await gridAndDoubleClick([['x', LONG]]);

        onHeader(2, 50, 1);
        expect(grid.setColWidth).not.toHaveBeenCalled();
    });
});
