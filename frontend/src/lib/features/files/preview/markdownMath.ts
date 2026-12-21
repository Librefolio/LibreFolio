/**
 * The KaTeX pass of the Markdown preview: run on HTML that DOMPurify has already sanitised, it renders the `$$…$$`
 * paragraphs and the `$…$` spans of the text. It needs a DOM (`DOMParser`), so it runs in the browser only.
 */
import katex from 'katex';

export function enrichMarkdownHtml(html: string): string {
    if (!html) return html;

    const documentFragment = new DOMParser().parseFromString(html, 'text/html');
    renderMarkdownBlockMath(documentFragment);
    renderMarkdownInlineMath(documentFragment);
    return documentFragment.body.innerHTML;
}

function renderMarkdownBlockMath(documentFragment: Document): void {
    for (const paragraph of Array.from(documentFragment.body.querySelectorAll('p'))) {
        if (paragraph.children.length > 0) continue;

        const content = paragraph.textContent?.trim() ?? '';
        if (!content.startsWith('$$') || !content.endsWith('$$')) continue;

        const formula = content.slice(2, -2).trim();
        if (!formula) continue;

        paragraph.innerHTML = katex.renderToString(formula, {
            throwOnError: false,
            displayMode: true,
        });
        paragraph.classList.add('markdown-math-block');
    }
}

function renderMarkdownInlineMath(documentFragment: Document): void {
    const walker = documentFragment.createTreeWalker(documentFragment.body, NodeFilter.SHOW_TEXT);
    const textNodes: Text[] = [];

    let currentNode = walker.nextNode();
    while (currentNode) {
        const textNode = currentNode as Text;
        if (shouldRenderInlineMath(textNode)) {
            textNodes.push(textNode);
        }
        currentNode = walker.nextNode();
    }

    for (const textNode of textNodes) {
        replaceInlineMath(documentFragment, textNode);
    }
}

function shouldRenderInlineMath(textNode: Text): boolean {
    const parent = textNode.parentElement;
    const text = textNode.nodeValue ?? '';
    if (!parent || !text.includes('$')) return false;
    return !parent.closest('code, pre, .katex, .katex-display');
}

function replaceInlineMath(documentFragment: Document, textNode: Text): void {
    const content = textNode.nodeValue ?? '';
    const matches = Array.from(content.matchAll(/\$([^$\n]+?)\$/g));
    if (matches.length === 0) return;

    const fragment = documentFragment.createDocumentFragment();
    let cursor = 0;

    for (const match of matches) {
        const fullMatch = match[0];
        const formula = match[1];
        const start = match.index ?? -1;
        if (start < cursor) continue;

        if (start > cursor) {
            fragment.append(documentFragment.createTextNode(content.slice(cursor, start)));
        }

        const wrapper = documentFragment.createElement('span');
        wrapper.innerHTML = katex.renderToString(formula, {
            throwOnError: false,
            displayMode: false,
        });
        while (wrapper.firstChild) {
            fragment.append(wrapper.firstChild);
        }

        cursor = start + fullMatch.length;
    }

    if (cursor < content.length) {
        fragment.append(documentFragment.createTextNode(content.slice(cursor)));
    }

    textNode.parentNode?.replaceChild(fragment, textNode);
}
