/**
 * The controls a visitor reaches with one press (`demoPlaces.ts`), pressed: by the recording those that ask a
 * question of their own, and by the visit of the finished site all those a page shows.
 */
import type {Page} from '@playwright/test';
import {addressOf, familyOf, isChoice, isNamed, notPressed, placeName, undoesItself, wantsAsOpened, type Place} from './demoPlaces';
import type {Walk} from './demoPages';

/** What can be pressed. A field to write in cannot, and a link opens a page that has its own visit. */
const CONTROLS = 'button, summary, select, input[type="checkbox"], input[type="radio"], [role="button"], [role="tab"], [role="switch"], [role="checkbox"], [role="combobox"], [role="option"], [role="menuitem"]';
/** A window over the page: what is inside is two presses away. A list that opens under its control is not one. */
const DIALOG = '[role="dialog"], [role="alertdialog"], dialog[open]';

/** The names of what can be pressed now, outside any dialog, but the choice already made in a list. One without a name of its own has its holder's: `~holder<tag>`. */
const shown = (page: Page): Promise<string[]> =>
    page.evaluate(
        ({controls, dialog}) =>
            [...document.querySelectorAll<HTMLElement>(controls)]
                .filter((one) => one.checkVisibility({visibilityProperty: true}) && !(one as HTMLButtonElement).disabled && one.getAttribute('aria-disabled') !== 'true' && !one.closest(dialog) && !(one.getAttribute('aria-selected') === 'true' && one.dataset.testid?.includes('-option-')))
                .map((one) => one.dataset.testid ?? `~${one.closest<HTMLElement>('[data-testid]')?.dataset.testid ?? ''}<${one.tagName.toLowerCase()}>`),
        {controls: CONTROLS, dialog: DIALOG},
    );
const dialogs = (page: Page) => page.evaluate((dialog) => [...document.querySelectorAll<HTMLElement>(dialog)].filter((one) => one.checkVisibility()).length, DIALOG);

/** A place as a new visitor finds it: what the presses before left in the browser is forgotten. */
export async function openPlace(walk: Walk, place: Place, id?: string | number): Promise<void> {
    if (walk.page.url().startsWith('http')) {
        await walk.page.evaluate(() => {
            // What the app would still save as the page goes away is saved now: after this it would be found by the page opened next.
            window.dispatchEvent(new Event('pagehide'));
            localStorage.clear();
            sessionStorage.clear();
        });
    }
    await walk.go(`${placeName(place)}${id === undefined ? '' : ` ${id}`}`, addressOf(place, id), place.ready);
    if (place.tab) await walk.press(place.tab);
}

const named = (names: readonly string[], patterns: readonly string[]) => [...new Set(names)].filter((name) => patterns.some((pattern) => isNamed(pattern, name)));

/** The folds that hold what a place asks, opened. */
async function openFolds(walk: Walk, {opens = []}: Place): Promise<void> {
    for (const fold of named(await shown(walk.page), opens)) await walk.press(fold);
}

/** Presses, one at a time and from the page as it opens, the controls whose question the page does not ask by itself. Returns the names it met. */
export async function pressAsking(walk: Walk, place: Place, id?: string | number): Promise<string[]> {
    const {page} = walk;
    const asks = Object.entries(place.asks ?? {});
    if (asks.length === 0) return [];
    const open = async () => {
        await openPlace(walk, place, id);
        await openFolds(walk, place);
    };
    await open();
    const found = named(
        await shown(page),
        asks.map(([pattern]) => pattern),
    );
    for (const [index, name] of found.entries()) {
        const [, undo] = asks.find(([pattern]) => isNamed(pattern, name))!;
        await walk.press(name);
        if (undo === 'again') {
            await walk.press(name);
            continue;
        }
        if (undo === 'close') {
            await page.keyboard.press('Escape');
            await walk.settle();
            if ((await dialogs(page)) === 0) continue;
        }
        if (index < found.length - 1) await open();
    }
    return found;
}

interface Counted {
    /** The families pressed. */
    pressed: string[];
    /** The families left, by reason. */
    left: Record<string, string[]>;
}

/**
 * Presses everything a place shows, one family at a time, then what a press unfolded in the page or in a list. The choices
 * that every page has, a view or a dimension, stay as they are pressed; a filter is undone, a
 * window or a list is closed, and after a press that chose from a list, went elsewhere or was told of by the bar the place is
 * opened again. `asked` says how many
 * questions there were until now, `after` whether the press left all as it should be (it is told what unfolded the control, if anything did), and `lost` hears of a control that cannot
 * be found again. `absent`: the controls that choose what this site was not recorded for, left and counted.
 */
export async function pressEverything(
    walk: Walk,
    place: Place,
    id: string | number | undefined,
    {asked, after, lost, absent = []}: {asked: () => Promise<number>; after: (name: string, opener?: string) => Promise<boolean>; lost: (name: string) => void; absent?: readonly string[]},
): Promise<Counted> {
    const {page} = walk;
    const found = new Map<string, {name: string; opener?: string}>();
    const left: Record<string, string[]> = {};
    const meet = (names: readonly string[], opener?: string) => {
        for (const name of names) {
            if (absent.includes(name)) {
                // By its own name: another entry of the same list can still be pressed.
                const own = `${opener ?? ''} ${name}`.trim();
                const others = (left['this site is not recorded for it'] ??= []);
                if (!others.includes(own)) others.push(own);
                continue;
            }
            const family = familyOf(name, opener);
            if (found.has(family) || Object.values(left).some((families) => families.includes(family))) continue;
            const reason = notPressed(name, place);
            if (reason) (left[reason] ??= []).push(family);
            else found.set(family, {name, opener});
        }
    };
    const press = async (name: string) => {
        walk.step = `${walk.step.split(' · ')[0]} · ${name}`;
        const isThere = await page.evaluate(
            ({name, controls, dialog}) => {
                const holder = /^~(.*)<(\w+)>$/.exec(name);
                const one = [...document.querySelectorAll<HTMLElement>(controls)].find((control) => {
                    if (!control.checkVisibility({visibilityProperty: true}) || control.closest(dialog)) return false;
                    if (!holder) return control.dataset.testid === name;
                    return control.dataset.testid === undefined && (control.closest<HTMLElement>('[data-testid]')?.dataset.testid ?? '') === holder[1] && control.tagName.toLowerCase() === holder[2];
                });
                one?.click();
                return one !== undefined;
            },
            {name, controls: CONTROLS, dialog: DIALOG},
        );
        if (isThere) await walk.settle();
        return isThere;
    };

    /** A choice already made would make a filter's question the second press, and not the first. */
    let isAsOpened = true;
    const reopen = async () => {
        await openPlace(walk, place, id);
        isAsOpened = true;
    };
    await reopen();
    const where = () => {
        const {pathname, searchParams} = new URL(page.url());
        return `${pathname} ${searchParams.get('tab') ?? ''}`;
    };
    const here = where();
    meet(await shown(page));
    // The map grows while it is read: what a press unfolds comes after what was there.
    for (const [family, {name, opener}] of found) {
        const isUndone = undoesItself(name, place);
        if ((isUndone || wantsAsOpened(name)) && !isAsOpened) {
            await reopen();
            if (opener !== undefined) await press(opener);
        }
        const before = await asked();
        // The list it was in, or the fold, has been closed since: opened again here, or on the page as it opens.
        const again = async () => opener !== undefined && (await press(opener)) && (await press(name));
        if (!(await press(name)) && !(await again())) {
            await reopen();
            if (!(await again()) && !(await press(name))) {
                // It came out with other choices already made: more than one press from the page as it opens.
                if (opener === undefined) lost(name);
                else {
                    found.delete(family);
                    (left['more than one press away'] ??= []).push(family);
                }
                continue;
            }
        }
        const isWell = await after(name, opener);
        const hasAsked = (await asked()) > before;
        const isElsewhere = where() !== here;
        const isCovered = (await dialogs(page)) > 0;
        // One press more, and no further: a list with its entries, a fold with its controls.
        const unfolded = opener === undefined && !isElsewhere && !isCovered ? await shown(page) : [];
        meet(unfolded, name);
        let isLeftOpen = isCovered || unfolded.some(isChoice);
        if (isLeftOpen) {
            await page.keyboard.press('Escape');
            await walk.settle();
            // A list left open would be taken for the next control's.
            isLeftOpen = (await dialogs(page)) > 0 || (await shown(page)).some(isChoice);
        }
        if (!isWell || where() !== here || isLeftOpen || (opener !== undefined && hasAsked && !isUndone)) await reopen();
        else if (isUndone && hasAsked) await press(name);
        else if (hasAsked) isAsOpened = false;
    }
    return {pressed: [...found.keys()], left};
}
