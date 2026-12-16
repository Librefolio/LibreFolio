/**
 * «Total / Unit price» (#47, FB-16): the selector says how the number in the amount field is read.
 *
 * Only the reading changes: the form stays amount + currency, and the total is what is saved, always (FB-16, developer
 * decision of 28/10/2026). The draft stays the modal's; this module keeps the reading and the unit price.
 */
import {untrack} from 'svelte';
import {getAssetInfo} from '$lib/stores/reference/assetStore';
import {normalizeDecimalInput} from '$lib/utils/core/parseDecimalInput';
import type {PairFormLayout, TypeRule} from '../transactionTypeStore';
import type {FormDraft} from './txFormTypes';
import {calculateTradeValue, tradeHasUnitPrice, type TradeAmountDriver} from './txTradeAmount';

type Cash = {code: string; amount: string} | null;

export function createTradeEntry(deps: {
    draft: () => FormDraft;
    setDraft: (next: FormDraft) => void;
    rule: () => TypeRule;
    pairLayout: () => PairFormLayout | null;
    /** The amount field's change while its number is read as the total. */
    setCash: (next: Cash) => void;
    /** Reads the asset store's version, so the quote base follows the asset's loading. */
    watchAssets: () => void;
}) {
    /**
     * How the number typed in the amount field is read: `amount` = the total, `unit_price` = the price per unit (per
     * `quote_base_quantity` units). The open form always starts on the total.
     */
    let tradeEntryMode = $state<TradeAmountDriver>('amount');
    /** The unit price: the text typed in the amount field while it is read as one (the total is then calculated into `draft.cash`), the calculated value while the amount is the total. Never part of the payload. */
    let unitPrice = $state('');
    /** A BUY or SELL and any single type with a quantity and a cash amount both: the only ones with a unit price. A pair has none. Shown in view mode too, so a saved trade reads in both forms. */
    const showTradePrice = $derived(!deps.pairLayout() && tradeHasUnitPrice(deps.rule()));
    /** The asset's quote base, `null` while the asset is not in the store. */
    const tradeQuoteBase = $derived.by<number | null>(() => {
        deps.watchAssets();
        const assetId = deps.draft().asset_id;
        const info = assetId != null ? getAssetInfo(assetId) : null;
        return info ? (info.quote_base_quantity ?? 1) : null;
    });
    const tradeValue = $derived(showTradePrice ? calculateTradeValue({driver: tradeEntryMode, quoteBaseQuantity: tradeQuoteBase, quantity: deps.draft().quantity, amount: deps.draft().cash?.amount ?? '', unitPrice: normalizeDecimalInput(unitPrice)}) : null);
    /** The other value, shown under the amount field in place of the sign hint: the total when the number is read as a unit price, the unit price when it is read as the total. `null` when there is nothing to calculate. */
    const derivedCash = $derived<{mode: 'total' | 'unit_price'; value: string; base: number} | null>(tradeValue ? {mode: tradeEntryMode === 'unit_price' ? 'total' : 'unit_price', value: tradeValue.result, base: tradeQuoteBase ?? 1} : null);
    /** What the amount field shows: the total, or the unit price while the number is read as one. */
    const cashCellValue = $derived<Cash>(showTradePrice && tradeEntryMode === 'unit_price' ? {code: deps.draft().cash?.code ?? defaultCashCode(), amount: unitPrice} : deps.draft().cash);

    function defaultCashCode(): string {
        const assetId = deps.draft().asset_id;
        return (assetId != null && getAssetInfo(assetId)?.currency) || 'EUR';
    }

    /** The calculated value lands in the one the user does not type: the unit price while the number is the total, the total while it is the unit price. */
    function applyTradeValue(mode: 'price_to_amount' | 'amount_to_price', result: string | null) {
        if (mode === 'amount_to_price') {
            unitPrice = result ?? '';
            return;
        }
        const draft = deps.draft();
        if (result === null || draft.cash?.amount === result) return;
        deps.setDraft({...draft, cash: {code: draft.cash?.code || defaultCashCode(), amount: result}});
    }

    $effect(() => {
        const value = tradeValue;
        untrack(() => {
            if (!value) {
                // Nothing to calculate from. Total: a calculated unit price has no source left. Unit price: the total has none either,
                // and what is saved is the total, so the one calculated before is cleared, never left as a stale amount.
                if (tradeEntryMode === 'amount' && unitPrice !== '') unitPrice = '';
                const draft = deps.draft();
                if (tradeEntryMode === 'unit_price' && showTradePrice && draft.cash && draft.cash.amount !== '') deps.setDraft({...draft, cash: {...draft.cash, amount: ''}});
                return;
            }
            applyTradeValue(value.mode, value.result);
        });
    });

    return {
        get entryMode() {
            return tradeEntryMode;
        },
        get showTradePrice() {
            return showTradePrice;
        },
        get derivedCash() {
            return derivedCash;
        },
        get cashCellValue() {
            return cashCellValue;
        },
        /** A new opening reads the total, with no unit price. */
        reset() {
            tradeEntryMode = 'amount';
            unitPrice = '';
        },
        /** Changing the reading keeps the number written and reads it the other way: 83.40 as the total, then as the unit price of 12 units, is a total of 1000.80. */
        onEntryModeChange(mode: TradeAmountDriver) {
            if (mode === tradeEntryMode) return;
            const draft = deps.draft();
            const typed = tradeEntryMode === 'unit_price' ? unitPrice : (draft.cash?.amount ?? '');
            tradeEntryMode = mode;
            if (mode === 'unit_price') {
                unitPrice = typed;
                return;
            }
            deps.setDraft({...draft, cash: typed === '' && draft.cash == null ? null : {code: draft.cash?.code || defaultCashCode(), amount: typed}});
        },
        /** The amount field's change, whichever way its number is read: the total goes to the draft, the unit price to its own text (the total follows from it). A currency change is the draft's in both. */
        onCashInput(next: Cash) {
            if (!(showTradePrice && tradeEntryMode === 'unit_price')) {
                deps.setCash(next);
                return;
            }
            unitPrice = next?.amount ?? '';
            const draft = deps.draft();
            if (next == null) deps.setDraft({...draft, cash: null});
            else if (next.code !== (draft.cash?.code ?? '')) deps.setDraft({...draft, cash: {code: next.code, amount: draft.cash?.amount ?? ''}});
        },
    };
}
