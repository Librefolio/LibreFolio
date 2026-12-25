// @vitest-environment jsdom
/**
 * AiExportMenu — a user who owns no broker sees why a choice is off before the click (EX-S1 L10b, Vitest + jsdom).
 *
 * The catalog says which selections read the user's brokers (`reads_brokers`, the backend's own rule); whether the user
 * owns a broker comes from the brokers the Dashboard reads (`getOwnedBrokers`), at each opening of the menu. What this
 * file pins, with that fact stubbed:
 * - no owned broker: `asset.position_and_history` stays in the list, off, with its reason under it; `asset.market_history`
 *   is on; a starting choice that is off gives way to the first one on;
 * - an owned broker, or a fact not known (the brokers did not load): nothing is off — the backend's 422 stays the net;
 * - a domain where every choice reads brokers (the Dashboard): the prepare button is off with the same reason.
 * States are read from `aria-*` and `data-*`, never from a translation.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, setupI18n, waitFor} from '$test/component';

import AiExportMenu from '../AiExportMenu.svelte';
import type {AiExportOwnsBroker} from '../aiExportAvailability';
import type {AiExportSelectionId} from '../catalog/shared';
import {buildAiExportMenuLabels} from '../ui';
import {compatibilityFixture} from './runtimeFixtures';

const POSITION = 'asset.position_and_history';
const MARKET = 'asset.market_history';

beforeAll(async () => {
    await setupI18n();
});

afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
});

async function openMenu(domain: 'asset' | 'portfolio', defaultSelectionId: AiExportSelectionId, owns: AiExportOwnsBroker) {
    const compatibility = compatibilityFixture();
    const readOwnsBroker = vi.fn(async () => owns);
    render(AiExportMenu, {
        domain,
        compatibility,
        memoryKey: domain === 'asset' ? 'asset:1' : 'portfolio',
        defaultSelectionId,
        labels: buildAiExportMenuLabels((key: string) => key, compatibility, 'AI Export'),
        readOwnsBroker,
        onprepare: vi.fn(),
        oncopied: vi.fn(),
        onerror: vi.fn(),
    });
    await fireEvent.click(screen.getByTestId('ai-export-button'));
    await waitFor(() => expect(readOwnsBroker).toHaveBeenCalled());
}

async function openSelection(): Promise<void> {
    await fireEvent.click(screen.getByTestId('ai-export-selection-button'));
}

function option(id: string): HTMLElement {
    return screen.getByTestId(`ai-export-selection-option-${id}`);
}

describe('a user who owns no broker', () => {
    it('sees the position dataset off with its reason, the market one on, and starts on the first one on', async () => {
        await openMenu('asset', POSITION, false);
        await openSelection();

        await waitFor(() => expect(option(POSITION)).toHaveAttribute('aria-disabled', 'true'));
        expect(screen.getByTestId(`ai-export-selection-option-${POSITION}-reason`)).toHaveAttribute('data-reason-code', 'no_owned_brokers');
        expect(option(MARKET)).toHaveAttribute('aria-disabled', 'false');
        expect(screen.queryByTestId(`ai-export-selection-option-${MARKET}-reason`)).toBeNull();
        // The starting choice was off: the panel starts on the first one on.
        expect(option(MARKET)).toHaveAttribute('aria-selected', 'true');
        // A click on the choice that is off changes nothing: the list stays open, the choice stays.
        await fireEvent.click(option(POSITION));
        expect(option(MARKET)).toHaveAttribute('aria-selected', 'true');
        expect(option(POSITION)).toHaveAttribute('aria-selected', 'false');
    });

    it('on the Dashboard, where every choice reads brokers, finds the prepare button off with the same reason', async () => {
        await openMenu('portfolio', 'portfolio.overview_and_history', false);
        await waitFor(() => expect(screen.getByTestId('ai-export-copy-button')).toHaveAttribute('data-disabled-reason', 'no_owned_brokers'));
        expect(screen.getByTestId('ai-export-copy-button')).toHaveAttribute('aria-disabled', 'true');
        // The reason is in view before any click, under the selection.
        expect(screen.getByTestId('ai-export-selection-reason')).toHaveAttribute('data-reason-code', 'no_owned_brokers');
    });
});

describe('nothing is off when the user owns a broker, or when the fact is not known', () => {
    it.each([
        ['owns a broker', true],
        ['the brokers did not load', undefined],
    ] as const)('%s: the position dataset is on and stays the starting choice', async (_case, owns) => {
        await openMenu('asset', POSITION, owns);
        await openSelection();
        expect(option(POSITION)).toHaveAttribute('aria-disabled', 'false');
        expect(option(POSITION)).toHaveAttribute('aria-selected', 'true');
        expect(screen.queryByTestId(`ai-export-selection-option-${POSITION}-reason`)).toBeNull();
        expect(screen.getByTestId('ai-export-copy-button')).not.toHaveAttribute('data-disabled-reason');
        expect(screen.queryByTestId('ai-export-selection-reason')).toBeNull();
    });

    it('the request of the brokers fails: the prepare button stays on, and gives no reason', async () => {
        const written = vi.spyOn(console, 'error').mockImplementation(() => {});
        const compatibility = compatibilityFixture();
        render(AiExportMenu, {
            domain: 'portfolio',
            compatibility,
            memoryKey: 'portfolio',
            defaultSelectionId: 'portfolio.overview_and_history',
            labels: buildAiExportMenuLabels((key: string) => key, compatibility, 'AI Export'),
            onprepare: vi.fn(),
            oncopied: vi.fn(),
            onerror: vi.fn(),
        });
        await fireEvent.click(screen.getByTestId('ai-export-button'));
        await waitFor(() => expect(written).toHaveBeenCalledWith('[API]', expect.stringContaining('/brokers'), expect.anything()));
        await new Promise((done) => setTimeout(done));
        expect(screen.getByTestId('ai-export-copy-button')).not.toHaveAttribute('data-disabled-reason');
        expect(screen.getByTestId('ai-export-copy-button')).toBeEnabled();
    });
});
