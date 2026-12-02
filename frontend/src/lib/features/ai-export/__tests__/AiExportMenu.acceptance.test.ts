// @vitest-environment jsdom
/**
 * AiExportMenu — the acceptance notice before a flagged analysis (78 R1, Vitest + jsdom).
 *
 * An analysis whose catalogue entry says `requires_acceptance` asks the user to accept the developer's notice before
 * anything is requested. What this file pins, on a fixture catalogue where «Protection Strategies» is flagged (the real
 * flag is on «Market regime», pinned by the backend and the E2E):
 * - the press opens the notice and requests nothing; the focus does not start on «Accept»;
 * - «Cancel», Escape and a click on the backdrop close the notice only: the panel stays, nothing is requested;
 * - «Accept» requests once, with the options of the press;
 * - what follows from that press («Use Compact», «Copy anyway», «Copy the ready text») asks nothing again; a new press
 * of the button asks again;
 * - an analysis without the flag, and a dataset, never see it;
 * - the third line keeps its bold opening wherever the language puts it.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';

import AiExportMenu from '../AiExportMenu.svelte';
import {prepareAiExport, type AiExportStep, type PreparedAiExport} from '../aiExportClipboard';
import {reconcileAiExportCatalog} from '../catalog/compatibility';
import type {AiExportSelectionId} from '../catalog/shared';
import {buildAiExportAcceptanceLabels, buildAiExportMenuLabels} from '../ui';
import {backendCatalogFixture, snapshotFixture} from './runtimeFixtures';

const FLAGGED = 'portfolio.protection_strategies';

beforeAll(async () => {
    await setupI18n();
});

beforeEach(() => {
    Object.defineProperty(navigator, 'clipboard', {value: {writeText: vi.fn(async () => undefined)}, configurable: true});
    Object.defineProperty(window, 'isSecureContext', {value: true, configurable: true});
});
afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

function flaggedCompatibility() {
    const catalog = backendCatalogFixture();
    return reconcileAiExportCatalog({...catalog, analyses: catalog.analyses.map((entry) => (entry.id === FLAGGED ? {...entry, requires_acceptance: true} : entry))});
}

/** The menu on the flagged catalogue; `large` makes the prepared text large enough for «Use Compact» to show. */
function mountMenu(defaultSelectionId: AiExportSelectionId, large = false) {
    const compatibility = flaggedCompatibility();
    const onprepare = vi.fn(async (options: Parameters<typeof prepareAiExport>[0]['options'], onstep: (step: AiExportStep) => void): Promise<PreparedAiExport> => {
        const selection = compatibility.byKey.get(`${options.selectionKind}:${options.selectionId}`);
        if (!selection) throw new Error(`missing selection ${options.selectionId}`);
        const prepared = await prepareAiExport({context: {domain: 'portfolio', snapshotAsOf: '2026-03-31', targetCurrency: 'EUR'}, options, compatibility}, {transport: async (request) => snapshotFixture(selection, request.detail_level, request.period), onstep});
        return large ? {...prepared, stats: {...prepared.stats, finalPrompt: {...prepared.stats.finalPrompt, estimatedTokens: 500_000}}} : prepared;
    });
    render(AiExportMenu, {domain: 'portfolio', compatibility, memoryKey: 'portfolio', defaultSelectionId, labels: buildAiExportMenuLabels((key: string) => key, compatibility, 'AI Export'), onprepare, oncopied: vi.fn(), onerror: vi.fn()});
    return {onprepare};
}

async function press(): Promise<void> {
    if (!screen.queryByTestId('ai-export-menu-panel')) await fireEvent.click(screen.getByTestId('ai-export-button'));
    await waitFor(() => expect(screen.getByTestId('ai-export-copy-button')).toBeEnabled());
    await fireEvent.click(screen.getByTestId('ai-export-copy-button'));
}

const notice = () => screen.queryByTestId('ai-export-acceptance-modal');

function noticeBackdrop(): HTMLElement {
    const backdrop = screen.getAllByRole('dialog').find((element) => element.getAttribute('aria-modal') === 'true');
    if (!backdrop) throw new Error('the notice has no modal backdrop');
    return backdrop;
}

describe('a flagged analysis asks first', () => {
    it('opens the notice and requests nothing; the focus is not on «Accept»', async () => {
        const {onprepare} = mountMenu(FLAGGED);
        await press();
        await waitFor(() => expect(notice()).not.toBeNull());
        expect(onprepare).not.toHaveBeenCalled();
        expect(document.activeElement).not.toBe(screen.getByTestId('confirm-modal-confirm'));
    });

    it.each([
        ['Cancel', async () => fireEvent.click(screen.getByTestId('confirm-modal-cancel'))],
        ['Escape', async () => fireEvent.keyDown(noticeBackdrop(), {key: 'Escape'})],
        [
            'a click on the backdrop',
            async () => {
                await fireEvent.mouseDown(noticeBackdrop());
                await fireEvent.click(noticeBackdrop());
            },
        ],
    ])('%s closes the notice only: the panel stays and nothing is requested', async (_label, close) => {
        const {onprepare} = mountMenu(FLAGGED);
        await press();
        await waitFor(() => expect(notice()).not.toBeNull());
        await close();
        await waitFor(() => expect(notice()).toBeNull());
        expect(screen.getByTestId('ai-export-menu-panel')).toBeInTheDocument();
        expect(onprepare).not.toHaveBeenCalled();
    });

    it('«Accept» requests once, with the options of the press', async () => {
        const {onprepare} = mountMenu(FLAGGED);
        await press();
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
        await waitFor(() => expect(onprepare).toHaveBeenCalledTimes(1));
        expect(onprepare.mock.calls[0][0]).toMatchObject({selectionKind: 'analysis', selectionId: FLAGGED});
        expect(notice()).toBeNull();
    });

    it('«Use Compact» follows the accepted press without asking; a new press asks again', async () => {
        const {onprepare} = mountMenu(FLAGGED, true);
        await press();
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
        await fireEvent.click(await screen.findByTestId('ai-export-use-compact'));
        await waitFor(() => expect(onprepare).toHaveBeenCalledTimes(2));
        expect(onprepare.mock.calls[1][0]).toMatchObject({selectionId: FLAGGED, detailLevel: 'compact'});
        expect(notice()).toBeNull();

        await press();
        await waitFor(() => expect(notice()).not.toBeNull());
        expect(onprepare).toHaveBeenCalledTimes(2);
    });
});

describe('a large text after the accepted press', () => {
    it('«Copy anyway» copies without asking again and without a new request', async () => {
        const {onprepare} = mountMenu(FLAGGED, true);
        await press();
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
        await fireEvent.click(await screen.findByTestId('ai-export-copy-anyway'));
        await waitFor(() => expect(screen.queryByTestId('ai-export-menu-panel')).toBeNull());
        expect(notice()).toBeNull();
        expect(onprepare).toHaveBeenCalledTimes(1);
    });
});

describe('a copy the browser refused after the accepted press', () => {
    it('«Copy the ready text» copies without asking again and without a new request', async () => {
        const writeText = vi.fn().mockRejectedValueOnce(Object.assign(new Error('Document is not focused'), {name: 'NotAllowedError'}));
        Object.defineProperty(navigator, 'clipboard', {value: {writeText}, configurable: true});
        // The shared writer's fallback has no transport either in jsdom
        Object.defineProperty(document, 'execCommand', {value: () => false, configurable: true});
        const {onprepare} = mountMenu(FLAGGED);
        await press();
        await fireEvent.click(await screen.findByTestId('confirm-modal-confirm'));
        const ready = await screen.findByTestId('ai-export-copy-ready');
        writeText.mockResolvedValueOnce(undefined);
        await fireEvent.click(ready);
        await waitFor(() => expect(screen.queryByTestId('ai-export-menu-panel')).toBeNull());
        expect(notice()).toBeNull();
        expect(onprepare).toHaveBeenCalledTimes(1);
        expect(writeText).toHaveBeenCalledTimes(2);
    });
});

describe('without the flag nothing changes', () => {
    it.each([['an analysis', 'portfolio.pac_planning'] as const, ['a dataset', 'portfolio.overview_and_history'] as const])('%s is requested at the press', async (_label, id) => {
        const {onprepare} = mountMenu(id);
        await press();
        await waitFor(() => expect(onprepare).toHaveBeenCalledTimes(1));
        expect(notice()).toBeNull();
    });
});

describe('the third line', () => {
    it('keeps its bold opening where the language puts it', () => {
        const t = (key: string, options?: {values?: Record<string, unknown>}) => (key === 'aiExport.acceptance.line3' ? `Before ${String(options?.values?.strong)} : after.` : key);
        const labels = buildAiExportAcceptanceLabels(t);
        expect([labels.line3Before, labels.line3Strong, labels.line3After]).toEqual(['Before ', 'aiExport.acceptance.line3Strong', ' : after.']);
    });

    it('is drawn with the bold part in its own element', async () => {
        mountMenu(FLAGGED);
        await press();
        const line = await screen.findByTestId('ai-export-acceptance-line3');
        expect(line.querySelector('strong')?.textContent).toBe('aiExport.acceptance.line3Strong');
    });
});
