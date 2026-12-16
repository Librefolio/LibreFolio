/**
 * The column preferences of a DataTable, saved per user and per `storageKey`: which columns are visible, their
 * order, their widths and the page size. The component calls `load()` when it mounts and `syncColumns()` from
 * an effect; both keep the preferences of a column that is absent now.
 */
import {getUserStorageKey} from '$lib/utils/storage';
import {reorderKeepingAbsent, withNewColumns} from './dataTableLogic';
import type {ColumnDef, ColumnWidthsState, VisibilityState} from './types';

interface ColumnPreferencesInput<T> {
    columns: () => ColumnDef<T>[];
    storageKey: () => string;
    defaultPageSize: () => number;
}

export function createColumnPreferences<T>(input: ColumnPreferencesInput<T>) {
    // Column visibility — persist only EXPLICIT user overrides, never the full map. This
    // way a column's dynamic `hiddenByDefault` (which can flip once data loads, e.g. the
    // lots table's net-cost columns that appear only when an asset has FEE/TAX) is always
    // honored as the live default, and a stale persisted value can't keep a should-be-visible
    // column hidden. Reset clears the overrides and re-applies the current dynamic default.
    let overrides = $state<VisibilityState>({});
    let visibility = $derived<VisibilityState>(Object.fromEntries(input.columns().map((c) => [c.id, c.id in overrides ? overrides[c.id] : !c.hiddenByDefault])));

    let widths = $state<ColumnWidthsState>({});
    let order = $state<string[]>([]);

    let defaultOrder = $derived(input.columns().map((c) => c.id));
    let defaultWidths = $derived(Object.fromEntries(input.columns().map((c) => [c.id, c.width ?? 150])));

    // All columns in current order (for toolbar dropdown)
    let ordered = $derived(order.map((id) => input.columns().find((c) => c.id === id)).filter((c): c is ColumnDef<T> => c !== undefined));
    // Visible and ordered columns (for table rendering)
    let visible = $derived(ordered.filter((c) => visibility[c.id] !== false));

    // ---- Storage ----

    function storageKeyFor(suffix: string): string {
        return getUserStorageKey(`dataTable_${input.storageKey()}_${suffix}`);
    }

    function loadFromStorage<V>(key: string, defaultValue: V): V {
        if (typeof window === 'undefined') return defaultValue;
        try {
            const stored = localStorage.getItem(key);
            return stored ? JSON.parse(stored) : defaultValue;
        } catch {
            return defaultValue;
        }
    }

    function saveToStorage(key: string, value: unknown): void {
        if (typeof window === 'undefined') return;
        try {
            localStorage.setItem(key, JSON.stringify(value));
        } catch {}
    }

    return {
        get visibility() {
            return visibility;
        },
        get widths() {
            return widths;
        },
        get ordered() {
            return ordered;
        },
        get visible() {
            return visible;
        },

        /** Reads the saved preferences; returns the page size to start with (`0`, "all", as a very large number). */
        load(): number {
            const storedPageSize = loadFromStorage<number>(storageKeyFor('pageSize'), input.defaultPageSize());

            // Load only explicit user overrides; effective visibility is derived from the
            // live `hiddenByDefault` default merged with these overrides (see declaration).
            // Every stored override is kept, a column absent now included: the Δ period columns
            // arrive after the first render, and their choice must hold when they do (Y-27).
            const storedOverrides = loadFromStorage<VisibilityState | null>(storageKeyFor('columnVisibilityOverrides'), null);
            if (storedOverrides) {
                overrides = {...storedOverrides};
            }

            widths = loadFromStorage(storageKeyFor('columnWidths'), defaultWidths);
            order = loadFromStorage(storageKeyFor('columnOrder'), defaultOrder);

            return storedPageSize === 0 ? 999999 : storedPageSize;
        },

        savePageSize(pageSize: number): void {
            saveToStorage(storageKeyFor('pageSize'), pageSize >= 999999 ? 0 : pageSize);
        },

        /**
         * Sync column order/widths when columns change dynamically (e.g. the Δ period columns, which
         * arrive once the backend lists them and change with the date range). A column absent now
         * keeps its place, its visibility override and its width, so they hold when it comes back:
         * only a column never seen is added, at its natural place, and nothing is pruned (Y-27).
         * Visibility needs no handling: it is derived from each column's live `hiddenByDefault`
         * plus the user's overrides.
         */
        syncColumns(): void {
            const nextOrder = withNewColumns(order, defaultOrder);
            if (nextOrder.length !== order.length) {
                const newIds = nextOrder.filter((id) => !order.includes(id));
                order = nextOrder;
                saveToStorage(storageKeyFor('columnOrder'), order);

                // A width for the new columns only: a column that comes back keeps the one it had.
                const updatedWidths = {...widths};
                for (const id of newIds) {
                    if (updatedWidths[id] === undefined) updatedWidths[id] = input.columns().find((c) => c.id === id)?.width ?? 150;
                }
                widths = updatedWidths;
            }

            // Initial fallback (first mount before localStorage loads)
            if (order.length === 0) {
                order = [...defaultOrder];
            }
            if (Object.keys(widths).length === 0) {
                widths = {...defaultWidths};
            }
        },

        toggleVisibility(columnId: string): void {
            const current = visibility[columnId] ?? true;
            overrides = {...overrides, [columnId]: !current};
            saveToStorage(storageKeyFor('columnVisibilityOverrides'), overrides);
        },

        /** Visibility, widths and order back to the columns' own, and saved. */
        reset(): void {
            overrides = {};
            widths = {...defaultWidths};
            order = [...defaultOrder];
            saveToStorage(storageKeyFor('columnVisibilityOverrides'), {});
            saveToStorage(storageKeyFor('columnWidths'), defaultWidths);
            saveToStorage(storageKeyFor('columnOrder'), defaultOrder);
        },

        reorder(newOrder: string[]): void {
            // The chooser lists only the columns on screen: a column away now keeps its place after the one it followed (Y-27).
            const next = reorderKeepingAbsent(order, newOrder, defaultOrder);
            order = next;
            saveToStorage(storageKeyFor('columnOrder'), next);
        },

        setWidth(columnId: string, width: number): void {
            widths = {...widths, [columnId]: width};
        },

        saveWidths(): void {
            saveToStorage(storageKeyFor('columnWidths'), widths);
        },

        /** A column's minimum width: the user's width once they resized it (its width differs from the default), so a table
         *  laid out `auto` keeps it (C-62); otherwise the column's own minimum. */
        minWidth(column: ColumnDef<T>): number {
            const width = widths[column.id];
            return width != null && width !== defaultWidths[column.id] ? width : column.minWidth || 60;
        },
    };
}
