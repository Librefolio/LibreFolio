/**
 * The one file a page of the built guide may ask the lane for and not get: the image of the «Buy Me a Coffee» button.
 *
 * The docs build fetches it (`scripts/update_js_cache.py`, resource `bmc-button`, optional) and goes on without it, so a
 * site built when the download failed does not have it. `javascripts/bmc-widget.js` then asks for it on every page, gets
 * a 404, keeps its text links, and Chromium writes a console error. Not a defect: the specs that judge every answer and
 * console line of a guide page let this through — a 404 of exactly this file — and nothing else.
 */
import type {ConsoleMessage} from '@playwright/test';

/** Its path on the lane: every page asks for it under the site's root, whatever its language folder. */
const COFFEE_BUTTON_PATH = '/mkdocs/javascripts/vendor/bmc-button/default-green.png';

/** Whether an answer of the lane is the 404 of the absent image. */
export function isAbsentCoffeeButton(status: number, url: URL): boolean {
    return status === 404 && url.pathname === COFFEE_BUTTON_PATH;
}

/** Whether a console message is the browser's echo of that 404, on the lane's `origin`. */
export function isAbsentCoffeeButtonEcho(message: ConsoleMessage, origin: string): boolean {
    return message.location().url === `${origin}${COFFEE_BUTTON_PATH}` && /status of 404\b/.test(message.text());
}
