/**
 * What the demo's bar writes (SD-3): the approved sentences in the four languages, with the days written the way each
 * language writes them. The messages are the real ones of `./i18n`, formatted by svelte-i18n.
 */
import {get} from 'svelte/store';
import {_, addMessages, init, locale} from 'svelte-i18n';
import {beforeAll, describe, expect, it} from 'vitest';
import appEn from '$lib/i18n/en.json';
import appEs from '$lib/i18n/es.json';
import appFr from '$lib/i18n/fr.json';
import appIt from '$lib/i18n/it.json';
import riskEn from '$lib/features/risk/i18n/en.json';
import riskEs from '$lib/features/risk/i18n/es.json';
import riskFr from '$lib/features/risk/i18n/fr.json';
import riskIt from '$lib/features/risk/i18n/it.json';
import en from './i18n/en.json';
import es from './i18n/es.json';
import fr from './i18n/fr.json';
import itMessages from './i18n/it.json';
import {demoBarText, writeMessage} from './demoBarText';
import type {DemoNotice} from './demoNotice';

const LOCALES = {en: 'en-GB', it: 'it', fr: 'fr', es: 'es'} as const;
type Language = keyof typeof LOCALES;

beforeAll(async () => {
    // The ready windows wear the names the app gives their buttons.
    addMessages('en', {datePicker: appEn.datePicker}, riskEn, en);
    addMessages('it', {datePicker: appIt.datePicker}, riskIt, itMessages);
    addMessages('fr', {datePicker: appFr.datePicker}, riskFr, fr);
    addMessages('es', {datePicker: appEs.datePicker}, riskEs, es);
    // It reads the app's own English messages too: left running, it would put English back after a test has chosen its language.
    await init({fallbackLocale: 'en', initialLocale: 'en'});
});

async function written(language: Language, notice: DemoNotice | null, recordedOn: string | undefined): Promise<[string, string | null]> {
    await locale.set(language);
    const text = demoBarText(notice, recordedOn, LOCALES[language]);
    return [writeMessage(text.title, get(_)), text.body ? writeMessage(text.body, get(_)) : null];
}

describe('the bar at rest', () => {
    it.each<[Language, string, string]>([
        ['it', 'L’app è vera, i soldi no.', 'Prezzi simulati, dati dell’11 feb 2027.'],
        ['en', 'Real app, pretend money.', 'Simulated prices, data of 11 Feb 2027.'],
        ['fr', 'L’appli est vraie, l’argent non.', 'Prix simulés, données du 11 févr. 2027.'],
        ['es', 'La app es real, el dinero no.', 'Precios simulados, datos del 11 feb 2027.'],
    ])('%s: the headline, and the day of the recording', async (language, title, body) => {
        expect(await written(language, null, '2027-02-11')).toEqual([title, body]);
    });

    it('Italian elides before 8 and 11 only', async () => {
        expect((await written('it', null, '2027-03-08'))[1]).toBe('Prezzi simulati, dati dell’8 mar 2027.');
        expect((await written('it', null, '2027-03-12'))[1]).toBe('Prezzi simulati, dati del 12 mar 2027.');
    });

    it('without a recording there is no day to say', async () => {
        expect(await written('en', null, undefined)).toEqual(['Real app, pretend money.', null]);
    });
});

describe('the two choices', () => {
    it.each<[Language, string, string, string]>([
        ['it', 'Installala da te', 'Voglio saperne di più', 'Prezzi simulati.'],
        ['en', 'Install it yourself', 'Tell me more', 'Simulated prices.'],
        ['fr', 'L’installer soi-même', 'Je veux en savoir plus', 'Prix simulés.'],
        ['es', 'Instálala tú', 'Quiero saber más', 'Precios simulados.'],
    ])('%s: the link, the button, and the short sentence beside them', async (language, link, button, short) => {
        await locale.set(language);
        const say = get(_);
        expect([say('demoBar.install'), say('demoBar.cloud'), say('demoBar.simulated')]).toEqual([link, button, short]);
    });
});

describe('a period that is not in the demo', () => {
    const month: DemoNotice = {kind: 'period', start: '2027-01-11', end: '2027-02-11'};

    it.each<[Language, string, string]>([
        ['it', 'Questo periodo non è nella demo.', 'Vedi il più vicino: dall’11 gen all’11 feb 2027.'],
        ['en', 'This period is not in the demo.', 'You see the closest one: 11 Jan to 11 Feb 2027.'],
        ['fr', 'Cette période n’est pas dans la démo.', 'Vous voyez la plus proche : du 11 janv. au 11 févr. 2027.'],
        ['es', 'Este periodo no está en la demo.', 'Ves el más cercano: del 11 ene al 11 feb 2027.'],
    ])('%s: the closest one is named, the year once', async (language, title, body) => {
        expect(await written(language, month, '2027-02-11')).toEqual([title, body]);
    });

    it('across two years, both are written', async () => {
        expect((await written('en', {kind: 'period', start: '2026-12-02', end: '2027-02-11'}, '2027-02-11'))[1]).toBe('You see the closest one: 2 Dec 2026 to 11 Feb 2027.');
        expect((await written('it', {kind: 'period', start: '2026-12-02', end: '2027-02-12'}, '2027-02-11'))[1]).toBe('Vedi il più vicino: dal 2 dic 2026 al 12 feb 2027.');
    });

    it.each<[Language, string]>([
        ['it', 'Vedi il più vicino: l’11 feb 2027.'],
        ['en', 'You see the closest one: 11 Feb 2027.'],
        ['fr', 'Vous voyez la plus proche : le 11 févr. 2027.'],
        ['es', 'Ves el más cercano: el 11 feb 2027.'],
    ])('%s: a single day is one day', async (language, body) => {
        expect((await written(language, {kind: 'period', start: '2027-02-11', end: '2027-02-11'}, '2027-02-11'))[1]).toBe(body);
    });
});

it.each<[Language, string, string]>([
    ['it', 'Questo periodo non è nella demo.', 'Prezzi e cambi seguono i giorni scelti; variazioni e indicatori no.'],
    ['en', 'This period is not in the demo.', 'Prices and rates follow the days you chose; changes and indicators do not.'],
    ['fr', 'Cette période n’est pas dans la démo.', 'Les prix et les taux suivent les jours choisis ; les variations et les indicateurs, non.'],
    ['es', 'Este periodo no está en la demo.', 'Los precios y los tipos de cambio siguen los días elegidos; las variaciones y los indicadores, no.'],
])('%s: beside a line of the days chosen, no other period is named', async (language, title, body) => {
    expect(await written(language, {kind: 'series'}, '2027-02-11')).toEqual([title, body]);
});

it.each<[Language, string, string]>([
    ['it', 'Questa valuta non è nella demo.', 'Puoi usare: EUR, USD, GBP.'],
    ['en', 'This currency is not in the demo.', 'You can use: EUR, USD, GBP.'],
    ['fr', 'Cette devise n’est pas dans la démo.', 'Vous pouvez utiliser : EUR, USD, GBP.'],
    ['es', 'Esta moneda no está en la demo.', 'Puedes usar: EUR, USD, GBP.'],
])('%s: a currency that is not in the demo, with those that are', async (language, title, body) => {
    expect(await written(language, {kind: 'currency', currencies: ['EUR', 'USD', 'GBP']}, '2027-02-11')).toEqual([title, body]);
});

it.each<[Language, string, string]>([
    ['it', 'La curva di questo confronto non è nella demo.', 'Puoi usare: MSCI World Index, S&P 500.'],
    ['en', 'The curve of this comparison is not in the demo.', 'You can use: MSCI World Index, S&P 500.'],
    ['fr', 'La courbe de cette comparaison n’est pas dans la démo.', 'Vous pouvez utiliser : MSCI World Index, S&P 500.'],
    ['es', 'La curva de esta comparación no está en la demo.', 'Puedes usar: MSCI World Index, S&P 500.'],
])('%s: the curve against an index that is not in the demo, with those that are', async (language, title, body) => {
    expect(await written(language, {kind: 'curve', indexes: ['MSCI World Index', 'S&P 500']}, '2027-02-11')).toEqual([title, body]);
});

it.each<[Language, string, string, string]>([
    ['it', 'Questa finestra non è nella demo.', 'Puoi usare: 1S, 1M, 3M, 1A.', 'Puoi usare: 3M, 6M, 1A, Periodo.'],
    ['en', 'This window is not in the demo.', 'You can use: 1W, 1M, 3M, 1Y.', 'You can use: 3M, 6M, 1Y, Period.'],
    ['fr', 'Cette fenêtre n’est pas dans la démo.', 'Vous pouvez utiliser : 1S, 1M, 3M, 1A.', 'Vous pouvez utiliser : 3M, 6M, 1A, Période.'],
    ['es', 'Esta ventana no está en la demo.', 'Puedes usar: 1S, 1M, 3M, 1A.', 'Puedes usar: 3M, 6M, 1A, Periodo.'],
])('%s: a window written by hand, with the ready ones as their buttons are named: the rolling return has its own, and the risk others', async (language, title, rolling, risk) => {
    expect(await written(language, {kind: 'window', of: 'return'}, '2027-02-11')).toEqual([title, rolling]);
    expect(await written(language, {kind: 'window', of: 'risk'}, '2027-02-11')).toEqual([title, risk]);
});

it.each<['it' | 'en' | 'fr' | 'es', string]>([
    ['it', 'Questa scelta non è nella demo.'],
    ['en', 'This choice is not in the demo.'],
    ['fr', 'Ce choix n’est pas dans la démo.'],
    ['es', 'Esta opción no está en la demo.'],
])('%s: a choice nobody recorded, in one sentence', async (language, title) => {
    expect(await written(language, {kind: 'missing'}, '2027-02-11')).toEqual([title, null]);
});

it.each<['it' | 'en' | 'fr' | 'es', string]>([
    ['it', 'Nella demo non è possibile salvare.'],
    ['en', 'Nothing can be saved in the demo.'],
    ['fr', 'Dans la démo, il n’est pas possible d’enregistrer.'],
    ['es', 'En la demo no es posible guardar.'],
])('%s: a save of the administration, in one sentence', async (language, title) => {
    expect(await written(language, {kind: 'read_only'}, '2027-02-11')).toEqual([title, null]);
});

describe('what else the demo does not do', () => {
    it.each<['filter' | 'example' | 'download' | 'signed_in', string, string]>([
        ['filter', 'Questo filtro non è nella demo.', 'Le voci escluse sono ancora contate.'],
        ['example', 'Numeri di esempio.', 'La demo non ricalcola: il risultato è registrato e nell’app può essere diverso.'],
        ['download', 'Nella demo non si scarica.', 'Nell’app installata il file arriva sul tuo computer.'],
        ['signed_in', 'Nella demo non c’è un accesso.', 'Il portafoglio di esempio è aperto a tutti.'],
    ])('%s', async (kind, title, body) => {
        expect(await written('it', {kind}, '2027-02-11')).toEqual([title, body]);
        for (const language of ['en', 'fr', 'es'] as const) {
            const [other, text] = await written(language, {kind}, '2027-02-11');
            expect(other, `${language} title`).not.toMatch(/^demoBar\./);
            expect(text, `${language} body`).not.toMatch(/^demoBar\./);
            expect(other).not.toBe(title);
        }
    });
});
