/**
 * An element's description for a screen reader (85 BTN-9): the text lives in a hidden span at the end of `body`, whose
 * id joins the element's `aria-describedby` beside the ids the caller set there. The text stays out of the element, so
 * out of its name: name = what the element is, description = its help.
 *
 * One mechanism for every help: `pressable` (a button's `help`), the plain `Tooltip` wrapper (its text, while closed
 * too: the body exists only while open) and the hand-built help buttons (`use:describedBy`). The span carries
 * `data-lf-description`.
 */

/**
 * A help written as HTML, as one plain line for a description: its text, a formula read as its MathML (KaTeX's HTML
 * glyphs and TeX source dropped), a space after a line break or a block so its lines do not read as one word. The
 * document is parsed inert, for its text only. Shared by the plain `Tooltip` and `pressable` (a `math` help).
 */
export function descriptionText(html: string): string {
    if (typeof DOMParser === 'undefined') return '';
    const doc = new DOMParser().parseFromString(html, 'text/html');
    doc.querySelectorAll('.katex-html, annotation').forEach((node) => node.remove());
    doc.querySelectorAll('br, p, div, li').forEach((node) => node.after(' '));
    return (doc.body.textContent ?? '').replace(/\s+/g, ' ').trim();
}

/** The ids of the descriptions, unique in the page. */
let describedCount = 0;

export interface Description {
    /** Sets the text; an empty text drops the description. */
    set(text: string): void;
    /** Removes the span and its id from `aria-describedby`. */
    drop(): void;
}

export function attachDescription(element: HTMLElement): Description {
    let span: HTMLElement | null = null;

    /** Adds or removes the id among the element's `aria-describedby`: the caller's own stay. */
    function list(id: string, listed: boolean) {
        const ids = (element.getAttribute('aria-describedby') ?? '').split(/\s+/).filter((other) => other && other !== id);
        if (listed) ids.push(id);
        if (ids.length > 0) element.setAttribute('aria-describedby', ids.join(' '));
        else element.removeAttribute('aria-describedby');
    }

    function drop() {
        if (!span) return;
        list(span.id, false);
        span.remove();
        span = null;
    }

    function set(text: string) {
        if (!text) {
            drop();
            return;
        }
        if (!span) {
            span = document.createElement('span');
            span.id = `lf-described-${++describedCount}`;
            span.hidden = true;
            span.dataset.lfDescription = '';
            document.body.appendChild(span);
            list(span.id, true);
        }
        span.textContent = text;
    }

    return {set, drop};
}

/** The same as an action: `use:describedBy={text}`; an empty or absent text describes nothing. */
export function describedBy(node: HTMLElement, text: string | undefined) {
    const description = attachDescription(node);
    description.set(text ?? '');
    return {
        update(next: string | undefined) {
            description.set(next ?? '');
        },
        destroy() {
            description.drop();
        },
    };
}
