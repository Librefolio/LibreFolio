/**
 * The address the user wrote, read back from the one the instance serves the icon at (PV-I4).
 *
 * The API gives every icon of another site as `/api/v1/icons/<address in base64url>.<signature>`, so that a browser asks
 * only the instance. A form shows the real address and compares with it: this is the twin of `original_icon_url`
 * (`backend/app/services/icons/signing.py`), and reads what it reads. No key is needed, the signature is not checked.
 *
 * @module utils/icons/servedIcon
 */

/** A served address, also as a browser's «copy image address» gives it: an origin before, the page's own query after. */
const SERVED_ADDRESS = /^(?:https?:\/\/[^/?#\\]+)?\/api\/v1\/icons\/([A-Za-z0-9_-]+)\.[A-Za-z0-9_-]+(?:[?#].*)?$/i;

/** The text of a token; null when it is no base64url of a UTF-8 text. */
function decodeToken(token: string): string | null {
    try {
        const bytes = Uint8Array.from(atob(token.replace(/-/g, '+').replace(/_/g, '/')), (character) => character.charCodeAt(0));
        return new TextDecoder('utf-8', {fatal: true, ignoreBOM: true}).decode(bytes) || null;
    } catch {
        return null;
    }
}

/**
 * The address `value` was made from when it is a served address, `value` itself otherwise. A served address made from
 * another one is followed to the end: what comes out is never a served address.
 */
export function originalIconUrl(value: string): string;
export function originalIconUrl(value: string | null | undefined): string | null | undefined;
export function originalIconUrl(value: string | null | undefined): string | null | undefined {
    let result = value;
    let candidate = value?.trim();
    while (candidate) {
        const served = SERVED_ADDRESS.exec(candidate);
        const original = served ? decodeToken(served[1]) : null;
        if (original === null) break;
        result = original;
        candidate = original;
    }
    return result;
}

/** Whether two icon values stand for the same image address, one served by the instance or both as typed. */
export function sameIconAddress(a: string | null | undefined, b: string | null | undefined): boolean {
    return (originalIconUrl(a) ?? null) === (originalIconUrl(b) ?? null);
}
