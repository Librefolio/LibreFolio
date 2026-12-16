/** The cash of a parsed row as `{code, amount}`, or null: a row may carry none, and the generated type allows an array. */
export function cashOf(tx: {cash?: unknown}): {code: string; amount: string} | null {
    const cash = tx.cash;
    return cash && typeof cash === 'object' && !Array.isArray(cash) ? (cash as {code: string; amount: string}) : null;
}
