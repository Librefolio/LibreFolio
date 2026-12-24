/**
 * The planner's calculation as the server answered it, and its amounts as the screen prints them: shared by the specs
 * that drive a Tool on the common planner on real data (the PAC allocator, `pac-allocator-real.spec.ts`; the portfolio
 * Rebalancer, `tools/rebalancer-invest-only.spec.ts`).
 *
 * Capture. The planner reads its calculation through the streaming route (V3 of project 67): progress lines, then the
 * result line. The browser does not keep the body of a streamed `fetch`, so the route is intercepted: Playwright reads the
 * server's whole answer, the test keeps it, and the page receives it — unchanged unless the spec asks otherwise
 * (`deliver`, which a mutation check uses to prove a comparison can fail). The preview the Rebalancer and the PAC ask
 * before the calculation goes through `POST /tools/compute`, not the stream: it is never captured here.
 *
 * Amounts. The screen is compared with the answer on sign and digits at the currency's minor unit, the precision the
 * planner prints (planner/format.ts, R14); the format follows the browser's locale, the value does not. No oracle: the
 * amounts are the answer's, rounded as the planner rounds them, never recomputed.
 */

import {expect, type Locator, type Page, type Request} from './playwright';

export const API = '/api/v1';
export const TOOLS_CATALOG_PATH = `${API}/tools/catalog`;
/** The planner's calculation: the streaming route (V3 of project 67). */
export const TOOLS_COMPUTE_STREAM_PATH = `${API}/tools/compute/stream`;
/** The phases a planner run reports, in order, before its answer. */
export const PLANNER_PHASES = ['validate', 'model', 'search', 'verify', 'report'];

/** A dialog, a step, a re-render after a click, on a machine that may be loaded. */
export const UI_TIMEOUT_MS = 10_000;
/** The re-read, then the tool: its own contract waits at most 66 s (tool_plugins/pac_allocator, `client_timeout_ms`). */
export const CALCULATION_TIMEOUT_MS = 75_000;

/** The wire, as much of it as the specs read (backend schemas/pac_allocator). */
export type WireMoney = {amount: string; currency: string};
export type ExactNumber = {kind: 'finite_decimal'; value: string} | {kind: 'exact_ratio'; numerator: string; denominator: string};
export type ExactMoney = {value: ExactNumber; currency: string};
export type CurrencyCatalogs = {currencies: Array<{currency: string; minor_unit: string}>};
export type ComputeAsk<P> = {items: Array<{correlation_id: string; tool_code: string; parameters: P}>};
export type ComputeAnswer<R> = {results: Array<{correlation_id: string; status: string; result?: R; error?: unknown}>};

/** An amount as the screen prints it, reduced to what does not depend on the locale. */
export type Figure = {sign: '' | '+' | '-'; digits: string};
/** An amount: how it is printed, and its value in units of its last printed digit. */
export type Amount = {figure: Figure; units: bigint; scale: number};

type HttpResponse = {ok(): boolean; status(): number; text(): Promise<string>; json(): Promise<unknown>};

export const DECIMAL = /^([+-])?(\d+)(?:\.(\d+))?$/;

export async function jsonFrom<T>(response: HttpResponse, purpose: string): Promise<T> {
    expect(response.ok(), `${purpose}: HTTP ${response.status()} ${await response.text()}`).toBeTruthy();
    return (await response.json()) as T;
}

/** A value for a quoted CSS attribute selector. */
export function attr(value: string): string {
    return value.replace(/\\/g, '\\\\').replace(/"/g, '\\"');
}

export const escapeRegExp = (text: string): string => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

function isCompute(req: Request): boolean {
    return req.method() === 'POST' && new URL(req.url()).pathname === TOOLS_COMPUTE_STREAM_PATH;
}

type StreamLine<R> = {kind: 'progress'; correlation_id: string; phase: string} | {kind: 'result'; response: ComputeAnswer<R>};

/** The server's answer, as the route read it. */
export type CapturedAnswer = {status: number; text: string};

export type CaptureOptions = {
    /** The body the page receives, from the server's own; the server's, unchanged, when not given. */
    deliver?: (text: string) => string;
    timeoutMs?: number;
};

/**
 * The calculation as the server answered it. The browser does not keep the body of a streamed `fetch`, so the route is
 * intercepted: Playwright reads the server's whole answer, the test keeps it, and the page receives it — at once, as when
 * a proxy holds a stream back, which the client handles the same way (V1 of project 67).
 */
export async function captureCompute<P>(page: Page, {deliver, timeoutMs = CALCULATION_TIMEOUT_MS}: CaptureOptions = {}): Promise<{ask: () => Promise<ComputeAsk<P>>; answer: () => Promise<CapturedAnswer>}> {
    let resolveAsk: (value: ComputeAsk<P>) => void = () => undefined;
    let resolveAnswer: (value: CapturedAnswer) => void = () => undefined;
    const ask = new Promise<ComputeAsk<P>>((resolve) => (resolveAsk = resolve));
    const answer = new Promise<CapturedAnswer>((resolve) => (resolveAnswer = resolve));
    await page.route(
        (url) => url.pathname === TOOLS_COMPUTE_STREAM_PATH,
        async (route) => {
            if (!isCompute(route.request())) return route.continue();
            resolveAsk(route.request().postDataJSON() as ComputeAsk<P>);
            // Without `pausable`: the page receives the answer only once it is whole, so a pause would wait for a reply nobody can give.
            const url = new URL(route.request().url());
            url.searchParams.delete('pausable');
            const response = await route.fetch({url: url.href, timeout: timeoutMs});
            const text = await response.text();
            resolveAnswer({status: response.status(), text});
            await route.fulfill({response, body: deliver ? deliver(text) : text});
        },
    );
    const bounded = <T>(wait: Promise<T>, what: string): Promise<T> => Promise.race([wait, new Promise<T>((_resolve, reject) => setTimeout(() => reject(new Error(`no ${what} within ${timeoutMs} ms`)), timeoutMs))]);
    return {ask: () => bounded(ask, 'compute request'), answer: () => bounded(answer, 'compute answer')};
}

/** The lines of the streaming route's answer: progress lines, then the result line, whose `response` is `/compute`'s answer. */
export function streamFrom<R>({status, text}: CapturedAnswer, purpose: string): {phases: string[]; answer: ComputeAnswer<R>} {
    expect(status >= 200 && status < 300, `${purpose}: HTTP ${status} ${text}`).toBeTruthy();
    const lines = text
        .split('\n')
        .filter((line) => line.trim() !== '')
        .map((line) => JSON.parse(line) as StreamLine<R>);
    const last = lines.at(-1);
    if (last?.kind !== 'result') throw new Error(`${purpose}: the stream ended without its result line`);
    return {phases: lines.flatMap((line) => (line.kind === 'progress' ? [line.phase] : [])), answer: last.response};
}

// ---------------------------------------------------------------------------
// Amounts: sign and digits, at the precision printed
// ---------------------------------------------------------------------------

/** Sign and digits of a printed amount; the currency, the separators and a `≈` belong to the locale and the rounding. */
export function printed(text: string | null): Figure {
    const value = text ?? '';
    const firstDigit = value.search(/\d/);
    const head = firstDigit < 0 ? value : value.slice(0, firstDigit);
    return {sign: /[-−]/.test(head) ? '-' : head.includes('+') ? '+' : '', digits: value.replace(/\D/g, '')};
}

export function ratioOf(value: ExactNumber, what: string): [bigint, bigint] {
    if (value.kind === 'exact_ratio') return [BigInt(value.numerator), BigInt(value.denominator)];
    const match = DECIMAL.exec(value.value);
    if (!match) throw new Error(`${what}: ${JSON.stringify(value)} is not a decimal`);
    const [, sign, integer, fraction = ''] = match;
    return [BigInt(`${sign === '-' ? '-' : ''}${integer}${fraction}`), 10n ** BigInt(fraction.length)];
}

/**
 * An amount the engine computed, as the planner prints it (format.ts, R14): rounded half away from zero to the minor
 * unit of its currency; a sign always when it is negative, and a «+» too when the column is signed.
 */
export function computedAmount(money: ExactMoney, places: number, signed: boolean, what: string): Amount {
    const [numerator, denominator] = ratioOf(money.value, what);
    const negative = numerator < 0n !== denominator < 0n;
    const magnitude = (numerator < 0n ? -numerator : numerator) * 10n ** BigInt(places);
    const divisor = denominator < 0n ? -denominator : denominator;
    let units = magnitude / divisor;
    if ((magnitude % divisor) * 2n >= divisor) units += 1n;
    if (units === 0n && magnitude !== 0n) throw new Error(`${what}: ${JSON.stringify(money)} is under one minor unit, which the planner prints with more digits (format.ts, G3) — a case this spec does not model`);
    return {figure: {sign: units === 0n ? '' : negative ? '-' : signed ? '+' : '', digits: units.toString().padStart(places + 1, '0')}, units: negative ? -units : units, scale: places};
}

/**
 * A share of one the engine computed, as the planner prints it in percent (format.ts, `formatExactPercent`, R14):
 * rounded once, half away from zero, to `digits` decimals of the percentage; no «+», a «-» when negative. With `digits`
 * 1 it is also a figure in percentage points (`formatExactPoints`).
 */
export function computedPercent(value: ExactNumber, digits: number, what: string): Amount {
    const [numerator, denominator] = ratioOf(value, what);
    const negative = numerator < 0n !== denominator < 0n;
    const magnitude = (numerator < 0n ? -numerator : numerator) * 10n ** BigInt(digits + 2);
    const divisor = denominator < 0n ? -denominator : denominator;
    let units = magnitude / divisor;
    if ((magnitude % divisor) * 2n >= divisor) units += 1n;
    return {figure: {sign: negative && units !== 0n ? '-' : '', digits: units.toString().padStart(digits + 1, '0')}, units: negative ? -units : units, scale: digits};
}

/** An amount the engine posted (an order's amount, a fee), as the planner prints it: every digit it has, at least the minor unit's. */
export function postedAmount(money: WireMoney, places: number, what: string): Amount {
    const match = DECIMAL.exec(money.amount);
    if (!match) throw new Error(`${what}: ${JSON.stringify(money)} is not a decimal`);
    const [, sign, integer, fraction = ''] = match;
    const decimals = fraction.replace(/0+$/, '').padEnd(places, '0');
    const units = BigInt(`${integer}${decimals}`);
    const negative = sign === '-' && units !== 0n;
    return {figure: {sign: negative ? '-' : '', digits: units.toString().padStart(decimals.length + 1, '0')}, units: negative ? -units : units, scale: decimals.length};
}

/**
 * The cell prints `expected`: same sign, same digits. Retried until it does, then read once more: the amount returned
 * is the one on screen, at the scale of the digits it printed.
 */
export async function shows(cell: Locator, expected: Amount, what: string, timeoutMs = UI_TIMEOUT_MS): Promise<Amount> {
    await expect(cell, `${what}: exactly one cell`).toHaveCount(1, {timeout: timeoutMs});
    await expect.poll(async () => printed(await cell.textContent()), {message: `${what} must print the answer's sign and digits`, timeout: timeoutMs}).toEqual(expected.figure);
    const shown = printed(await cell.textContent());
    return {figure: shown, units: BigInt(shown.digits) * (shown.sign === '-' ? -1n : 1n), scale: expected.scale};
}

export function total(amounts: readonly Amount[]): {units: bigint; scale: number} {
    const scale = Math.max(0, ...amounts.map((amount) => amount.scale));
    return {units: amounts.reduce((sum, amount) => sum + amount.units * 10n ** BigInt(scale - amount.scale), 0n), scale};
}

export function decimalText(units: bigint, scale: number): string {
    const negative = units < 0n;
    const digits = (negative ? -units : units).toString().padStart(scale + 1, '0');
    const text = scale === 0 ? digits : `${digits.slice(0, -scale)}.${digits.slice(-scale)}`;
    return negative ? `-${text}` : text;
}

/** Fraction digits of a currency's minor unit, as the answer's catalogue publishes it (`0.01` → 2). */
export function minorPlaces(result: {catalogs?: CurrencyCatalogs}, currency: string): number {
    const spec = result.catalogs?.currencies.find((item) => item.currency === currency);
    const match = spec ? DECIMAL.exec(spec.minor_unit) : null;
    if (!match) throw new Error(`The answer's currency catalogue has no usable minor unit for ${currency}: ${JSON.stringify(result.catalogs?.currencies ?? null)}`);
    return (match[3] ?? '').replace(/0+$/, '').length;
}
