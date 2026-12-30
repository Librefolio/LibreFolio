/** What SvelteKit tells of a page, with the address the app knows it by. */
import {appUrl} from '../demoAddress';

/** Read through: a field asked later says what it says then. */
const readThrough = <Told extends object>(told: Told, change: (name: string | symbol, value: unknown) => unknown): Told => new Proxy(told, {get: (_told, name) => change(name, Reflect.get(told, name))});

/** A page: `$page`, `page`. */
export const appPage = <Page extends {url: URL}>(page: Page): Page => readThrough(page, (name, value) => (name === 'url' ? appUrl(value as URL) : value));

/** A navigation, with the pages it goes from and to: each may be none, and one left before SvelteKit had opened it has no address yet. */
export const appNavigation = <Navigation extends object>(navigation: Navigation): Navigation =>
    readThrough(navigation, (name, value) => {
        if ((name !== 'from' && name !== 'to') || !value) return value;
        const side = value as {url: URL | null};
        return {...side, url: side.url && appUrl(side.url)};
    });
