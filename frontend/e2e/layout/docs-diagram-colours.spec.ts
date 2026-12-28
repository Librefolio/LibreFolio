/**
 * Documentation diagrams wear the app's colours — GR-10.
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
 * Selectors: `div.mermaid`, `.node.lf-*`, `.dz-stage`, and the SVG Mermaid draws — the contract under test, not styling.
 * The shadow roots of the diagrams are open because `diagram-zoom.js` opens them. No text is asserted. Waiting: on
 * conditions only. Public and read-only: no sign-in, nothing written.
 *
 * Needs: the docs site built from these sources (`./dev.py mkdocs build`).
 */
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

/** Opens a documentation page in a scheme, every other origin refused, and waits until all its diagrams are drawn. */
async function openDocs(page: Page, baseURL: string | undefined, path: string, media: 'light' | 'dark'): Promise<void> {
    if (!baseURL) throw new Error('This spec needs the runner-provided baseURL');
    const origin = new URL(baseURL).origin;
    await page.route(
        (url) => (url.protocol === 'http:' || url.protocol === 'https:') && url.origin !== origin,
        (route) => route.abort('blockedbyclient'),
    );
    await page.emulateMedia({colorScheme: media});
    const response = await page.goto(path, {timeout: PAGE_TIMEOUT_MS});
    expect(response?.status(), `precondition: the lane serves ${path}`).toBe(200);
    await expect(page.locator('body'), 'precondition: the page follows the scheme asked for').toHaveAttribute('data-md-color-scheme', media === 'dark' ? 'slate' : 'default');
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
