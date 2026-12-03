<!--
  DataTablePagination - Floating pagination controls for DataTable
-->
<script lang="ts">
    import {t} from '$lib/i18n';
    import {ChevronLeft, ChevronRight} from 'lucide-svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {getFixedDropdownPosition} from '$lib/utils/layout/dropdownPosition';

    interface Props {
        pageIndex: number;
        pageSize: number;
        totalItems: number;
        pageSizeOptions: number[];
        onPageChange: (pageIndex: number) => void;
        onPageSizeChange: (pageSize: number) => void;
        /** The number of pages, when the table cut them itself and they are not `ceil(totalItems / pageSize)` (66 F7-c1:
         *  `DataTable`'s `opensPage`, a group overflowing a page). Absent: computed from the items, as always. */
        pageCount?: number;
        /** 77 SEL-A: the pager is the second row of a table's dock, under its selection actions: the dock is the balloon
         *  then. A prop, not a second instance, so the pager is never remounted when the actions come and go. */
        docked?: boolean;
    }

    let {pageIndex, pageSize, totalItems, pageSizeOptions, onPageChange, onPageSizeChange, pageCount, docked = false}: Props = $props();

    let totalPages = $derived(pageCount !== undefined ? Math.max(1, pageCount) : Math.max(1, Math.ceil(totalItems / pageSize)));
    let currentPage = $derived(pageIndex + 1);
    let canPrevPage = $derived(pageIndex > 0);
    let canNextPage = $derived(pageIndex < totalPages - 1);
    let pageInputValue = $state('');

    // Custom dropdown state
    let showDropdown = $state(false);
    let dropdownRef: HTMLDivElement | null = $state(null);
    let dropdownPanel: HTMLDivElement | null = $state(null);
    let dropdownPosition = $state({left: 0, top: 0});

    $effect(() => {
        if (!showDropdown || !dropdownRef || !dropdownPanel) return;
        const anchor = dropdownRef;
        const panel = dropdownPanel;
        const updatePosition = () => {
            dropdownPosition = getFixedDropdownPosition(anchor, panel, 'start');
        };
        updatePosition();
        window.addEventListener('resize', updatePosition);
        window.addEventListener('scroll', updatePosition, true);
        return () => {
            window.removeEventListener('resize', updatePosition);
            window.removeEventListener('scroll', updatePosition, true);
        };
    });

    $effect(() => {
        pageInputValue = String(currentPage);
    });

    // Close dropdown on click outside
    $effect(() => {
        if (showDropdown) {
            const handleClickOutside = (e: MouseEvent) => {
                if (dropdownRef && !dropdownRef.contains(e.target as Node)) {
                    showDropdown = false;
                }
            };
            document.addEventListener('click', handleClickOutside);
            return () => document.removeEventListener('click', handleClickOutside);
        }
    });

    function getPageNumbers(): (number | 'ellipsis')[] {
        if (totalPages <= 7) return Array.from({length: totalPages}, (_, i) => i + 1);
        const pages: (number | 'ellipsis')[] = [1];
        const start = Math.max(2, currentPage - 1);
        const end = Math.min(totalPages - 1, currentPage + 1);
        if (start > 2) pages.push('ellipsis');
        for (let i = start; i <= end; i++) pages.push(i);
        if (end < totalPages - 1) pages.push('ellipsis');
        if (totalPages > 1) pages.push(totalPages);
        return pages;
    }

    function goToPage(page: number) {
        if (page >= 1 && page <= totalPages) onPageChange(page - 1);
    }

    function handlePageInputKeydown(e: KeyboardEvent) {
        if (e.key === 'Enter') {
            const page = parseInt(pageInputValue, 10);
            if (!isNaN(page)) goToPage(page);
            (e.target as HTMLInputElement).blur();
        } else if (e.key === 'Escape') {
            pageInputValue = String(currentPage);
            (e.target as HTMLInputElement).blur();
        }
    }

    function handlePageInputBlur() {
        const page = parseInt(pageInputValue, 10);
        if (!isNaN(page) && page >= 1 && page <= totalPages) goToPage(page);
        else pageInputValue = String(currentPage);
    }

    function selectPageSize(size: number) {
        onPageSizeChange(size === 0 ? 999999 : size);
        showDropdown = false;
    }

    function getDisplayPageSize(): number {
        return pageSize >= 999999 ? 0 : pageSize;
    }

    function formatPageSize(size: number): string {
        return size === 0 ? '∞' : String(size);
    }
</script>

<div class="pagination-container" class:docked data-testid="data-table-pagination" data-docked={docked ? 'true' : 'false'}>
    <div class="pagination-balloon">
        <!-- Row 1: Page size + label + total (groups together on mobile) -->
        <div class="pagination-row-top">
            <!-- 77 SEL-D1: with a single page size there is nothing to choose (Q-SEL-17): no selector, the total stays. -->
            {#if pageSizeOptions.length > 1}
                <div bind:this={dropdownRef} class="page-size-selector">
                    <!-- 85 BTN-3 (D9): a Button that opens the list of sizes (`expanded`); its word is the size, its name «<size> per page».
                         `page-size-btn` stays: a marker the E2E fixture `paging.ts` and the unit tests read. -->
                    <Button
                        variant="secondary"
                        size="sm"
                        label="{formatPageSize(getDisplayPageSize())} {$t('table.perPage') || 'per page'}"
                        shortLabel={formatPageSize(getDisplayPageSize())}
                        expanded={showDropdown}
                        class="page-size-btn"
                        onclick={() => (showDropdown = !showDropdown)}
                        aria-haspopup="listbox"
                        data-testid="pagination-size-trigger"
                    />
                    {#if showDropdown}
                        <!-- The sizes are a choice, not buttons (D9): options in a listbox, the chosen one `aria-selected`. -->
                        <div class="page-size-dropdown" role="listbox" aria-label={$t('table.perPage') || 'per page'} bind:this={dropdownPanel} style:left={`${dropdownPosition.left}px`} style:top={`${dropdownPosition.top}px`} data-testid="pagination-size-menu">
                            {#each pageSizeOptions as size}
                                <button type="button" role="option" class="dropdown-option" aria-selected={getDisplayPageSize() === size ? 'true' : 'false'} onclick={() => selectPageSize(size)} data-testid={`pagination-size-option-${size}`}>
                                    {formatPageSize(size)}
                                </button>
                            {/each}
                        </div>
                    {/if}
                    <!-- 77 SEL-D2: below 480 px the words leave; the trigger's name keeps them. -->
                    <span class="page-size-label" aria-hidden="true">{$t('table.perPage') || 'per page'}</span>
                </div>
                <div class="divider desktop-only"></div>
            {/if}
            <div class="total-info" data-testid="pagination-total"><span class="total-text">{totalItems} {$t('table.items') || 'items'}</span></div>
        </div>

        <!-- Row 2: Page navigation -->
        <div class="pagination-row-bottom">
            <!-- 85 BTN-3 (D9): icon Buttons, named; `dense`, as every control of this row sits beside its neighbour. -->
            <Button variant="ghost" size="sm" display="icon" dense icon={ChevronLeft} label={$t('table.previousPage')} disabled={!canPrevPage} onclick={() => goToPage(currentPage - 1)} data-testid="pagination-prev" />
            <div class="page-numbers">
                {#each getPageNumbers() as page}
                    {#if page === 'ellipsis'}
                        <span class="ellipsis">…</span>
                    {:else if page === currentPage}
                        <!-- The current page is the field where another one is typed (D9: `aria-current`). -->
                        <input
                            type="text"
                            class="page-input"
                            aria-current="page"
                            aria-label={$t('table.currentPage')}
                            bind:value={pageInputValue}
                            onkeydown={handlePageInputKeydown}
                            onblur={handlePageInputBlur}
                            onclick={(e) => {
                                const el = e.target;
                                if (el instanceof HTMLInputElement) el.select();
                            }}
                        />
                    {:else}
                        <!-- `page-btn` stays: a marker the unit tests read. The word is the number, the name «Page N». -->
                        <Button variant="ghost" size="sm" dense label={$t('table.pageN', {values: {page}})} shortLabel={String(page)} class="page-btn" onclick={() => goToPage(page)} />
                    {/if}
                {/each}
            </div>
            <Button variant="ghost" size="sm" display="icon" dense icon={ChevronRight} label={$t('table.nextPage')} disabled={!canNextPage} onclick={() => goToPage(currentPage + 1)} data-testid="pagination-next" />
        </div>
    </div>
</div>

<style>
    /* Lifted above a page's fixed selection panel (Q-SEL-7): `--lf-pager-lift`, set by that page on its own content (Asset,
       SEL-B), never on the document, so a table inside a dialog over the page stays where it is. */
    .pagination-container {
        position: sticky;
        bottom: calc(1rem + var(--lf-pager-lift, 0px));
        display: flex;
        justify-content: center;
        padding: 0.5rem 0;
        pointer-events: none;
        z-index: 30;
    }

    .pagination-balloon {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 0.5rem;
        padding: 0.5rem 1rem;
        background: var(--lf-surface-card);
        border: 1px solid var(--lf-border-subtle);
        border-radius: 1rem;
        box-shadow: 0 4px 6px -1px var(--lf-shadow-card);
        pointer-events: auto;
        max-width: calc(100vw - 2rem);
    }

    /* 77 SEL-A: the second row of a table's dock. The dock is sticky and draws the card; the pager sits in it on the
       panel's surface, under a rule. */
    .pagination-container.docked {
        position: static;
        padding: 0;
        z-index: auto;
    }

    .pagination-container.docked .pagination-balloon {
        max-width: none;
        border: 0;
        border-top: 1px solid var(--lf-border-subtle);
        border-radius: 0 0 15px 15px;
        background: var(--lf-surface-panel);
        box-shadow: none;
    }

    /* Row layout */
    .pagination-row-top {
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }

    .pagination-row-bottom {
        display: flex;
        align-items: center;
        gap: 0.25rem;
    }

    /* Custom page size dropdown */
    .page-size-selector {
        position: relative;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .page-size-dropdown {
        position: fixed;
        min-width: 60px;
        background: var(--lf-surface-card);
        border: 1px solid var(--lf-border-raised);
        border-radius: 8px;
        box-shadow: 0 4px 12px var(--lf-shadow-raised);
        max-height: calc(100vh - 1rem);
        overflow-y: auto;
        z-index: 10;
    }

    .dropdown-option {
        display: block;
        width: 100%;
        padding: 0.5rem 0.75rem;
        font-size: 0.8125rem;
        text-align: left;
        border: none;
        background: transparent;
        color: var(--lf-text-secondary);
        cursor: pointer;
        transition: all 0.1s;
    }

    .dropdown-option:hover {
        background: var(--lf-surface-hover);
    }

    .dropdown-option[aria-selected='true'] {
        background: var(--lf-selected);
        color: var(--lf-link);
        font-weight: 500;
    }

    .page-size-label {
        font-size: 0.75rem;
        color: var(--lf-text-muted);
        white-space: nowrap;
    }

    .divider {
        width: 1px;
        height: 1.5rem;
        background: var(--lf-border-subtle);
    }

    .page-numbers {
        display: flex;
        align-items: center;
        gap: 0.125rem;
    }

    .page-input {
        width: 36px;
        height: 28px;
        text-align: center;
        font-size: 0.8125rem;
        font-weight: 500;
        border: 1px solid var(--lf-checked);
        border-radius: 6px;
        background: var(--lf-selected);
        color: var(--lf-link);
    }

    .page-input:focus {
        outline: none;
        box-shadow: 0 0 0 2px color-mix(in oklab, var(--lf-focus) 20%, transparent);
    }

    .ellipsis {
        display: flex;
        align-items: center;
        justify-content: center;
        width: 20px;
        height: 28px;
        color: var(--lf-text-muted);
        font-size: 0.75rem;
    }

    .total-info {
        display: flex;
        align-items: center;
    }

    .total-text {
        font-size: 0.75rem;
        color: var(--lf-text-muted);
        white-space: nowrap;
    }

    /* Desktop: single row */
    @media (min-width: 481px) {
        .pagination-balloon {
            flex-direction: row;
            border-radius: 9999px;
            gap: 0.75rem;
        }

        .pagination-row-top {
            gap: 0.75rem;
        }
    }

    /* Mobile. 77 SEL-D2: the words «per page» leave, and the balloon is a row that wraps by itself: with few pages the
       size, the total and the pages share one line; with many, the pages go below, as before. */
    @media (max-width: 480px) {
        .pagination-balloon {
            flex-direction: row;
            flex-wrap: wrap;
            justify-content: center;
            column-gap: 0.75rem;
        }

        .page-size-label {
            display: none;
        }

        .pagination-container {
            bottom: calc(0.5rem + var(--lf-pager-lift, 0px));
            padding: 0.5rem;
        }

        .pagination-balloon {
            padding: 0.75rem 1rem;
        }

        .desktop-only {
            display: none;
        }
    }
</style>
