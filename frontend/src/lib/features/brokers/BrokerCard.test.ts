// @vitest-environment jsdom
/**
 * BrokerCard under the global privacy toggle — component test (Vitest + jsdom).
 *
 * R20, product owner review of 2026-09-22: on the Brokers list page, which renders one
 * BrokerCard per broker, the amounts hid under the global privacy toggle but did not come back
 * when it was switched off. The mechanism, measured on 2026-09-24 by this spec and by the
 * compiled component: BrokerCard was then a legacy-mode component (no runes;
 * runes since 1.5), and a legacy template compiles a function call inside an
 * expression to `$.untrack(() => …)`, tracking only the values the expression names
 * (`summary`, `targetCurrency`, `balance`). Its three `{@html formatCurrencyAmountHtml(...)}`
 * sites therefore never saw `isPrivacyEnabled()`, the `$state` rune the formatter reads through
 * `maskable`, and every amount kept the state it had at mount: turned on in place, privacy left
 * them in the clear; mounted masked, they stayed masked after privacy was turned off. All three
 * tests below were red on that code, each at its first toggle.
 *
 * The fix routes the three sites — NAV, gain/loss, one per cash balance — through
 * `CurrencyAmount`, a runes child whose `{@html}` is tracked through the call. The assertions below
 * are the ones that measured the defect.
 *
 * How the steps tell a regression apart:
 *   - a template that does not re-render on the toggle fails the first test at its first step
 *     (off → on) and the second at its only step (on → off);
 *   - a re-render in one direction only passes off → on and fails on → off;
 *   - a subscription that fires once and then goes deaf fails the third test, which repeats
 *     the round trip twice.
 *
 * Every step checks three controls before it looks at the card, so a red names the layer
 * that failed instead of just "privacy is broken":
 *   1. `isPrivacyEnabled()` — the flag really moved;
 *   2. a fresh `formatCurrencyAmountHtml` call — the formatter follows the flag;
 *   3. a reactive consumer of our own (`toStore` over the same formatter call) — a consumer
 *      that *tracks* the call sees the toggle.
 * With all three green, a card still showing the previous state is the card's own re-render
 * and nothing else.
 *
 * Selection. The card by `data-testid`; the amounts by the markup the formatter itself emits
 * (`.currency-amount` beside its `.currency-code`). The card publishes no per-amount handle,
 * and that markup is the contract every masked amount in the app shares. The card's money is
 * read as a sorted multiset of `"<amount> <code>"`, never by position: masked, the NAV and the
 * EUR balance are indistinguishable by design.
 *
 * Expectations. Unmasked strings come from the formatter itself with privacy off —
 * `toLocaleString(undefined, …)` follows the host locale, so a frozen `12,345.67` would turn a
 * de-DE runner red — and the NAV one is checked once against the digits put in. Masked strings
 * are literals: a placeholder has no locale. Nothing here reads translated text.
 *
 * Storage. The shared `$app/environment` mock reports `browser: false`, so `setPrivacyEnabled`
 * moves the in-memory rune and never touches `localStorage`; persistence is
 * privacyStore.test.ts's subject, not this one's.
 *
 * A second subject sits in its own block at the end of the file: the gain/loss percentage in the
 * UI language. Its notes are beside it.
 */
import {afterEach, beforeAll, describe, expect, it, vi} from 'vitest';
import {flushSync, tick} from 'svelte';
import {get, toStore} from 'svelte/store';
import {_ as translate, locale, waitLocale} from 'svelte-i18n';

// The only request this graph makes is the currency catalogue, answered here so the rendered
// suffix carries a real symbol and flag, as on the Brokers page. Every other method is inert.
vi.mock('$lib/api', () => ({
    zodiosApi: new Proxy(
        {},
        {
            get(_target, property) {
                if (property === 'list_currencies_api_v1_utilities_currencies_get') {
                    return vi.fn(async () => ({
                        items: [
                            {code: 'EUR', name: 'Euro', symbol: '€', flag_emoji: '🇪🇺', country_codes: [], country_names: []},
                            {code: 'USD', name: 'US Dollar', symbol: '$', flag_emoji: '🇺🇸', country_codes: ['US'], country_names: ['United States']},
                        ],
                    }));
                }
                return vi.fn(async () => undefined);
            },
        },
    ),
}));

import {cleanup, fireEvent, render, screen, setupI18n, within} from '$test/component';
import {currentLanguage} from '$lib/stores/app/language';
import {isPrivacyEnabled, setPrivacyEnabled} from '$lib/stores/app/privacyStore.svelte';
import {ensureCurrenciesLoaded, getCurrencyInfo} from '$lib/stores/reference/currencyStore';
import {formatCurrencyAmountHtml, type CurrencyAmountFormatOptions} from '$lib/utils/currency/currencyFormat';
import {PRIVACY_PLACEHOLDER} from '$lib/utils/privacy/maskable';
import BrokerCard from './BrokerCard.svelte';

const P = PRIVACY_PLACEHOLDER;
const TARGET_CURRENCY = 'EUR';

// Four amounts with four distinct magnitudes, so the unmasked multiset has no ties.
const NAV = 12345.67;
const GAIN_LOSS = -987.65;
const EUR_CASH = 2500.5;
const USD_CASH = 1200.25;

/** A row of `GET /brokers`, as the Brokers page passes it. */
const BROKER = {
    id: 42,
    name: 'R20 probe broker',
    description: null,
    // A portal URL is what most real brokers carry, and it keeps BrokerIcon off the network:
    // with any icon field set it does not hydrate the broker from the API.
    portal_url: 'https://broker.example.com',
    icon_url: null,
    default_import_plugin: null,
    allow_cash_overdraft: false,
    allow_asset_shorting: false,
    is_active: true,
    user_role: 'OWNER',
    user_share_percentage: '100',
};

/** One `summary.by_broker` entry of the report, amounts serialised as Decimal strings. */
const SUMMARY = {
    broker_id: BROKER.id,
    net_worth: {code: 'EUR', amount: '12345.67'},
    gain_loss: {code: 'EUR', amount: '-987.65'},
    gain_loss_percent: '-0.0741',
    cash_balances: [
        {code: 'EUR', amount: '2500.50'},
        {code: 'USD', amount: '1200.25'},
    ],
};

/** NAV and gain/loss in the target currency, one amount per balance: the card's four. */
const MASKED_MONEY = [`${P} EUR`, `-${P} EUR`, `${P} EUR`, `${P} USD`].sort();
const CURRENCY_CODES = ['EUR', 'EUR', 'EUR', 'USD'];

/** Filled in `beforeAll`, once the currency cache is loaded, with privacy off. */
let navClear = '';
let clearMoney: string[] = [];

/** Unsubscribers of the reactive consumers created by the running test. */
const teardowns: Array<() => void> = [];

/**
 * Every amount under `root` as `"<amount> <code>"`, sorted — a multiset, never a position.
 *
 * The formatter emits an amount and its code as siblings of one fragment, and each amount site
 * in the card — a `CurrencyAmount`, which adds no element of its own — has a parent of its own,
 * so the code is looked up beside the amount. Anything else is a markup change this helper
 * must not paper over.
 */
function moneyIn(root: Element): string[] {
    return [...root.querySelectorAll('.currency-amount')]
        .map((amount) => {
            const [code, ...extra] = amount.parentElement ? [...amount.parentElement.querySelectorAll('.currency-code')] : [];
            if (!code || extra.length > 0) throw new Error(`amount "${amount.textContent}" does not sit beside exactly one .currency-code`);
            return `${amount.textContent} ${code.textContent}`;
        })
        .sort();
}

/** What the formatter renders for one amount right now, read through the same helper as the card. */
function formatted(amount: number, code: string, opts?: CurrencyAmountFormatOptions): string {
    const host = document.createElement('span');
    host.innerHTML = formatCurrencyAmountHtml(amount, code, opts);
    const [money, ...extra] = moneyIn(host);
    if (!money || extra.length > 0) throw new Error('the formatter did not emit exactly one amount');
    return money;
}

/**
 * Control 3: a reactive consumer of our own, reading the same call as the card's NAV.
 *
 * `toStore` runs its getter inside a render effect, so every rune the getter reads is tracked.
 * If this consumer sees a toggle and the card does not, the card's rendering is what does not
 * track the formatter — the R20 mechanism.
 */
function trackedNav(): () => string {
    let current = '';
    teardowns.push(
        toStore(() => formatted(NAV, 'EUR')).subscribe((value) => {
            current = value;
        }),
    );
    return () => current;
}

/** Set the flag, then flush: synchronously, and once more through the microtask the app itself waits on. */
async function setPrivacy(value: boolean): Promise<void> {
    setPrivacyEnabled(value);
    flushSync();
    await tick();
}

function mountCard(): void {
    render(BrokerCard, {broker: {...BROKER}, summary: structuredClone(SUMMARY), assetCount: 3, targetCurrency: TARGET_CURRENCY});
}

function card(): HTMLElement {
    return screen.getByTestId(`broker-card-${BROKER.id}`);
}

/** The card shows every amount in the clear. Controls first, so a red names its layer. */
function expectClear(step: string, nav: () => string): void {
    expect(isPrivacyEnabled(), `${step} — control: the flag`).toBe(false);
    expect(formatted(NAV, 'EUR'), `${step} — control: a fresh formatter call`).toBe(navClear);
    expect(nav(), `${step} — control: a consumer tracking the same call`).toBe(navClear);

    // The subject, exact: the NAV's own text (navClear) is one of the four.
    expect(moneyIn(card()), `${step} — the card's amounts are back in the clear`).toEqual(clearMoney);
}

/** The card masks every amount and keeps every currency. Controls first, as above. */
function expectMasked(step: string, nav: () => string): void {
    expect(isPrivacyEnabled(), `${step} — control: the flag`).toBe(true);
    expect(formatted(NAV, 'EUR'), `${step} — control: a fresh formatter call`).toBe(`${P} EUR`);
    expect(nav(), `${step} — control: a consumer tracking the same call`).toBe(`${P} EUR`);

    const amounts = [...card().querySelectorAll('.currency-amount')].map((amount) => amount.textContent ?? '');
    expect(amounts, `${step} — the card rendered its four amounts`).toHaveLength(4);
    expect(
        amounts.filter((text) => /\d/.test(text) || !text.includes(P)),
        `${step} — amounts still showing a digit, or missing the placeholder`,
    ).toEqual([]);
    expect([...card().querySelectorAll('.currency-code')].map((code) => code.textContent).sort(), `${step} — the currency codes stay`).toEqual(CURRENCY_CODES);
    expect(moneyIn(card()), `${step} — the card's amounts, exactly`).toEqual(MASKED_MONEY);
}

beforeAll(async () => {
    await setupI18n();
    await ensureCurrenciesLoaded('en');
    // Control: the cache is really populated, so the suffix carries the symbol and flag the
    // Brokers page shows instead of the bare-code fallback.
    expect(getCurrencyInfo('USD').symbol).toBe('$');

    setPrivacyEnabled(false);
    navClear = formatted(NAV, 'EUR');
    clearMoney = [navClear, formatted(GAIN_LOSS, TARGET_CURRENCY, {showSign: true}), formatted(EUR_CASH, 'EUR'), formatted(USD_CASH, 'USD')].sort();
    // The clear expectation is the formatter's own output, so check once that it carries the
    // digits put in: a formatter masking unconditionally would otherwise make "back in the
    // clear" compare the placeholder with itself.
    expect(navClear.replace(/\D/g, '')).toBe('1234567');
});

afterEach(() => {
    for (const stop of teardowns.splice(0)) stop();
    // The flag is module-level state shared by every test in this file: a leftover `true`
    // would mount the next card masked.
    setPrivacyEnabled(false);
});

describe('BrokerCard — amounts follow the global privacy toggle (R20)', () => {
    it('mounted in the clear: masks every amount when privacy turns on, then shows the digits again when it turns off', async () => {
        const nav = trackedNav();
        mountCard();
        expectClear('mount, privacy off', nav);

        await setPrivacy(true);
        expectMasked('off → on', nav);

        await setPrivacy(false);
        expectClear('on → off', nav);
    });

    it('mounted with privacy already on: shows the digits again when privacy turns off', async () => {
        const nav = trackedNav();
        await setPrivacy(true);
        mountCard();
        expectMasked('mount, privacy on', nav);

        await setPrivacy(false);
        expectClear('on → off', nav);
    });

    it('follows the flag on every toggle of two more round trips (on/off/on/off), not only the first', async () => {
        const nav = trackedNav();
        mountCard();
        expectClear('mount, privacy off', nav);

        for (const round of [1, 2]) {
            await setPrivacy(true);
            expectMasked(`round ${round}: off → on`, nav);
            await setPrivacy(false);
            expectClear(`round ${round}: on → off`, nav);
        }
    });
});

// =========================================================================
// The gain/loss percentage in the UI language
// =========================================================================

/**
 * The bracketed gain/loss percentage, written the reader's way.
 *
 * Defect (after train 37): the card prints `({(toNumber(summary.gain_loss_percent) * 100).toFixed(2)}%)`,
 * so a French reader gets `(12.34%)` where French writes `(12,34 %)` — a decimal comma and a
 * no-break space before the sign. The cure hands the same value, `gain_loss_percent × 100`, to the
 * shared `formatPercent` with `{signed: false, digits: 2, locale: $currentLanguage}`: same digits,
 * same rounding, no sign; only the notation follows the UI language.
 *
 * Expectations. The French string comes from `Intl.NumberFormat('fr', {style: 'percent', …})` in
 * this very runtime and is never written down: Node puts U+00A0 before the `%`, a browser may put
 * U+202F, and a hard-coded space would be wrong on one of them. The English string is the one
 * literal, on purpose: it is today's exact text, which the cure must leave alone — two digits, no
 * `+`, no space. The figure is a gain, so a `+` the cure must not add would show in both languages.
 *
 * Language. Switched as the app does (LanguageSelector): `currentLanguage.set`, which also drives
 * svelte-i18n's `locale`. Both dictionaries are loaded before the first test, so a switch is a pure
 * state change. One test switches in place: in a legacy component (the card was one) a template
 * call whose expression does not name `$currentLanguage` compiles to `$.untrack` and keeps the
 * notation it had at mount — the R20 mechanism above, which only an in-place step can see.
 *
 * Selection. The card publishes no handle for the percentage. It is the one element whose whole
 * text is a bracketed figure ending in `%`: the amounts beside it are CurrencyAmount's and never
 * bracketed. Nothing here reads translated text.
 */
describe('BrokerCard — the gain/loss percentage in the UI language', () => {
    /** A gain, as the report sends it: a fraction, 0.1234, that the card multiplies by 100. */
    const PERCENT_SUMMARY = {...SUMMARY, gain_loss: {code: 'EUR', amount: '1523.40'}, gain_loss_percent: '0.1234'};
    /** What the card computes before printing, `toNumber(gain_loss_percent) * 100`; the cure keeps it. */
    const GAIN_LOSS_PERCENT = Number(PERCENT_SUMMARY.gain_loss_percent) * 100;
    /** Today's English text, exactly. */
    const ENGLISH = '(12.34%)';
    /** The same figure in French notation, two digits, from this runtime's Intl. */
    const FRENCH = `(${new Intl.NumberFormat('fr', {style: 'percent', minimumFractionDigits: 2, maximumFractionDigits: 2}).format(GAIN_LOSS_PERCENT / 100)})`;

    /** `text` with its no-break spaces spelled out, so a message tells U+00A0 and U+202F from a space. */
    function spelled(text: string): string {
        return text.replace(/[\u00a0\u202f]/g, (space) => `\\u${space.charCodeAt(0).toString(16).padStart(4, '0')}`);
    }

    function mountPercentCard(): void {
        render(BrokerCard, {broker: {...BROKER}, summary: structuredClone(PERCENT_SUMMARY), assetCount: 3, targetCurrency: TARGET_CURRENCY});
    }

    /** The card's gain/loss percentage, brackets included: the one leaf whose text is `(…%)`. */
    function gainLossPercent(): string {
        const bracketed = [...card().querySelectorAll('*')].map((element) => ({element, text: (element.textContent ?? '').trim()})).filter(({element, text}) => element.children.length === 0 && /^\(.*%\)$/.test(text));
        if (bracketed.length !== 1) throw new Error(`expected one bracketed percentage on the card, found ${JSON.stringify(bracketed.map(({text}) => text))}`);
        return bracketed[0].text;
    }

    /** Change the UI language as LanguageSelector does, then flush. The controls name the layer if the language did not move. */
    async function switchLanguage(lang: 'en' | 'fr'): Promise<void> {
        currentLanguage.set(lang);
        await waitLocale(lang);
        flushSync();
        await tick();
        expect(get(currentLanguage), `control: the app language is ${lang}`).toBe(lang);
        expect(get(locale), `control: the svelte-i18n locale is ${lang}`).toBe(lang);
    }

    beforeAll(async () => {
        // English was loaded by the file's own beforeAll; French joins it, so a switch never waits on a loader.
        await waitLocale('fr');
        // Control: this runtime has French ICU data, so the two notations really differ — or every
        // French step below would compare equal strings and prove nothing.
        expect(FRENCH, 'French notation has a decimal comma').toContain(',');
        expect(FRENCH, 'French notation differs from English').not.toBe(ENGLISH);
    });

    afterEach(async () => {
        // The language is module-level state shared by every test of the file.
        await switchLanguage('en');
    });

    it('English UI (control): prints exactly today’s text, (12.34%) — two digits, no sign, no space', () => {
        mountPercentCard();
        expect(gainLossPercent(), 'English, unchanged by the cure').toBe(ENGLISH);
    });

    it('mounted with the UI in French: writes the percentage in French notation', async () => {
        await switchLanguage('fr');
        mountPercentCard();
        expect(gainLossPercent(), `French notation, ${spelled(FRENCH)}`).toBe(FRENCH);
    });

    it('follows an in-place switch of the UI language, en → fr → en', async () => {
        mountPercentCard();
        expect(gainLossPercent(), 'en, mount — today’s text').toBe(ENGLISH);

        await switchLanguage('fr');
        expect(gainLossPercent(), `en → fr in place — French notation, ${spelled(FRENCH)}`).toBe(FRENCH);

        await switchLanguage('en');
        expect(gainLossPercent(), 'fr → en in place — today’s text again').toBe(ENGLISH);
    });
});

// ---------------------------------------------------------------------------
// 81 U24: the footer sits at the bottom of the card
// ---------------------------------------------------------------------------

describe('BrokerCard — a cash chip keeps the spaces of its amount', () => {
    // The chip is a flex row: pieces of the amount put straight into it lose the spaces between them. jsdom lays nothing
    // out, so what is pinned is the shape that keeps the spaces: one element in the chip.
    it('draws each amount and its currency as one piece of its chip', () => {
        mountCard();
        const chips = screen.getAllByTestId(`broker-card-cash-${BROKER.id}`);
        expect(chips).toHaveLength(SUMMARY.cash_balances.length);
        for (const chip of chips) expect(chip.children, chip.getAttribute('data-currency') ?? '').toHaveLength(1);
    });
});

describe('BrokerCard — without a report the card claims no zero', () => {
    // The page draws the brokers before their report arrives, and the report can fail. It holds an entry for every broker, an
    // empty one too: no `summary` means «not known», never «nothing».
    const body = () => screen.getByTestId(`broker-card-body-${BROKER.id}`);
    const footer = () => screen.getByTestId(`broker-card-footer-${BROKER.id}`);

    it('no report: a dash for the value, the gain, the cash and both counts', () => {
        render(BrokerCard, {broker: {...BROKER}, summary: null, assetCount: 0, targetCurrency: TARGET_CURRENCY});
        expect(body().textContent!.match(/—/g), 'value, gain and cash').toHaveLength(3);
        expect(screen.queryByTestId(`broker-card-no-cash-${BROKER.id}`), 'the «no cash» sentence').toBeNull();
        expect(footer().textContent!.match(/—/g), 'assets and currencies').toHaveLength(2);
        expect(footer().textContent).not.toMatch(/\d/);
    });

    it('a report of an empty broker: no cash, and zero twice', () => {
        render(BrokerCard, {broker: {...BROKER}, summary: {...structuredClone(SUMMARY), cash_balances: []}, assetCount: 0, targetCurrency: TARGET_CURRENCY});
        expect(screen.getByTestId(`broker-card-no-cash-${BROKER.id}`)).toBeInTheDocument();
        expect(body().textContent).not.toContain('—');
        expect(footer().textContent!.match(/\b0\b/g)).toHaveLength(2);
    });
});

describe('BrokerCard — the footer at the bottom of the card (81 U24)', () => {
    /**
     * In a grid row the card is stretched to the tallest card of the row. A card whose body is shorter (a broker with no cash balance
     * has one line of text where the others have chips) left a band of the card's own colour under its footer. The card is a column
     * (`flex-col`, `h-full`): its body takes what is left (`flex-1`) and the footer is the last child, so it ends on the card's bottom.
     * Measuring where it ends needs a layout engine: that is the E2E's subject (`brokers.spec.ts`); here, the structure that does it.
     */
    it('the card is a full-height column: its body grows, its footer is the last thing in it', () => {
        render(BrokerCard, {broker: {...BROKER}, summary: {...structuredClone(SUMMARY), cash_balances: []}, assetCount: 0, targetCurrency: TARGET_CURRENCY});

        const root = screen.getByTestId(`broker-card-${BROKER.id}`);
        const body = screen.getByTestId(`broker-card-body-${BROKER.id}`);
        const footer = screen.getByTestId(`broker-card-footer-${BROKER.id}`);

        expect(root.classList.contains('flex'), 'the card lays its parts out as a flex column').toBe(true);
        expect(root.classList.contains('flex-col')).toBe(true);
        expect(root.classList.contains('h-full'), 'it fills the grid cell').toBe(true);
        expect(body.classList.contains('flex-1'), 'the body takes the room that is left').toBe(true);
        expect(root.lastElementChild, 'the footer is the last part of the card').toBe(footer);
        expect(footer.parentElement).toBe(root);
    });
});

describe('BrokerCard — what the card offers, broker by broker', () => {
    const card = () => screen.getByTestId(`broker-card-${BROKER.id}`);
    const roleTitle = (role: 'Owner' | 'Editor' | 'Viewer') => get(translate)(`brokers.sharing.role${role}Short`);
    const mount = (over: Partial<Record<keyof typeof BROKER, unknown>> = {}, props: Record<string, unknown> = {}) => render(BrokerCard, {broker: {...BROKER, ...over} as typeof BROKER, summary: structuredClone(SUMMARY), targetCurrency: TARGET_CURRENCY, ...props});

    it.each(['OWNER', 'EDITOR', 'VIEWER'] as const)('names the caller’s role: %s', (role) => {
        mount({user_role: role});
        const titles = (['Owner', 'Editor', 'Viewer'] as const).filter((name) => within(card()).queryByTitle(roleTitle(name)) !== null);
        expect(titles.map((name) => name.toUpperCase())).toEqual([role]);
    });

    it('draws no role mark without a role, and the description only when there is one', () => {
        mount({user_role: null});
        for (const name of ['Owner', 'Editor', 'Viewer'] as const) expect(within(card()).queryByTitle(roleTitle(name))).toBeNull();
        expect(within(card()).queryByText('described')).toBeNull();

        cleanup();
        mount({description: 'described'});
        expect(within(card()).getByText('described')).toBeInTheDocument();
    });

    it('its buttons report the broker without following the card’s link', async () => {
        const onshare = vi.fn();
        const onedit = vi.fn();
        const ondelete = vi.fn();
        const view = mount({}, {onshare, onedit, ondelete});
        const around = vi.fn();
        view.container.addEventListener('click', around);

        // `fireEvent` answers false when the click's default, here following the link, was prevented.
        for (const action of ['share', 'edit', 'delete']) expect(await fireEvent.click(screen.getByTestId(`broker-${action}-${BROKER.id}`)), action).toBe(false);
        expect(onshare).toHaveBeenCalledExactlyOnceWith({id: BROKER.id});
        expect(onedit).toHaveBeenCalledExactlyOnceWith({id: BROKER.id});
        expect(ondelete).toHaveBeenCalledExactlyOnceWith({id: BROKER.id, name: BROKER.name});
        expect(around, 'the click stops at the button').not.toHaveBeenCalled();
    });

    it('opens the portal in a tab that cannot reach back, and offers none without an address', async () => {
        const open = vi.spyOn(window, 'open').mockReturnValue(null);
        mount();
        expect(await fireEvent.click(screen.getByTestId(`broker-portal-${BROKER.id}`))).toBe(false);
        expect(open).toHaveBeenCalledExactlyOnceWith(BROKER.portal_url, '_blank', 'noopener,noreferrer');
        open.mockRestore();

        cleanup();
        // With no address the card asks the instance for the broker's icon fields: the mocked client answers nothing.
        mount({portal_url: null});
        expect(screen.queryByTestId(`broker-portal-${BROKER.id}`)).toBeNull();
    });

    it('counts an amount that cannot be read as zero', () => {
        mount({}, {summary: {...structuredClone(SUMMARY), cash_balances: [{code: 'USD', amount: 'unreadable'}]}});
        expect(moneyIn(screen.getByTestId(`broker-card-cash-${BROKER.id}`).parentElement!)).toEqual([formatted(0, 'USD')]);
    });

    it('counts the assets and the currencies held in its footer', () => {
        mount({}, {assetCount: 7});
        // Numbers only: the words around them are the catalogue's.
        expect(screen.getByTestId(`broker-card-footer-${BROKER.id}`).textContent!.match(/\d+/g)).toEqual(['7', String(SUMMARY.cash_balances.length)]);
    });

    it('lists the cash from the largest balance to the smallest, in any order it arrives', () => {
        const balances = [
            {code: 'USD', amount: '10'},
            {code: 'EUR', amount: '300'},
            {code: 'CHF', amount: '-5'},
        ];
        mount({}, {summary: {...structuredClone(SUMMARY), cash_balances: balances}});
        expect(screen.getAllByTestId(`broker-card-cash-${BROKER.id}`).map((chip) => chip.getAttribute('data-currency'))).toEqual(['EUR', 'USD', 'CHF']);
    });
});
