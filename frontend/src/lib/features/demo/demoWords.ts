/**
 * What the demo says when it refuses, in the visitor's language: the app shows a refusal's text as it comes.
 *
 * The first script has no i18n catalogue, and a normal build must not carry these words: they live here.
 *
 * @module features/demo/demoWords
 */

export type DemoRefusal = 'save' | 'missing' | 'download' | 'sign_out';

const WORDS: Readonly<Record<string, Readonly<Record<DemoRefusal, string>>>> = {
    en: {save: 'Nothing can be saved in the demo', missing: 'Not available in the demo', download: 'Nothing can be downloaded in the demo', sign_out: 'The demo has no sign-in: you stay inside'},
    it: {save: 'Nella demo non è possibile salvare', missing: 'Non disponibile nella demo', download: 'Nella demo non si scarica', sign_out: 'La demo non ha accesso: resti dentro'},
    fr: {save: 'Dans la démo, il n’est pas possible d’enregistrer', missing: 'Indisponible dans la démo', download: 'Aucun téléchargement dans la démo', sign_out: 'La démo n’a pas de connexion : vous restez à l’intérieur'},
    es: {save: 'En la demo no es posible guardar', missing: 'No disponible en la demo', download: 'En la demo no se puede descargar', sign_out: 'La demo no tiene inicio de sesión: sigues dentro'},
};

/** Whether the app is written in that language: the four codes, `it`. */
export const speaks = (code: string): boolean => Object.hasOwn(WORDS, code);

/** `language` as the app keeps it, `it`, or as a browser says it, `it-IT`. English for any other, as the app does. */
export function refusalText(refusal: DemoRefusal, language: string): string {
    const code = language.slice(0, 2).toLowerCase();
    return (speaks(code) ? WORDS[code] : WORDS.en)[refusal];
}
