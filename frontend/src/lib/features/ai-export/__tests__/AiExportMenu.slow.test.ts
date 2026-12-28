// @vitest-environment jsdom
/**
 * AiExportMenu — an export that takes longer than usual (EX-P5, release 1.5).
 *
 * The server builds one export at a time, so a request may wait for the others. The page cannot tell a wait from a slow
 * calculation: after `AI_EXPORT_SLOW_AFTER_MS` it says that it takes longer and that others may be running. A menu that
 * closes abandons its request, so the server gives its place to the next one.
 */
import {afterEach, beforeAll, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n} from '$test/component';

import AiExportMenu from '../AiExportMenu.svelte';
import {prepareAiExport, type AiExportStep, type PreparedAiExport} from '../aiExportClipboard';
import {AI_EXPORT_SLOW_AFTER_MS, type AiExportOptionsSelection} from '../aiExportOptions';
import {buildAiExportMenuLabels} from '../ui';
import {compatibilityFixture, selectionFixture, snapshotFixture} from './runtimeFixtures';

beforeAll(async () => {
    await setupI18n();
});
beforeEach(() => {
    vi.useFakeTimers();
    Object.defineProperty(navigator, 'clipboard', {value: {writeText: vi.fn(async () => {})}, configurable: true});
    Object.defineProperty(window, 'isSecureContext', {value: true, configurable: true});
});
afterEach(() => {
    cleanup();
    vi.useRealTimers();
});

/** The menu open, its server silent until `answer()`; `signals` holds the one each request received. */
function openMenu() {
    const compatibility = compatibilityFixture();
    const selection = selectionFixture('dataset', 'portfolio.overview_and_history');
    const signals: (AbortSignal | undefined)[] = [];
    let answer: () => void = () => {};
    let fail: () => void = () => {};
    const onprepare = vi.fn(
        (options: AiExportOptionsSelection, onstep: (step: AiExportStep) => void, signal?: AbortSignal): Promise<PreparedAiExport> =>
            prepareAiExport(
                {context: {domain: 'portfolio', snapshotAsOf: '2026-03-31', targetCurrency: 'EUR'}, options, compatibility},
                {
                    transport: (request, received) => {
                        signals.push(received);
                        return new Promise((resolve, reject) => {
                            answer = () => resolve(snapshotFixture(selection, request.detail_level, request.period));
                            fail = () => reject(new Error('refused'));
                        });
                    },
                    onstep,
                    signal,
                },
            ),
    );
    const onerror = vi.fn();
    const oncopied = vi.fn();
    const view = render(AiExportMenu, {domain: 'portfolio', compatibility, memoryKey: 'portfolio', defaultSelectionId: 'portfolio.overview_and_history', labels: buildAiExportMenuLabels((key: string) => key, compatibility, 'AI Export'), onprepare, oncopied, onerror});
    return {signals, answer: () => answer(), fail: () => fail(), onerror, oncopied, unmount: view.unmount};
}

async function press(): Promise<void> {
    await fireEvent.click(screen.getByTestId('ai-export-button'));
    await vi.advanceTimersByTimeAsync(0);
    await fireEvent.click(screen.getByTestId('ai-export-copy-button'));
    await vi.advanceTimersByTimeAsync(0);
}

describe('an export that takes longer than usual', () => {
    it('says so only after the usual time, beside the step, and stops saying it once the server answers', async () => {
        const menu = openMenu();
        await press();
        expect(screen.getByTestId('ai-export-progress')).toHaveAttribute('data-step', 'request');
        await vi.advanceTimersByTimeAsync(AI_EXPORT_SLOW_AFTER_MS - 1000);
        expect(screen.queryByTestId('ai-export-slow')).toBeNull();
        await vi.advanceTimersByTimeAsync(1001);
        expect(screen.getByTestId('ai-export-slow')).toHaveTextContent('aiExport.slow');
        menu.answer();
        await vi.advanceTimersByTimeAsync(0);
        await vi.advanceTimersByTimeAsync(0);
        expect(screen.queryByTestId('ai-export-slow')).toBeNull();
    });

    it('starts counting again at the next export of the same panel', async () => {
        const menu = openMenu();
        await press();
        await vi.advanceTimersByTimeAsync(AI_EXPORT_SLOW_AFTER_MS + 1);
        expect(screen.getByTestId('ai-export-slow')).toBeInTheDocument();
        menu.fail();
        await vi.advanceTimersByTimeAsync(0);
        expect(menu.onerror).toHaveBeenCalledTimes(1);
        await fireEvent.click(screen.getByTestId('ai-export-copy-button'));
        await vi.advanceTimersByTimeAsync(0);
        expect(screen.getByTestId('ai-export-progress')).toBeInTheDocument();
        expect(screen.queryByTestId('ai-export-slow')).toBeNull();
    });
});

describe('a menu that closes abandons its request', () => {
    it('aborts it when the panel closes, without an error', async () => {
        const menu = openMenu();
        await press();
        expect(menu.signals).toHaveLength(1);
        expect(menu.signals[0]?.aborted).toBe(false);
        await fireEvent.keyDown(document, {key: 'Escape'});
        await vi.advanceTimersByTimeAsync(0);
        expect(menu.signals[0]?.aborted).toBe(true);
        expect(menu.onerror).not.toHaveBeenCalled();
    });

    it('aborts it when the user leaves the page', async () => {
        const menu = openMenu();
        await press();
        expect(menu.signals[0]?.aborted).toBe(false);
        menu.unmount();
        expect(menu.signals[0]?.aborted).toBe(true);
    });
});
