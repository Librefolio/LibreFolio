/**
 * Where a money amount of the planner may wrap. The shared formatter writes `449.00 $ 🇺🇸 USD`: a line breaks only
 * between the number with its symbol and the flag with its code.
 */
import {currencyParts} from '$lib/utils/currency/currencyFormat';

/** A run of a cell's text; a run with a `part` is one half of an amount, which a line keeps together. */
export interface MoneyRun {
    text: string;
    part: 'amount' | 'currency' | null;
}

/**
 * The runs of a text holding amounts in `currency`; joined by one space they are the text again. An amount is found by
 * its flag and code, so the sentence around it stays a plain run, and a text with no amount is a single one.
 */
export function moneyRuns(text: string, currency: string): MoneyRun[] {
    const words = text.split(' ');
    const {symbol, flag} = currencyParts(currency);
    const identifier = flag ? [flag, currency] : [currency];
    // The code may carry the punctuation of the sentence.
    const isCode = (word: string | undefined) => word !== undefined && word.startsWith(currency) && !/^[A-Z]/.test(word.slice(currency.length));
    const startsIdentifier = (index: number) => (flag ? words[index] === flag && isCode(words[index + 1]) : isCode(words[index]));

    const runs: MoneyRun[] = [];
    let plain = 0;
    for (let index = 1; currency && index < words.length; index++) {
        if (!startsIdentifier(index)) continue;
        const number = symbol && words[index - 1] === symbol && index - 2 >= plain ? index - 2 : index - 1;
        if (number < plain) continue;
        if (number > plain) runs.push({text: words.slice(plain, number).join(' '), part: null});
        runs.push({text: words.slice(number, index).join(' '), part: 'amount'});
        plain = index + identifier.length;
        runs.push({text: words.slice(index, plain).join(' '), part: 'currency'});
        index = plain - 1;
    }
    if (plain < words.length) runs.push({text: words.slice(plain).join(' '), part: null});
    return runs;
}
