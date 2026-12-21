/**
 * The zxcvbn scorer of `PasswordStrength`, loaded on the first password that needs a score (FS-A1 of release 1.5).
 *
 * The dictionaries weigh about 780 KB gzip. A static import kept them in the first load of every page, since the layout
 * reaches the meter through pages that are rarely drawn; here they arrive as their own chunks, once, when somebody types.
 */
export type PasswordScorer = (password: string) => number;

let scorer: PasswordScorer | null = null;
let pending: Promise<PasswordScorer> | null = null;

/** The scorer, if it has already been loaded: a meter mounted later scores at once, without a waiting frame. */
export function loadedPasswordScorer(): PasswordScorer | null {
    return scorer;
}

/** Loads the scorer once; a failed load is forgotten, so the next call tries again. */
export function loadPasswordScorer(): Promise<PasswordScorer> {
    pending ??= importScorer().then(
        (loaded) => (scorer = loaded),
        (error: unknown) => {
            pending = null;
            throw error;
        },
    );
    return pending;
}

async function importScorer(): Promise<PasswordScorer> {
    const [{zxcvbn, zxcvbnOptions}, common, en] = await Promise.all([import('@zxcvbn-ts/core'), import('@zxcvbn-ts/language-common'), import('@zxcvbn-ts/language-en')]);
    zxcvbnOptions.setOptions({
        translations: en.translations,
        graphs: common.adjacencyGraphs,
        dictionary: {...common.dictionary, ...en.dictionary},
    });
    return (password) => zxcvbn(password).score;
}
