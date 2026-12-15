/**
 * The row the Transactions page marks: the one `?highlight=` names (waiting for the list, asking it by id when it is not
 * there, then opening its view) and the partner or parent a 🔗 leads to.
 */
import {browser} from '$app/environment';
import {replaceState} from '$app/navigation';
import {tick} from 'svelte';
import {getClientSessionGeneration, isClientSessionCurrent} from '$lib/stores/app/clientSession';
import type TransactionsTable from '../TransactionsTable.svelte';
import type {TXReadItem} from '../types';
import {fetchTransactionById, type TransactionsListState} from './transactionsList.svelte';

export interface TransactionsHighlightDeps {
    list: TransactionsListState;
    table: () => TransactionsTable | undefined;
    currentUrl: () => URL;
    pageState: () => App.PageState;
    openView: (row: TXReadItem) => void;
}

export function createTransactionsHighlight({list, table, currentUrl, pageState, openView}: TransactionsHighlightDeps) {
    let highlightClearTimer: ReturnType<typeof setTimeout> | null = null;
    /** The row marked by the last highlight: the mark stays on it until the next highlight or the end of the page (W-B76). */
    let markedRow: HTMLElement | null = null;
    /** The `?highlight=` value already being followed. */
    let lastHighlightParam: string | null = null;
    let highlightConsumeSeq = 0;
    /** The transaction whose view the highlight opened: its row is marked again when the view closes. */
    let viewedTxId: number | null = null;

    function pulseElement(el: HTMLElement) {
        if (highlightClearTimer != null) clearTimeout(highlightClearTimer);
        if (markedRow && markedRow !== el) markedRow.removeAttribute('data-highlighted');
        el.classList.remove('tx-row-highlight');
        void el.offsetWidth; // force reflow → restart animation
        el.classList.add('tx-row-highlight');
        // The pulse is over in 1.4 s; this mark says which row was opened, to the user (a bar on the row) and to a test.
        el.setAttribute('data-highlighted', 'true');
        markedRow = el;
        el.scrollIntoView({behavior: 'smooth', block: 'center'});
        highlightClearTimer = setTimeout(() => {
            el.classList.remove('tx-row-highlight');
            highlightClearTimer = null;
        }, 1600);
    }

    function parseHighlightId(raw: string | null): number | null {
        if (!raw) return null;
        const id = Number(raw);
        return Number.isInteger(id) && id > 0 ? id : null;
    }

    function cleanHighlightParam(expectedRaw?: string) {
        if (!browser) return;
        const currentRaw = currentUrl().searchParams.get('highlight');
        if (!currentRaw || (expectedRaw != null && currentRaw !== expectedRaw)) return;
        const url = new URL(currentUrl());
        url.searchParams.delete('highlight');
        replaceState(`${url.pathname}${url.search}${url.hash}`, pageState());
    }

    function rowFromTestId(txId: number): HTMLElement | null {
        const marker =
            document.querySelector<HTMLElement>(`[data-testid="tx-id-${txId}"]`) ??
            document.querySelector<HTMLElement>(`[data-testid="tx-type-icon-${txId}"]`) ??
            document.querySelector<HTMLElement>(`[data-testid="tx-cash-cell-${txId}"]`) ??
            document.querySelector<HTMLElement>(`[data-testid="tx-desc-${txId}"]`) ??
            document.querySelector<HTMLElement>(`[data-testid="tx-tag-list-${txId}"]`);
        const row = marker?.closest('tr');
        return row instanceof HTMLElement ? row : null;
    }

    function findTransactionElement(txId: number): HTMLElement | null {
        return rowFromTestId(txId) ?? document.querySelector<HTMLElement>(`[data-row-id="tx-${txId}"]`) ?? document.querySelector<HTMLElement>(`[data-row-id="ghost-${txId}"]`);
    }

    async function waitForDomFrame(): Promise<void> {
        await tick();
        await new Promise<void>((resolve) => requestAnimationFrame(() => resolve()));
    }

    async function waitForTransactionsTable(): Promise<void> {
        for (let i = 0; i < 60; i++) {
            if (!list.loading && table()) {
                await waitForDomFrame();
                return;
            }
            await waitForDomFrame();
        }
    }

    async function resolveHighlightedTransaction(txId: number): Promise<TXReadItem | null> {
        const sessionGeneration = getClientSessionGeneration();
        const loaded = list.find(txId);
        if (loaded) return loaded;
        const fetched = await fetchTransactionById(txId);
        if (!fetched || !isClientSessionCurrent(sessionGeneration)) return null;
        if (await list.merge(fetched, sessionGeneration)) await waitForDomFrame();
        return isClientSessionCurrent(sessionGeneration) ? fetched : null;
    }

    async function pulseTransactionRow(txId: number): Promise<boolean> {
        if (!browser) return false;
        await waitForDomFrame();
        let el = findTransactionElement(txId);
        if (!el) {
            await table()?.navigateToPartner(txId);
            await waitForDomFrame();
            el = findTransactionElement(txId);
        }
        if (!el) {
            table()?.getTableRef()?.navigateToRowId(`tx-${txId}`);
            await waitForDomFrame();
            el = findTransactionElement(txId);
        }
        if (!el) return false;
        pulseElement(el);
        return true;
    }

    async function consumeHighlightParam(raw: string): Promise<void> {
        const token = ++highlightConsumeSeq;
        const txId = parseHighlightId(raw);
        if (txId == null) {
            cleanHighlightParam(raw);
            return;
        }

        await waitForTransactionsTable();
        if (token !== highlightConsumeSeq) return;

        const row = await resolveHighlightedTransaction(txId);
        if (token !== highlightConsumeSeq) return;
        if (!row) {
            cleanHighlightParam(raw);
            return;
        }

        await pulseTransactionRow(txId);
        if (token !== highlightConsumeSeq) return;
        viewedTxId = txId;
        openView(row);
        cleanHighlightParam(raw);
    }

    function findPartnerElement(partnerId: number): HTMLElement | null {
        return document.querySelector<HTMLElement>(`[data-row-id="tx-${partnerId}"]`) ?? document.querySelector<HTMLElement>(`[data-row-id="ghost-${partnerId}"]`);
    }

    /** The 🔗 of a row: goes to its partner or its parent, on whatever page it is. */
    async function openLinked(row: TXReadItem) {
        // A pair's partner, or (F5) the parent of a linked charge.
        const parentId = (row.parent_transaction_id ?? 0) > 0 ? row.parent_transaction_id! : null;
        const partnerId = row.related_transaction_id ?? parentId;
        if (partnerId == null) return;

        // Try current page first (fast path).
        let el = findPartnerElement(partnerId);
        if (el) {
            pulseElement(el);
            return;
        }

        // Partner on a different page — navigate there, then pulse.
        await table()?.navigateToPartner(partnerId);

        el = findPartnerElement(partnerId);
        if (el) {
            pulseElement(el);
            return;
        }
        // F5: a parent the filters hide (a filter on the type) opens in the view window instead.
        if (parentId !== null) {
            const parent = list.mainRows.find((r) => r.id === parentId);
            if (parent) openView(parent);
        }
    }

    /** The page's `?highlight=` value, each time it changes. */
    function follow(raw: string | null): void {
        if (!raw) {
            lastHighlightParam = null;
            return;
        }
        if (raw === lastHighlightParam) return;
        lastHighlightParam = raw;
        void consumeHighlightParam(raw);
    }

    return {
        follow,
        openLinked,
        /** The view window closed. */
        viewClosed() {
            if (viewedTxId == null) return;
            const txId = viewedTxId;
            viewedTxId = null;
            void pulseTransactionRow(txId);
        },
        /** The view goes on to the editor: nothing to mark when it closes. */
        forgetView() {
            viewedTxId = null;
        },
        destroy() {
            markedRow?.removeAttribute('data-highlighted');
            markedRow = null;
        },
    };
}
