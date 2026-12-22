/**
 * The value of a position on the Assets step (F3b of project 67, D3): the quantity × the price ÷ the quote base, in the
 * price's currency. It changes while the user types a quantity or a price, so the page computes it; the product itself
 * is the transaction form's (`amountFromUnitPrice`), never a second copy. No conversion: a value in another currency is
 * the backend's.
 *
 * @financial-math-exception D3 of project 67 (the developer, 22/12/2026), the Rebalancer's Assets step: the value of a position, its quantity × the price ÷ the quote base, in the price's currency, while the user types either
 */
import {amountFromUnitPrice} from '$lib/features/transactions/form/txTradeAmount';
import {canonicalInput, decimalScale, decimalSign, shiftDecimal} from '$lib/utils/core/exactDecimal';

/** The value as plain decimal text; null while there is no price, or one of the three figures cannot be read. */
export function positionValue(quantity: string, price: {amount: string; quoteBaseQuantity: string} | null | undefined): string | null {
    const units = canonicalInput(quantity);
    const unitPrice = canonicalInput(price?.amount);
    const base = canonicalInput(price?.quoteBaseQuantity);
    if (units === null || unitPrice === null || base === null) return null;
    if (decimalSign(units) === -1 || decimalSign(unitPrice) === -1 || decimalSign(base) !== 1) return null;
    // `amountFromUnitPrice` takes a whole quote base: a decimal one is made whole, and the quantity with it.
    const places = decimalScale(base);
    const wholeBase = Number(shiftDecimal(base, places));
    const scaledUnits = shiftDecimal(units, places);
    if (scaledUnits === null || !Number.isSafeInteger(wholeBase)) return null;
    return amountFromUnitPrice(scaledUnits, unitPrice, wholeBase);
}
