/**
 * Documentation diagrams and callouts wear the app's colours — GR-10, GR-11.
 *
 * A page writes no colour in a diagram: a step is neutral, or the page says what it means with `class X lf-ok`
 * (`lf-no`, `lf-warn`, `lf-main`), and `javascripts/mermaid-early.js` and `static/extra.css` give the values from the
 * roles of `stylesheets/lf-tokens.css`. The sources are pinned by `utils docs-mermaid-colours`; this spec reads what the
 * browser paints, in both themes:
 *
 *   a. on seven pages (flowcharts, sequence diagrams, an ER diagram, two XY charts) every painted fill, stroke and text
 *      is one of the roles listed below for its kind, each role read from the page, never a copied value;
 *   b. a name reaches its box: each of the four gives its box its own fill, border and label colour;
 *   c. the palette toggle recolours the diagram that is there, without drawing it again;
 *   d. the enlarged copy (`diagram-zoom.js`) has the colours of the page.
 *
 * The lists are short on purpose: a new colour on a diagram is a decision, taken here too.
 *
 * The callouts (`!!!`, `???`: admonitions and `<details>`) take their tint, border, icon and arrow from the roles of
 * their type (`static/extra.css`). Every type of the theme and every name the guide's pages write is put on a page, open
 * and closed, and the callouts of two real pages are read where they are. A name with no colour of its own is a note.
 *
 * One more thing on the home page: the version dates of the download box are drawn at full opacity, because Material
 * fades `small` and the faded date is under 4.5:1 on the box's tint. The script that draws them is given invented data.
 *
 * Selectors: `div.mermaid`, `.node.lf-*`, `.dz-stage`, and the SVG Mermaid draws — the contract under test, not styling.
 * The shadow roots of the diagrams are open because `diagram-zoom.js` opens them. Of the callouts: `.admonition`,
 * `.admonition-title`, `details` and `summary`, the markup MkDocs writes. No text is asserted. Waiting: on
 * conditions only. Public and read-only: no sign-in, nothing written.
 *
 * Needs: the docs site built from these sources (`./dev.py mkdocs build`).
 */
import {readdirSync, readFileSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {expect, test, type Page} from '../fixtures/playwright';

const SITE_ROOT = '/mkdocs/';
const CORE_PATH = `${SITE_ROOT}developer/architecture/patterns/enricher_plugin_guide/core/`;
/** The pages read, with the names their diagrams give. */
const PAGES: {path: string; names: string[]}[] = [
    {path: `${SITE_ROOT}admin/service_exposure_funnel/`, names: ['lf-main', 'lf-no']},
    {path: `${SITE_ROOT}admin/configuration_accounts/sso/`, names: []},
    {path: CORE_PATH, names: ['lf-ok', 'lf-no', 'lf-warn', 'lf-main']},
    {path: `${SITE_ROOT}developer/architecture/patterns/plugin_settings/`, names: []},
    {path: `${SITE_ROOT}developer/architecture/database/users_access/`, names: []},
    {path: `${SITE_ROOT}financial-theory/fundamentals/taxation/`, names: []},
    {path: `${SITE_ROOT}financial-theory/technical-analysis/performance-metrics/portfolio-engine/net-annualized-return/`, names: []},
];

/** The roles a diagram may paint, by kind (`--lf-<role>`). */
const PAINT = {
    fill: ['surface-card', 'surface-panel', 'surface-page', 'border-subtle', 'text-primary', 'text-secondary', 'text-muted', 'success-soft', 'danger-soft', 'warning-soft'],
    stroke: ['text-primary', 'text-secondary', 'text-muted', 'border-input', 'border-subtle', 'surface-card', 'surface-panel', 'success', 'danger', 'warning', 'cat-stock', 'cat-etf'],
    text: ['text-primary', 'text-secondary', 'surface-card', 'success-on-soft', 'danger-on-soft', 'warning-on-soft'],
};

/** What each box looks like: a neutral one, then the four names. */
const BOXES = {
    neutral: {fill: 'surface-card', stroke: 'text-muted', text: 'text-primary'},
    'lf-ok': {fill: 'success-soft', stroke: 'success', text: 'success-on-soft'},
    'lf-no': {fill: 'danger-soft', stroke: 'danger', text: 'danger-on-soft'},
    'lf-warn': {fill: 'warning-soft', stroke: 'warning', text: 'warning-on-soft'},
    'lf-main': {fill: 'surface-card', stroke: 'text-primary', text: 'text-primary'},
};

type Where = 'page' | 'enlarged';

const PAGE_TIMEOUT_MS = 30_000;
/** Mermaid: a ~3 MB bundle fetched, parsed and run, then the diagram laid out — on a loaded machine. */
const DIAGRAM_TIMEOUT_MS = 30_000;

test.setTimeout(90_000);

/** Opens a documentation page in a scheme, every other origin refused but what `beforeLoad` answers. */
async function openPage(page: Page, baseURL: string | undefined, path: string, media: 'light' | 'dark', beforeLoad?: () => Promise<void>): Promise<void> {
    if (!baseURL) throw new Error('This spec needs the runner-provided baseURL');
    const origin = new URL(baseURL).origin;
    await page.route(
        (url) => (url.protocol === 'http:' || url.protocol === 'https:') && url.origin !== origin,
        (route) => route.abort('blockedbyclient'),
    );
    // A route set here answers before the refusal above: Playwright asks the last one set first.
    await beforeLoad?.();
    await page.emulateMedia({colorScheme: media});
    const response = await page.goto(path, {timeout: PAGE_TIMEOUT_MS});
    expect(response?.status(), `precondition: the lane serves ${path}`).toBe(200);
    await expect(page.locator('body'), 'precondition: the page follows the scheme asked for').toHaveAttribute('data-md-color-scheme', media === 'dark' ? 'slate' : 'default');
}

/** The same, and waits until all the page's diagrams are drawn. */
async function openDocs(page: Page, baseURL: string | undefined, path: string, media: 'light' | 'dark'): Promise<void> {
    await openPage(page, baseURL, path, media);
    await expect(page.locator('div.mermaid'), `precondition: ${path} has a diagram (an unbuilt site has none)`).not.toHaveCount(0, {timeout: DIAGRAM_TIMEOUT_MS});
    await expect(page.locator('pre.mermaid'), 'every diagram is drawn, none is left as code').toHaveCount(0, {timeout: DIAGRAM_TIMEOUT_MS});
    await expect.poll(() => page.locator('div.mermaid').evaluateAll((hosts) => hosts.filter((host) => !host.shadowRoot?.querySelector('svg')).length), {message: 'every diagram has its drawing', timeout: DIAGRAM_TIMEOUT_MS}).toBe(0);
}

/** Every colour the diagrams paint that is not a role of its kind, with what painted it; `painted` counts the colours read. */
async function strayColours(page: Page, where: Where): Promise<{painted: number; errors: number; stray: string[]}> {
    return page.evaluate(
        ({paint, where}) => {
            const context = document.createElement('canvas').getContext('2d', {willReadFrequently: true})!;
            const read = (colour: string): number[] => {
                context.clearRect(0, 0, 1, 1);
                context.fillStyle = '#000';
                context.fillStyle = colour;
                context.fillRect(0, 0, 1, 1);
                return [...context.getImageData(0, 0, 1, 1).data];
            };
            const probe = document.body.appendChild(document.createElement('i'));
            const allowed: Record<string, number[][]> = {};
            for (const [kind, roles] of Object.entries(paint)) {
                allowed[kind] = roles.map((role) => {
                    if (!getComputedStyle(document.body).getPropertyValue(`--lf-${role}`).trim()) throw new Error(`the page has no role --lf-${role}`);
                    probe.style.color = `var(--lf-${role})`;
                    return read(getComputedStyle(probe).color);
                });
            }
            probe.remove();
            const near = (a: number[], b: number[]) => a[3] === b[3] && [0, 1, 2].every((i) => Math.abs(a[i] - b[i]) <= 2);

            const drawings = where === 'enlarged' ? [...document.querySelectorAll('.dz-stage svg')] : [...document.querySelectorAll('div.mermaid')].map((host) => host.shadowRoot!.querySelector('svg')!);
            const result = {painted: 0, errors: 0, stray: [] as string[]};
            const stray = new Set<string>();
            for (const svg of drawings) {
                if (svg.getAttribute('aria-roledescription') === 'error') result.errors++;
                for (const element of svg.querySelectorAll('*')) {
                    if (element.closest('defs,style') && !element.closest('marker')) continue;
                    const style = getComputedStyle(element);
                    const tag = element.tagName.toLowerCase();
                    if (style.display === 'none' || style.visibility === 'hidden') continue;
                    const judge = (kind: 'fill' | 'stroke' | 'text', value: string) => {
                        if (!value || value === 'none' || value.startsWith('url')) return;
                        const rgba = read(value);
                        if (rgba[3] === 0) return;
                        result.painted++;
                        if (allowed[kind].some((role) => near(role, rgba))) return;
                        stray.add(`${kind} ${value} <${tag} class="${element.getAttribute('class') ?? ''}"> in ${element.parentElement?.getAttribute('class') ?? ''}${element.closest('marker') ? ' (marker)' : ''}`);
                    };
                    const writes = [...element.childNodes].some((node) => node.nodeType === Node.TEXT_NODE && node.textContent!.trim() !== '');
                    if (['rect', 'path', 'polygon', 'circle', 'line', 'ellipse', 'polyline'].includes(tag)) {
                        const box = (element as SVGGraphicsElement).getBBox();
                        if (!box.width && !box.height && !element.closest('marker')) continue;
                        if (parseFloat(style.fillOpacity) > 0 && tag !== 'line') judge('fill', style.fill);
                        if (parseFloat(style.strokeWidth) > 0) judge('stroke', style.stroke);
                    } else if ((tag === 'text' || tag === 'tspan') && writes) {
                        judge('text', style.fill);
                    } else if (['p', 'span', 'div', 'b', 'i', 'small', 'code', 'font'].includes(tag) && writes) {
                        judge('text', style.color);
                        judge('fill', style.backgroundColor);
                    }
                }
            }
            result.stray = [...stray];
            return result;
        },
        {paint: PAINT, where},
    );
}

/** For each kind of box on the page: what its first one of each diagram is painted with, and what its roles resolve to. */
async function boxes(page: Page, where: Where): Promise<{kind: string; painted: string; roles: string; width: string}[]> {
    return page.evaluate(
        ({looks, where}) => {
            const probe = document.body.appendChild(document.createElement('i'));
            const role = (name: string) => {
                probe.style.color = `var(--lf-${name})`;
                return getComputedStyle(probe).color;
            };
            const drawings = where === 'enlarged' ? [...document.querySelectorAll('.dz-stage svg')] : [...document.querySelectorAll('div.mermaid')].map((host) => host.shadowRoot!.querySelector('svg')!);
            const found: {kind: string; painted: string; roles: string; width: string}[] = [];
            for (const svg of drawings) {
                for (const [kind, look] of Object.entries(looks)) {
                    const node = [...svg.querySelectorAll('.node')].find((n) => (kind === 'neutral' ? ![...n.classList].some((c) => c.startsWith('lf-')) : n.classList.contains(kind)));
                    if (!node) continue;
                    const shape = getComputedStyle(node.querySelector('rect, polygon, circle, path')!);
                    const label = getComputedStyle(node.querySelector('.nodeLabel p, .nodeLabel')!);
                    found.push({kind, painted: `${shape.fill} | ${shape.stroke} | ${label.color}`, roles: `${role(look.fill)} | ${role(look.stroke)} | ${role(look.text)}`, width: shape.strokeWidth});
                }
            }
            probe.remove();
            return found;
        },
        {looks: BOXES, where},
    );
}

async function expectNamedBoxes(page: Page, where: Where, kinds: string[]): Promise<void> {
    const found = await boxes(page, where);
    expect([...new Set(found.map((box) => box.kind))].sort(), 'precondition: the diagrams hold these boxes').toEqual([...kinds].sort());
    for (const box of found) {
        expect(box.painted, `fill | border | text of a ${box.kind} box`).toBe(box.roles);
        if (box.kind === 'lf-main') expect(box.width, 'a «lf-main» box has a thick border').toBe('2.5px');
        else expect(box.width, `a ${box.kind} box keeps the thin border`).not.toBe('2.5px');
    }
}

const CORE_KINDS = ['neutral', 'lf-ok', 'lf-no', 'lf-warn', 'lf-main'];

test.describe('Documentation diagrams in the app’s colours (GR-10)', () => {
    for (const media of ['light', 'dark'] as const) {
        for (const {path, names} of PAGES) {
            test(`a. ${media}: only the listed roles are painted on ${path}`, async ({page, baseURL}) => {
                await openDocs(page, baseURL, path, media);
                for (const name of names) {
                    await expect.poll(() => page.locator('div.mermaid').evaluateAll((hosts, name) => hosts.reduce((count, host) => count + host.shadowRoot!.querySelectorAll(`.node.${name}`).length, 0), name), {message: `a box is ${name}`}).toBeGreaterThan(0);
                }
                const read = await strayColours(page, 'page');
                expect(read.painted, 'precondition: colours were read').toBeGreaterThan(0);
                expect(read.errors, 'no diagram is Mermaid’s error drawing').toBe(0);
                expect(read.stray).toEqual([]);
            });
        }

        test(`b. ${media}: each name gives its box its own colours`, async ({page, baseURL}) => {
            await openDocs(page, baseURL, CORE_PATH, media);
            await expectNamedBoxes(page, 'page', CORE_KINDS);
        });
    }

    test('a. the reading sees a colour that is not a role', async ({page, baseURL}) => {
        await openDocs(page, baseURL, CORE_PATH, 'light');
        await page
            .locator('div.mermaid')
            .first()
            .evaluate((host) => host.shadowRoot!.querySelector<SVGElement>('.node rect')!.style.setProperty('fill', 'rgb(255, 0, 255)', 'important'));
        const read = await strayColours(page, 'page');
        expect(read.stray).toEqual([expect.stringContaining('fill rgb(255, 0, 255)')]);
    });

    test('c. the palette toggle recolours the diagram that is there', async ({page, baseURL}) => {
        await openDocs(page, baseURL, CORE_PATH, 'light');
        const light = await boxes(page, 'page');
        await page.locator('div.mermaid').evaluateAll((hosts) => hosts.forEach((host) => host.shadowRoot!.querySelector('svg')!.setAttribute('data-probe', 'drawn-in-light')));

        const toggle = page.locator('form[data-md-component="palette"] label.md-header__button').filter({visible: true});
        await expect(toggle, 'the header offers exactly one palette toggle').toHaveCount(1);
        await toggle.click();
        await expect(page.locator('body')).toHaveAttribute('data-md-color-scheme', 'slate');

        await expect.poll(async () => (await boxes(page, 'page')).map((box) => box.painted), {message: 'the boxes took the dark colours'}).not.toEqual(light.map((box) => box.painted));
        await expectNamedBoxes(page, 'page', CORE_KINDS);
        expect((await strayColours(page, 'page')).stray).toEqual([]);
        expect(await page.locator('div.mermaid').evaluateAll((hosts) => hosts.map((host) => host.shadowRoot!.querySelector('svg')!.getAttribute('data-probe'))), 'the drawing is the same one: recoloured, not drawn again').toEqual(['drawn-in-light', 'drawn-in-light']);
    });

    for (const media of ['light', 'dark'] as const) {
        test(`d. ${media}: the enlarged copy has the colours of the page`, async ({page, baseURL}) => {
            await openDocs(page, baseURL, CORE_PATH, media);
            const host = page.locator('div.mermaid').first();
            await expect(host, 'the diagram is clickable').toHaveAttribute('tabindex', '0');
            await host.click();
            await expect(page.locator('.dz-stage svg')).toBeVisible();

            await expectNamedBoxes(page, 'enlarged', ['neutral', 'lf-ok', 'lf-no', 'lf-warn']);
            const read = await strayColours(page, 'enlarged');
            expect(read.painted, 'precondition: colours were read').toBeGreaterThan(0);
            expect(read.stray).toEqual([]);
        });
    }
});

type Look = {tint: string; border: string; icon: string};
const soft = (role: string): Look => ({tint: `var(--lf-${role}-soft)`, border: `var(--lf-${role}-line)`, icon: `var(--lf-${role})`});
const NOTE = soft('info');
const NEUTRAL: Look = {tint: 'var(--lf-surface-neutral)', border: 'var(--lf-border-raised)', icon: 'var(--lf-text-muted)'};
const ACCENT: Look = {tint: 'var(--lf-selected)', border: 'color-mix(in oklab, var(--lf-focus) 45%, transparent)', icon: 'var(--lf-focus)'};
/** The twelve types of the theme. Any other name, and a `<details>` with none, is a note. */
const LOOKS: Record<string, Look> = {
    note: NOTE,
    abstract: NOTE,
    info: NOTE,
    question: NOTE,
    tip: ACCENT,
    success: soft('success'),
    warning: soft('warning'),
    failure: soft('danger'),
    danger: soft('danger'),
    bug: soft('danger'),
    example: NEUTRAL,
    quote: NEUTRAL,
};

const INVENTED = 'lf-no-such-type';
const CALLOUT_PAGE = `${SITE_ROOT}user/transactions/import/generic-csv/`;
/** Real pages and the types they are expected to hold: several together, folded ones, a name the theme does not know. */
const CALLOUT_PAGES: {path: string; types: string[]}[] = [
    {path: CALLOUT_PAGE, types: ['example', 'info', 'tip', 'warning']},
    {path: `${SITE_ROOT}developer/architecture/patterns/ai_export_snapshot/`, types: ['example', 'important']},
];

/** Every type name the guide's pages write after `!!!` or `???`, so a new one is checked without touching this spec. */
function typesInTheGuide(): string[] {
    const docs = fileURLToPath(new URL('../../../mkdocs_src/docs/', import.meta.url));
    const types = new Set<string>();
    for (const file of readdirSync(docs, {recursive: true, encoding: 'utf8'})) {
        if (!file.endsWith('.md')) continue;
        for (const [, type] of readFileSync(join(docs, file), 'utf8').matchAll(/^[ \t]*(?:!!!|\?\?\?\+?)[ \t]+([A-Za-z][\w-]*)/gm)) types.add(type);
    }
    return [...types];
}

/**
 * Puts on the page, with the markup MkDocs writes, one box and one folding box (open, closed) of each type, a `<details>`
 * with no type (open, closed) and a tip inside a warning.
 */
async function addCallouts(page: Page, types: string[]): Promise<void> {
    await page.locator('article.md-content__inner').evaluate((article, types) => {
        const body = '<p><a href="#lf-callouts">link</a></p>';
        const box = (type: string, inner = '') => `<div class="admonition ${type}" data-type="${type}"><p class="admonition-title">title</p>${body}${inner}</div>`;
        const folding = (type: string, open: string) => `<details${type ? ` class="${type}"` : ''} data-type="${type}"${open}><summary>title</summary>${body}</details>`;
        const sheet = article.appendChild(document.createElement('div'));
        sheet.id = 'lf-callouts';
        sheet.innerHTML = [...types.map((type) => box(type) + folding(type, ' open') + folding(type, '')), folding('', ' open'), folding('', ''), box('warning', box('tip'))].join('');
    }, types);
}

/** What each callout under `selector` paints that is not the role of its type, and the types read. */
async function readCallouts(page: Page, selector: string): Promise<{count: number; types: string[]; stray: string[]}> {
    return page.evaluate(
        ({selector, looks, note}) => {
            const probe = document.body.appendChild(document.createElement('i'));
            const resolve = (value: string) => {
                for (const [, role] of value.matchAll(/var\((--lf-[a-z-]+)\)/g)) {
                    if (!getComputedStyle(document.body).getPropertyValue(role).trim()) throw new Error(`the page has no role ${role}`);
                }
                probe.style.backgroundColor = value;
                return getComputedStyle(probe).backgroundColor;
            };
            const result = {count: 0, types: new Set<string>(), stray: [] as string[]};
            const stray = new Set<string>();
            for (const callout of document.querySelectorAll<HTMLElement>(selector)) {
                const type = callout.dataset.type ?? [...callout.classList].find((name) => !['admonition', 'inline', 'end'].includes(name)) ?? '';
                const look = looks[type] ?? note;
                const head = callout.querySelector(':scope > .admonition-title, :scope > summary')!;
                const folds = callout.tagName === 'DETAILS';
                const box = getComputedStyle(callout);
                const read: [string, string, string][] = [
                    ['tint', getComputedStyle(head).backgroundColor, look.tint],
                    ['top border', box.borderTopColor, look.border],
                    ['left border', box.borderLeftColor, look.border],
                    ['icon', getComputedStyle(head, '::before').backgroundColor, look.icon],
                ];
                if (folds) read.push(['arrow', getComputedStyle(head, '::after').backgroundColor, look.icon]);
                result.count++;
                result.types.add(type);
                for (const [part, painted, role] of read) {
                    if (painted !== resolve(role)) stray.add(`${type || '(no type)'} ${folds ? (callout.hasAttribute('open') ? 'open' : 'closed') : 'box'}: ${part} ${painted}, not ${role}`);
                }
            }
            probe.remove();
            return {count: result.count, types: [...result.types].sort(), stray: [...stray]};
        },
        {selector, looks: LOOKS, note: NOTE},
    );
}

test.describe('Documentation callouts in the app’s colours (GR-11)', () => {
    for (const media of ['light', 'dark'] as const) {
        test(`e. ${media}: every type takes the roles of its meaning, open or closed`, async ({page, baseURL}) => {
            const written = typesInTheGuide();
            expect(written, 'precondition: the names are read from the guide’s pages').toEqual(expect.arrayContaining(['info', 'warning']));
            const types = [...new Set([...Object.keys(LOOKS), ...written, INVENTED])];
            await openPage(page, baseURL, CALLOUT_PAGE, media);
            await addCallouts(page, types);
            const read = await readCallouts(page, '#lf-callouts .admonition, #lf-callouts details');
            expect(read.count, 'precondition: every callout put on the page was read').toBe(types.length * 3 + 4);
            expect(read.stray).toEqual([]);
        });

        for (const {path, types} of CALLOUT_PAGES) {
            test(`f. ${media}: the callouts of ${path} take their roles`, async ({page, baseURL}) => {
                await openPage(page, baseURL, path, media);
                const read = await readCallouts(page, '.md-content .admonition, .md-content details');
                expect(read.types, 'precondition: the page holds these types').toEqual(expect.arrayContaining(types));
                expect(read.stray).toEqual([]);
            });
        }

        test(`g. ${media}: the halo of a focused callout takes its tint`, async ({page, baseURL}) => {
            await openPage(page, baseURL, CALLOUT_PAGE, media);
            const types = [...Object.keys(LOOKS), INVENTED];
            await addCallouts(page, types);
            for (const type of types) {
                const tint = await page.evaluate(
                    (value) => {
                        const probe = document.body.appendChild(document.createElement('i'));
                        probe.style.backgroundColor = value;
                        const colour = getComputedStyle(probe).backgroundColor;
                        probe.remove();
                        return colour;
                    },
                    (LOOKS[type] ?? NOTE).tint,
                );
                for (const [callout, target] of [
                    [`#lf-callouts > div.admonition[data-type="${type}"]`, 'a'],
                    [`#lf-callouts > details[data-type="${type}"]:not([open])`, 'summary'],
                ]) {
                    const box = page.locator(callout).first();
                    await box.locator(target).first().focus();
                    await expect.poll(() => box.evaluate((element) => getComputedStyle(element).boxShadow), {message: `halo of a focused ${type}`}).toContain(tint);
                }
            }
        });
    }
});

/** Answers the three files `home-stats.js` reads, as the day before today would have written them: invented figures. */
async function serveDownloadStats(page: Page): Promise<void> {
    const day = new Date(Date.now() - 86_400_000).toISOString().slice(0, 10);
    const files: Record<string, string> = {
        'totals.csv': `date,total\n${day},100\n`,
        'daily.csv': `date,downloads,complete\n${day},10,yes\n`,
        'by_band.csv': `date,band,released,downloads\n${day},1.0.0,2020-01-01,60\n${day},before 1.0.0,,40\n`,
    };
    await page.route('https://raw.githubusercontent.com/**', (route) => route.fulfill({contentType: 'text/plain', headers: {'access-control-allow-origin': '*'}, body: files[route.request().url().split('/').pop()!] ?? ''}));
}

test.describe('The download box of the guide’s home page (GR-10)', () => {
    for (const media of ['light', 'dark'] as const) {
        test(`h. ${media}: the version dates are not faded`, async ({page, baseURL}) => {
            await openPage(page, baseURL, SITE_ROOT, media, () => serveDownloadStats(page));
            await page.locator('.lf-quick-install-update').scrollIntoViewIfNeeded();
            const date = page.locator('.lf-quick-install-update .lf-dl-versions__name small');
            await expect(date, 'precondition: the script drew the one dated version').toHaveCount(1);
            const opacity = () =>
                date.evaluate((element) => {
                    let effective = 1;
                    for (let node: Element | null = element; node; node = node.parentElement) effective *= Number(getComputedStyle(node).opacity);
                    return effective;
                });
            // the strip fades in: what counts is where it ends up
            await expect.poll(opacity, {message: 'the date is drawn at full opacity'}).toBe(1);
        });
    }
});
