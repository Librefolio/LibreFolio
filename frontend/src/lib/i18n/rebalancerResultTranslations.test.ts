// @vitest-environment node
/**
 * The Rebalancer's result: the exposures and cash movements (TL-7a of project 67) and the words of a tie-break left open
 * (SLIP-P), every text in Italian, French and Spanish.
 *
 * Why. The Italian walk of TL-7 step 0 found these texts in English on an Italian page: the source catalogues of the
 * Rebalancer held the English text in it, fr and es. The catalogue build fills a missing entry from English, so a copy of
 * English is the only trace an untranslated key leaves: this file reads the SOURCES,
 * `lib/features/tools/portfolio-rebalancer/i18n/<lang>.json`, directly.
 *
 * Contract. Each key of the lot exists, a non-empty string, in en, it, fr and es; its it, fr and es text differs from the
 * English one; and it keeps the English text's ICU placeholders (`{count}`), no more and no fewer.
 *
 * Control. The reader is proven on a neighbour translated before the lot, `exposure.mapAbove`: found in the four
 * languages and different from English in it, fr and es.
 *
 * Red before TL-7a: its 22 keys held the English text in it, fr and es. Red before SLIP-P: two of its keys did, two were
 * missing. Red before SLIP-D3: four more held English. Registered in
 * `scripts/test_runner/_frontend_utility.py`, in the Vitest list of `front_utility_unit` (action `core-unit`), next to
 * `ownerEmailChangeChecks.test.ts`.
 */
import {readFileSync} from 'node:fs';
import {describe, expect, it} from 'vitest';

const LANGUAGES = ['en', 'it', 'fr', 'es'] as const;
type Lang = (typeof LANGUAGES)[number];
const TRANSLATIONS: readonly Lang[] = ['it', 'fr', 'es'];
const RESULT = 'tools.portfolioRebalancer.planner.result';

/** The keys of the lots, under `RESULT`: the exposures, the cash movements (sales and taxes too), and the tie-break left open. */
const LOT = [
    'exposure.title',
    'exposure.help',
    'exposure.scope',
    'exposure.legendNow',
    'exposure.legendAfter',
    'exposure.legendTarget',
    'exposure.now',
    'exposure.after',
    'exposure.target',
    'exposure.cash',
    'exposure.belowTarget',
    'exposure.aboveTarget',
    'exposure.onTarget',
    'exposure.showAll',
    'exposure.showFewer',
    'ledger.fields.transfer_in',
    'ledger.fields.transfer_out',
    'ledger.help.transfer_in',
    'ledger.help.transfer_out',
    'ledger.help.funding_in',
    'ledger.help.funding_out',
    // The sales and their taxes (PN-F4b of release 1.5): with the four above, every column whose help is the Rebalancer's
    // own (`planner/result/model.ts`, `REBALANCER_HELP_FIELDS`).
    'ledger.help.gross_sell_credit',
    'ledger.help.sell_fees',
    'ledger.help.broker_withheld_tax',
    'ledger.help.foreign_withholding_tax',
    'ledger.help.self_reserved_tax',
    'states.limit.tieBreak',
    'states.tieBreakNotApplied',
    'proof.sameData',
    'proof.fixedOrderNotApplied',
    // SLIP-D3: read by the PAC's proof too since its cascade is the Rebalancer's.
    'proof.tieBreaks',
    'proof.fixedOrder',
    'proof.help.status',
    'badges.help.optimalProven',
] as const;

/** `lib/features/tools/portfolio-rebalancer/i18n/<lang>.json`, read from disk, never through the generated catalogue. */
function source(lang: Lang): unknown {
    return JSON.parse(readFileSync(new URL(`../features/tools/portfolio-rebalancer/i18n/${lang}.json`, import.meta.url), 'utf8'));
}

/** The value at a dotted key of a nested source; `undefined` when any step is missing or not an object. */
function valueAt(tree: unknown, key: string): unknown {
    let current: unknown = tree;
    for (const step of key.split('.')) {
        if (current === null || typeof current !== 'object') return undefined;
        current = (current as Record<string, unknown>)[step];
    }
    return current;
}

/** The ICU placeholders of a text, sorted: `{count}` → `count`. */
function placeholders(text: string): string[] {
    return [...text.matchAll(/\{(\w+)/g)].map((match) => match[1]).sort();
}

const SOURCES = Object.fromEntries(LANGUAGES.map((lang) => [lang, source(lang)])) as Record<Lang, unknown>;

function text(lang: Lang, key: string): string {
    const value = valueAt(SOURCES[lang], `${RESULT}.${key}`);
    expect(typeof value, `${lang} ${key}`).toBe('string');
    expect((value as string).trim(), `${lang} ${key}`).not.toBe('');
    return value as string;
}

describe('the Rebalancer result, translated (TL-7a, SLIP-P)', () => {
    it('reads a neighbour translated before the lot, in the four languages', () => {
        const english = text('en', 'exposure.mapAbove');
        for (const lang of TRANSLATIONS) expect(text(lang, 'exposure.mapAbove'), lang).not.toBe(english);
    });

    it.each(LOT)('%s: in Italian, French and Spanish, not a copy of English, with the same placeholders', (key) => {
        const english = text('en', key);
        for (const lang of TRANSLATIONS) {
            const translated = text(lang, key);
            expect(translated, `${lang} ${key}`).not.toBe(english);
            expect(placeholders(translated), `${lang} ${key}`).toEqual(placeholders(english));
        }
    });
});

/**
 * One word for cash in the Rebalancer (TL-5c, developer decision D-10 of 25/11/2026): the term of «Left in cash» and
 * «Cash with no target» in each language, so «cassa» in Italian, «liquidités» in French, «liquidez» in Spanish, «cash» in
 * English. The other word of each language may not appear in any text of the Rebalancer's own catalogue.
 *
 * One exception, checked rather than allowed: `brokers.cashOnlyHint` names the planner's step, whose label is shared with
 * the PAC (`tools.pacAllocator.planner.steps.liquidity`, «Liquidità», «Liquidity») and stays out of this lot. The hint
 * must quote that label exactly; only that quotation is set aside before the search.
 *
 * Red before TL-5c: Italian held «liquidità» in 11 texts, Spanish «efectivo» in 29.
 */
const OTHER_WORD: Record<Lang, RegExp> = {it: /liquidit/i, fr: /esp[eè]ces|tr[eé]sorerie/i, es: /efectivo/i, en: /liquidity/i};
const CASH_WORD: Record<Lang, RegExp> = {it: /cassa/i, fr: /liquidités/i, es: /liquidez/i, en: /cash/i};
const STEP_HINT = 'brokers.cashOnlyHint';
const PLANNER = 'tools.portfolioRebalancer.planner';

/** The shared step's label, read from the PAC's source catalogue. */
function stepLabel(lang: Lang): string {
    const tree = JSON.parse(readFileSync(new URL(`../features/tools/pac-allocator/i18n/${lang}.json`, import.meta.url), 'utf8'));
    const label = valueAt(tree, 'tools.pacAllocator.planner.steps.liquidity');
    expect(typeof label, `${lang} steps.liquidity`).toBe('string');
    return label as string;
}

/** Every string of a nested source, with its dotted key. */
function strings(tree: unknown, prefix = ''): [string, string][] {
    if (typeof tree === 'string') return [[prefix, tree]];
    if (tree === null || typeof tree !== 'object') return [];
    return Object.entries(tree as Record<string, unknown>).flatMap(([key, value]) => strings(value, prefix ? `${prefix}.${key}` : key));
}

describe('the Rebalancer says cash with one word (TL-5c, D-10)', () => {
    it.each(LANGUAGES)('%s: the anchors «Left in cash» and «Cash with no target» use the word', (lang) => {
        for (const key of ['kpi.finalCash', 'allocation.untargetedCash']) expect(text(lang, key), `${lang} ${key}`).toMatch(CASH_WORD[lang]);
    });

    it.each(LANGUAGES)('%s: the hint quotes the shared step label', (lang) => {
        const hint = valueAt(SOURCES[lang], `${PLANNER}.${STEP_HINT}`);
        expect(hint, lang).toContain(stepLabel(lang));
    });

    it.each(LANGUAGES)('%s: no text of the Rebalancer uses the other word', (lang) => {
        const label = stepLabel(lang);
        const offenders = strings(SOURCES[lang])
            .map(([key, value]) => [key, key === `${PLANNER}.${STEP_HINT}` ? value.replace(label, '') : value] as const)
            .filter(([, value]) => OTHER_WORD[lang].test(value))
            .map(([key]) => key);
        expect(offenders, lang).toEqual([]);
    });
});

/**
 * One word for cash in the planner's shared result too (SLIP-D of project 67, developer decision 6 of 02/12/2026: «testi
 * uguali dove possibile e dove hanno senso»). The PAC and the Rebalancer show the same result texts, read from the PAC's
 * catalogue under `tools.pacAllocator.planner.result`: there too the other word of each language may not appear. The rest
 * of the shared catalogue (steps, Brokers, targets, issues…) follows in TL-7.
 *
 * Checked exceptions, not allowed ones: in Spanish «efectivo» also means «effective», the rate a conversion really gets
 * (`detail.conversionAction`, `detail.conversionAuto`, `plan.fxRates`). There the word must follow the rate it qualifies,
 * and only that occurrence is set aside before the search.
 *
 * Red before SLIP-D: Italian held «liquidità» in 24 result texts, Spanish «efectivo» (as cash) in 22, English «liquidity»
 * in 1.
 */
const SHARED_RESULT = 'tools.pacAllocator.planner.result';

/** `lib/features/tools/pac-allocator/i18n/<lang>.json`, read from disk. */
function sharedSource(lang: Lang): unknown {
    return JSON.parse(readFileSync(new URL(`../features/tools/pac-allocator/i18n/${lang}.json`, import.meta.url), 'utf8'));
}

/** Spanish «efectivo» as «effective»: the key, and the exact words it must hold, set aside before the search. */
const EFFECTIVE_RATE: Record<string, string> = {
    'detail.conversionAction': '{rate} {destination} efectivo',
    'detail.conversionAuto': '{rate} {destination} efectivo',
    'plan.fxRates': '{effective} efectivo',
};

describe('the shared result says cash with one word (SLIP-D, decision 6)', () => {
    it.each(LANGUAGES)('%s: the anchors «cash at the start → at the end» and «free cash» use the word', (lang) => {
        for (const key of ['kpi.cashTitle', 'kpi.parts.freeCash']) {
            const value = valueAt(sharedSource(lang), `${SHARED_RESULT}.${key}`);
            expect(value, `${lang} ${key}`).toMatch(CASH_WORD[lang]);
        }
    });

    it('es: the effective rate keeps its word, right after the rate', () => {
        for (const [key, words] of Object.entries(EFFECTIVE_RATE)) expect(valueAt(sharedSource('es'), `${SHARED_RESULT}.${key}`), key).toContain(words);
    });

    it.each(LANGUAGES)('%s: no result text uses the other word', (lang) => {
        const offenders = strings(valueAt(sharedSource(lang), SHARED_RESULT))
            .map(([key, value]) => [key, lang === 'es' && key in EFFECTIVE_RATE ? value.replace(EFFECTIVE_RATE[key], '') : value] as const)
            .filter(([, value]) => OTHER_WORD[lang].test(value))
            .map(([key]) => key);
        expect(offenders, lang).toEqual([]);
    });
});

/**
 * The priority is a tie-break, not a weight (SLIP-D of project 67, SLIP-0 §4.3, REB's text of 02/12/2026): it counts only
 * between plans with the same score and the same number of operations, and never worsens the score. The help of a route's
 * priority and of a source's says it with the same text, in each language, and names the score with the Rebalancer's own
 * word for its score («Punteggio», «Puntuación»…).
 *
 * Red before SLIP-D: the two texts differed, and spoke of plans «equally close to the target»; the route's said the
 * priority «weighs more than the fees».
 */
const PRIORITY_HELP = ['tools.pacAllocator.planner.route.priorityHelp', 'tools.pacAllocator.planner.brokerEditor.priorityHelp'] as const;
const SCORE_WORD: Record<Lang, RegExp> = {it: /punteggio/i, fr: /score/i, es: /puntuación/i, en: /score/i};

describe('the priority help, a tie-break (SLIP-D, SLIP-0 §4.3)', () => {
    it.each(LANGUAGES)('%s: one text for routes and sources, naming the score', (lang) => {
        const [route, source] = PRIORITY_HELP.map((key) => valueAt(sharedSource(lang), key));
        expect(typeof route, lang).toBe('string');
        expect(source, lang).toBe(route);
        expect(route, lang).toMatch(SCORE_WORD[lang]);
    });
});

/**
 * The names of the cascade's stages (SLIP-D3 of project 67): the PAC and the Rebalancer name them from the PAC's catalogue
 * (`tools.pacAllocator.planner.objectives.<code>`), the Rebalancer's route priority from its own. Each is translated;
 * French keeps «Score», the word of its own `header.score`.
 *
 * Red before SLIP-D3: «Score», «Distance from the targets», «Fewer operations» and «Route priority» in English.
 */
const STAGE_NAMES: readonly [string, string, readonly Lang[]][] = [
    ['pac-allocator', 'tools.pacAllocator.planner.objectives.plan_score', ['it', 'es']],
    ['pac-allocator', 'tools.pacAllocator.planner.objectives.target_distance', TRANSLATIONS],
    ['pac-allocator', 'tools.pacAllocator.planner.objectives.operation_count', TRANSLATIONS],
    ['portfolio-rebalancer', 'tools.portfolioRebalancer.planner.objectives.route_priority', TRANSLATIONS],
];

describe("the names of the cascade's stages, translated (SLIP-D3)", () => {
    it.each(STAGE_NAMES)('%s %s', (catalogue, key, languages) => {
        const read = (lang: Lang) => valueAt(JSON.parse(readFileSync(new URL(`../features/tools/${catalogue}/i18n/${lang}.json`, import.meta.url), 'utf8')), key);
        const english = read('en');
        expect(typeof english).toBe('string');
        for (const lang of languages) expect(read(lang), lang).not.toBe(english);
    });
});

/**
 * The distance in money (SLIP-D3b of project 67; the coordinator's choice (a) of 03/12): the score's distance is a sum of
 * squared gaps divided by the total it is measured on (F in the Rebalancer, R in the PAC), so it reads in money. Both
 * Tools call it «distance in money», never «/F»; «Distance from the targets» stays the name of the squared sum, the
 * stage `target_distance`, so each name has one number.
 *
 * Red before SLIP-D3b: «Distance/F {value}», «λ × distance/F + …».
 */
const DISTANCE_IN_MONEY: Record<Lang, string> = {en: 'Distance in money {value}', it: 'Distanza in denaro {value}', fr: 'Distance en argent {value}', es: 'Distancia en dinero {value}'};

describe("the score's distance is the distance in money (SLIP-D3b)", () => {
    it.each(LANGUAGES)('%s', (lang) => {
        expect(text(lang, 'header.distance')).toBe(DISTANCE_IN_MONEY[lang]);
        const stage = valueAt(sharedSource(lang), 'tools.pacAllocator.planner.objectives.target_distance');
        expect(text(lang, 'header.distance')).not.toBe(`${stage} {value}`);
        const help = text(lang, 'header.scoreHelp');
        expect(help).not.toMatch(/\/F\b/);
        expect(help).toContain(DISTANCE_IN_MONEY[lang].replace(' {value}', '').toLowerCase());
    });
});

/**
 * The PAC's distance help (SLIP-D3b2 of project 67): its own text, translated, naming the base it is measured on with the
 * name the «Base of the targets» tile gives it; the Rebalancer's keeps «the whole portfolio».
 *
 * Red before SLIP-D3b2: the PAC had no text of its own and showed the Rebalancer's.
 */
const WHOLE_PORTFOLIO: Record<Lang, RegExp> = {en: /whole portfolio/i, it: /intero portafoglio/i, fr: /tout le portefeuille/i, es: /toda la cartera/i};

describe("the PAC's distance help names its base (SLIP-D3b2)", () => {
    it.each(LANGUAGES)('%s', (lang) => {
        const help = valueAt(sharedSource(lang), 'tools.pacAllocator.planner.result.header.distanceHelp');
        const base = valueAt(sharedSource(lang), 'tools.pacAllocator.planner.result.kpi.fixedReference');
        expect(typeof help, lang).toBe('string');
        expect((help as string).toLowerCase(), lang).toContain((base as string).toLowerCase());
        if (lang !== 'en') expect(help, lang).not.toBe(valueAt(sharedSource('en'), 'tools.pacAllocator.planner.result.header.distanceHelp'));
        expect(text(lang, 'header.distanceHelp'), lang).toMatch(WHOLE_PORTFOLIO[lang]);
    });
});

/**
 * The PAC's own texts of the common allocation table (SLIP-D3c of project 67): the name of the base's costs, the helps of
 * the two parts and of the final share, the line under the cash rows. Each exists in the four languages and is translated.
 */
const PAC_ALLOCATION = ['result.allocation.costs', 'result.allocation.untargetedCashHelp', 'result.allocation.costsHelp', 'result.allocation.cashRowsNote', 'result.assets.finalShareHelp'] as const;

describe("the PAC's allocation texts, translated (SLIP-D3c)", () => {
    it.each(PAC_ALLOCATION)('%s', (key) => {
        const read = (lang: Lang) => valueAt(sharedSource(lang), `tools.pacAllocator.planner.${key}`);
        const english = read('en');
        expect(typeof english).toBe('string');
        for (const lang of TRANSLATIONS) {
            expect(typeof read(lang), lang).toBe('string');
            expect(read(lang), lang).not.toBe(english);
        }
    });
});

/**
 * One word for cash in the whole shared catalogue (TL-7b of project 67, decision 6): steps, Brokers, targets, problems,
 * issues, the result. The checked exceptions of the result's block, plus one: the ICU branch key `liquidity` of
 * `copy.allInPlan`, a code value the component passes, never a word on screen.
 *
 * The step's own name is the word, and the texts that send the user to that step quote its name exactly.
 *
 * Red before TL-7b: Italian held «liquidità» in 41 texts outside the result, Spanish «efectivo» in 14, English
 * «liquidity» in 20, French «trésorerie» in 1.
 */
const PLANNER_SHARED = 'tools.pacAllocator.planner';
const ICU_BRANCH = /\bliquidity \{/g;

describe('the whole shared catalogue says cash with one word (TL-7b, decision 6)', () => {
    it.each(LANGUAGES)('%s: no text uses the other word', (lang) => {
        const offenders = strings(valueAt(sharedSource(lang), PLANNER_SHARED))
            .map(([key, value]) => {
                const local = key.replace(/^result\./, '');
                const kept = lang === 'es' && key.startsWith('result.') && local in EFFECTIVE_RATE ? value.replace(EFFECTIVE_RATE[local], '') : value;
                return [key, kept.replace(ICU_BRANCH, '{')] as const;
            })
            .filter(([, value]) => OTHER_WORD[lang].test(value))
            .map(([key]) => key);
        expect(offenders, lang).toEqual([]);
    });

    it.each(LANGUAGES)('%s: the step is named with the word, and the texts that send to it quote its name', (lang) => {
        const step = valueAt(sharedSource(lang), `${PLANNER_SHARED}.steps.liquidity`) as string;
        expect(step, lang).toMatch(CASH_WORD[lang]);
        for (const key of ['brokerEditor.noFunding', 'brokers.fundingOnlyHint']) expect(valueAt(sharedSource(lang), `${PLANNER_SHARED}.${key}`), `${lang} ${key}`).toContain(step);
    });

    it('the ICU branch key stays a code value', () => {
        for (const lang of LANGUAGES) expect(valueAt(sharedSource(lang), `${PLANNER_SHARED}.copy.allInPlan`), lang).toContain('liquidity {');
    });
});

/**
 * The PAC's texts still in English on an Italian, French or Spanish page (TL-7b): the proof's reasons and notes, two
 * states, the rounding note on a cash limit, the margin of a local optimum. Each is translated in it, fr and es.
 */
const PAC_TRANSLATED = [
    'issues.allocation.cash_limit_exceeded_by_rounding',
    'result.proof.reasons.allocation.proof_not_confirmed',
    'result.proof.reasons.allocation.limits_leave_no_rounding_room',
    'result.proof.notConfirmed',
    'result.proof.limitsLeaveNoRoundingRoom',
    'result.states.limit.solverError',
    'result.states.noIncumbent.completedBody',
    'result.badges.help.margin',
    'result.badges.notProvenWithin',
] as const;

describe("the PAC's texts left in English, translated (TL-7b)", () => {
    it.each(PAC_TRANSLATED)('%s', (key) => {
        const read = (lang: Lang) => valueAt(sharedSource(lang), `${PLANNER_SHARED}.${key}`) as string;
        const english = read('en');
        for (const lang of TRANSLATIONS) {
            expect(read(lang), lang).not.toBe(english);
            expect(placeholders(read(lang)), lang).toEqual(placeholders(english));
        }
    });
});

/**
 * D-7c of project 67 (the developer, 09/12: «fermiamoci qui, evitiamo di essere troppo prolissi»): the line under the
 * fixed order says one thing only. With the same data, no plan beats the score of a proven optimum, within the solver's
 * small margin. It names the badge as the result shows it, and nothing follows: no clause on plans with the same score.
 *
 * Red before D-7c: the four texts went on, after a semicolon, with «if several plans have the same final score…», and
 * named no badge.
 */
describe('the proof line under the fixed order, one sentence (D-7c)', () => {
    it.each(LANGUAGES)('%s', (lang) => {
        const line = text(lang, 'proof.sameData');
        const badge = valueAt(sharedSource(lang), 'tools.pacAllocator.planner.result.badges.optimalProven');
        expect(typeof badge, `${lang} badges.optimalProven`).toBe('string');
        expect(line, 'it names the badge as the result shows it').toContain(`«${badge as string}»`);
        expect(line, 'one sentence: no clause after a semicolon').not.toMatch(/;/);
        expect(line.trim(), 'one sentence: a single full stop, at the end').toMatch(/^[^.]*\.$/);
    });
});
