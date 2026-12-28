/**
 * @vitest-environment node
 *
 * buttonClasses — the recipe of the standard button (project 85, BTN-0 and BTN-2·0): one string of classes, colour
 * roles only.
 *
 * - Every combination of variant, size, shape, pressed, tone, tint and segment returns role utilities only: no palette
 *   class (`text-gray-500`, `bg-white`), no `dark:` (a role changes value under `html.dark` by itself), no arbitrary
 *   colour; one element never carries two plain colour utilities of one property (they would fight, the winner decided
 *   by the stylesheet's order); every hover is guarded (`not-disabled:not-aria-disabled:hover:`), so a button off or
 *   busy never lights up. A chip without a tone throws.
 * - The options of BTN-2·0 (C1–C11): `tone` (ghost, chip, pressed), `tint` wins over every other colour, `segment`
 *   (a filled toggle, alone or `joined` in a ButtonGroup), `compact`, the bar variants (the green sidebar's focus), `truncate`, `pill`, `dense`, the size `xs`.
 * - A toggle (`pressed`) replaces the variant's colours; a link has no padding and the small radius.
 * - `WORD_HIDDEN_BELOW` holds whole Tailwind classes written as literals in the source.
 *
 * The palette and role patterns come from the colour gates' own scanner (`scripts/theme/theme-roles.mjs`), and the
 * state colours from `lib/theme/toneClasses.ts`, so this file, the gates and the tone table agree.
 */
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {describe, expect, it} from 'vitest';
import {ARBITRARY_VALUE_RE, LEGACY_CLASS_RE, ROLE_CLASS_RE} from '../../../../../scripts/theme/theme-roles.mjs';
import {BUTTON_TONES, STATUS_TONES} from '$lib/theme/toneClasses';
import {buttonClasses, ICON_PX, WORD_HIDDEN_BELOW, type ButtonClassOptions, type ButtonSize, type ButtonTone, type ButtonVariant} from './buttonClasses';

const VARIANTS: ButtonVariant[] = ['primary', 'secondary', 'ghost', 'ghost-strong', 'danger', 'danger-solid', 'warning', 'ai', 'link', 'link-muted', 'chip', 'bar-ghost', 'bar-solid', 'bar-link'];
const SIZES: ButtonSize[] = ['xs', 'sm', 'md', 'lg'];
const SHAPES = ['default', 'icon'] as const;
const PRESSED = [undefined, true, false] as const;
const TONES: ButtonTone[] = ['success', 'warning', 'danger', 'info'];
const GUARD = 'not-disabled:not-aria-disabled:hover:';

const tokens = (classes: string) => classes.split(/\s+/).filter(Boolean);
/** The colour utilities of a class string, as the colour gates read them (the patterns carry the `g` flag: `match`). */
const roleUtilities = (classes: string): string[] => [...(classes.match(ROLE_CLASS_RE) ?? [])];
/** A utility without variants (`bg-lf-card`, not `hover:bg-lf-hover`). */
const plain = (token: string) => !token.includes(':');
/** The arbitrary values that are colours (`bg-[#123]`): a size such as `text-[11px]` is not one. */
const arbitraryColours = (classes: string): string[] => [...classes.matchAll(ARBITRARY_VALUE_RE)].filter((m) => /#|rgba?\(|hsla?\(|oklch|oklab|color-mix|var\(--(?!lf-)/.test(m[1])).map((m) => m[0]);

/** Whether this combination must throw: a chip whose colour is its own (no pressed, tint or segment) and has no tone. */
const throwsWithoutTone = (o: ButtonClassOptions) => o.variant === 'chip' && !o.tone && o.pressed === undefined && !o.tint && !o.segment;

function* combinations(): Generator<ButtonClassOptions> {
    for (const variant of VARIANTS)
        for (const size of SIZES)
            for (const shape of SHAPES)
                for (const pressed of PRESSED) for (const tone of [undefined, ...TONES]) for (const tint of [undefined, 'warning'] as const) for (const segment of [false, true]) for (const dashed of [false, true]) yield {variant, size, shape, pressed, tone, tint, segment, dashed};
}

/** Every rule a combination must keep; the broken ones, described, for a red that says which. */
function brokenRules(options: ButtonClassOptions): string[] {
    const classes = buttonClasses(options);
    const all = tokens(classes);
    const broken: string[] = [];
    if (classes.match(LEGACY_CLASS_RE)) broken.push(`palette ${classes.match(LEGACY_CLASS_RE)!.join(' ')}`);
    if (all.some((t) => t.startsWith('dark:') || t.includes(':dark:'))) broken.push('dark:');
    if (arbitraryColours(classes).length > 0) broken.push(`arbitrary colour ${arbitraryColours(classes).join(' ')}`);
    if (roleUtilities(classes).length === 0) broken.push('no role');
    for (const property of ['bg-lf-', 'text-lf-', 'border-lf-']) {
        const hits = all.filter(plain).filter((t) => t.startsWith(property));
        if (hits.length > 1) broken.push(`two ${property}*: ${hits.join(' ')}`);
    }
    const unguarded = all.filter((t) => t.includes('hover:') && !t.startsWith(GUARD));
    if (unguarded.length > 0) broken.push(`unguarded hover ${unguarded.join(' ')}`);
    if (all.some((t) => t.startsWith('enabled:'))) broken.push('enabled: (never matches an <a>)');
    return broken;
}

describe('buttonClasses — colour roles only, in every combination', () => {
    it('barrier: the patterns see what they must', () => {
        expect(roleUtilities(buttonClasses()).length).toBeGreaterThan(1);
        expect('text-gray-500 bg-white'.match(LEGACY_CLASS_RE), 'the palette pattern must see a palette class').toHaveLength(2);
        expect(arbitraryColours('bg-[#123456] text-[11px]'), 'a colour is an arbitrary colour, a size is not').toEqual(['bg-[#123456]']);
    });

    it('no palette, no dark:, no arbitrary colour, one plain utility per colour property, every hover guarded', () => {
        const failures: string[] = [];
        let checked = 0;
        for (const options of combinations()) {
            if (throwsWithoutTone(options)) continue;
            const broken = brokenRules(options);
            checked += 1;
            if (broken.length > 0) failures.push(`${JSON.stringify(options)}: ${broken.join('; ')}`);
        }
        expect(checked, 'the matrix ran').toBeGreaterThan(4000);
        expect(failures.slice(0, 20), `${failures.length} combinations break a rule`).toEqual([]);
    });

    it.each([
        {pill: true},
        {truncate: true},
        {dense: true},
        {inline: true},
        {pill: true, truncate: true, dense: true},
        {inline: true, truncate: true},
        {compact: true},
        {segment: true},
        {segment: true, joined: true},
        {segment: true, joined: true, compact: true, pill: true},
        {tint: 'current'},
    ] as const)('the shape options keep the rules: %o', (shapeOptions) => {
        for (const variant of VARIANTS) {
            const options = {variant, tone: variant === 'chip' ? ('info' as const) : undefined, ...shapeOptions};
            expect(brokenRules(options), variant).toEqual([]);
        }
    });
});

describe('buttonClasses — tone, chip and tint (C4, C5)', () => {
    it('a chip without a tone throws', () => {
        expect(() => buttonClasses({variant: 'chip'})).toThrow(/tone/);
    });

    it.each(TONES)('chip + %s: a border and the banner chip’s literals', (tone) => {
        const classes = tokens(buttonClasses({variant: 'chip', tone}));
        expect(classes).toContain('border');
        for (const literal of tokens(`${STATUS_TONES.bannerChip[tone].base} ${STATUS_TONES.bannerChip[tone].hover}`)) expect(classes).toContain(literal);
    });

    it.each(TONES)('ghost + %s is BUTTON_TONES.ghost', (tone) => {
        const classes = tokens(buttonClasses({variant: 'ghost', tone}));
        for (const literal of tokens(BUTTON_TONES.ghost[tone])) expect(classes).toContain(literal);
        expect(classes, 'the plain ghost colours are replaced').not.toContain('text-lf-muted');
    });

    it('variant danger is ghost + tone danger', () => {
        expect(buttonClasses({variant: 'danger'})).toBe(buttonClasses({variant: 'ghost', tone: 'danger'}));
    });

    it.each(TONES)('pressed + %s fills with the state; pressed with no tone is the checked control', (tone) => {
        const classes = tokens(buttonClasses({pressed: true, tone}));
        for (const literal of tokens(BUTTON_TONES.pressed[tone])) expect(classes).toContain(literal);
        expect(tokens(buttonClasses({pressed: true}))).toContain('bg-lf-checked');
    });

    it.each(TONES)('tint %s wins over the variant, pressed and segment', (tint) => {
        const expected = tokens(BUTTON_TONES.tint[tint]);
        for (const options of [{variant: 'primary' as const}, {variant: 'chip' as const, tone: 'info' as const}, {pressed: true}, {pressed: false}, {segment: true, pressed: true}, {variant: 'ghost' as const, tone: 'danger' as const}]) {
            const classes = tokens(buttonClasses({...options, tint}));
            for (const literal of expected) expect(classes, JSON.stringify(options)).toContain(literal);
            const colourRoles = roleUtilities(classes.join(' ')).filter((t) => !t.includes('outline-lf-'));
            expect(
                colourRoles.every((t) => expected.includes(t)),
                `${JSON.stringify(options)}: only the tint's colours, got ${colourRoles.join(' ')}`,
            ).toBe(true);
        }
    });
});

describe('buttonClasses — segment, bar, shape options (C1, C2, C3, C7, C9)', () => {
    it('a segment alone (C16): a filled toggle, rounded-lg (rounded-full with pill), no border, the focus inside, no lf-btn-segment', () => {
        for (const pressed of [true, false, undefined]) {
            const classes = tokens(buttonClasses({segment: true, pressed}));
            expect(classes).toEqual(expect.arrayContaining(['rounded-lg', 'focus-visible:-outline-offset-2', 'lf-btn-inset']));
            for (const absent of ['border', 'rounded-none', 'lf-btn-segment', 'focus-visible:outline-offset-2']) expect(classes, absent).not.toContain(absent);
            const pill = tokens(buttonClasses({segment: true, pressed, pill: true}));
            expect(pill).toContain('rounded-full');
            expect(pill).not.toContain('rounded-lg');
        }
    });

    it('a joined segment (inside a ButtonGroup): rounded-none and lf-btn-segment, whatever the pill; joined without segment changes nothing', () => {
        for (const pressed of [true, false, undefined]) {
            for (const pill of [true, false]) {
                const classes = tokens(buttonClasses({segment: true, joined: true, pressed, pill}));
                expect(classes).toEqual(expect.arrayContaining(['rounded-none', 'lf-btn-segment', 'focus-visible:-outline-offset-2', 'lf-btn-inset']));
                for (const absent of ['border', 'rounded-lg', 'rounded-full', 'focus-visible:outline-offset-2']) expect(classes, absent).not.toContain(absent);
            }
        }
        expect(buttonClasses({joined: true})).toBe(buttonClasses());
    });

    it.each(TONES)('a pressed segment with tone %s is filled with the state, with no border; at rest the tone changes nothing', (tone) => {
        const classes = tokens(buttonClasses({segment: true, pressed: true, tone}));
        for (const literal of tokens(BUTTON_TONES.segmentPressed[tone])) expect(classes).toContain(literal);
        expect(
            tokens(BUTTON_TONES.segmentPressed[tone]).filter((t) => t.startsWith('border')),
            'the tone table draws no border',
        ).toEqual([]);
        expect(classes.filter((t) => t === 'border' || t.startsWith('border-'))).toEqual([]);
        expect(classes, 'the checked fill is replaced').not.toContain('bg-lf-checked');
        expect(buttonClasses({segment: true, pressed: false, tone})).toBe(buttonClasses({segment: true, pressed: false}));
    });

    it('a lone segment’s colours on and off are the presets’', () => {
        expect(tokens(buttonClasses({segment: true, pressed: true}))).toEqual(expect.arrayContaining(['bg-lf-checked', 'text-lf-on-checked']));
        expect(tokens(buttonClasses({segment: true, pressed: false}))).toEqual(expect.arrayContaining(['bg-lf-panel', 'text-lf-secondary', `${GUARD}bg-lf-panel-hover`]));
    });

    it('a segment joined in a group is on the card and muted at rest, like the groups it replaces (C18); pressed it is the same', () => {
        const off = tokens(buttonClasses({segment: true, joined: true, pressed: false}));
        expect(off).toEqual(expect.arrayContaining(['bg-lf-card', 'text-lf-muted', `${GUARD}bg-lf-hover`]));
        for (const absent of ['bg-lf-panel', 'text-lf-secondary']) expect(off, absent).not.toContain(absent);
        expect(tokens(buttonClasses({segment: true, joined: true, pressed: true}))).toEqual(expect.arrayContaining(['bg-lf-checked', 'text-lf-on-checked']));
    });

    it.each(['bar-ghost', 'bar-solid', 'bar-link'] as const)('%s carries the bar’s focus (outline-lf-bar-focus, inside) and lf-btn-bar', (variant) => {
        const classes = tokens(buttonClasses({variant}));
        expect(classes).toEqual(expect.arrayContaining(['lf-btn-bar', 'lf-btn-inset', 'focus-visible:outline-lf-bar-focus', 'focus-visible:-outline-offset-2']));
        expect(classes).not.toContain('focus-visible:outline-lf-focus');
    });

    it('a page button carries the page’s focus, outside', () => {
        const classes = tokens(buttonClasses());
        expect(classes).toEqual(expect.arrayContaining(['focus-visible:outline-lf-focus', 'focus-visible:outline-offset-2']));
        expect(classes).not.toContain('lf-btn-bar');
    });

    it('tint current (C15): the text’s own colour at 70 %, whole on a guarded hover; no fill', () => {
        for (const options of [{}, {variant: 'primary' as const}, {pressed: true}, {segment: true, pressed: true}]) {
            const classes = tokens(buttonClasses({...options, tint: 'current'}));
            expect(classes, JSON.stringify(options)).toEqual(expect.arrayContaining(['text-current', 'opacity-70', `${GUARD}opacity-100`]));
            expect(
                classes.filter((t) => /(^|:)bg-/.test(t)),
                `${JSON.stringify(options)}: no fill`,
            ).toEqual([]);
        }
    });

    it('compact (C16): sm → py-1 and md → py-1.5, the rest of the recipe unchanged; xs, lg and icons unchanged', () => {
        const swap = (classes: string, from: string, to: string) => tokens(classes).map((t) => (t === from ? to : t));
        expect(tokens(buttonClasses({size: 'sm'})), 'premise').toContain('py-1.5');
        expect(tokens(buttonClasses({size: 'md'})), 'premise').toContain('py-2');
        expect(tokens(buttonClasses({size: 'sm', compact: true}))).toEqual(swap(buttonClasses({size: 'sm'}), 'py-1.5', 'py-1'));
        expect(tokens(buttonClasses({size: 'md', compact: true}))).toEqual(swap(buttonClasses({size: 'md'}), 'py-2', 'py-1.5'));
        for (const size of ['xs', 'lg'] as const) expect(buttonClasses({size, compact: true}), size).toBe(buttonClasses({size}));
        for (const size of SIZES) expect(buttonClasses({size, shape: 'icon', compact: true}), `icon ${size}`).toBe(buttonClasses({size, shape: 'icon'}));
    });

    it('wrap (C17): the word may break — no shrink-0 and no min-w-0, 14 px lines on xs only, nowrap again without it', () => {
        for (const size of SIZES) {
            const classes = tokens(buttonClasses({size, wrap: true}));
            expect(classes, size).toContain('whitespace-normal');
            expect(classes, size).not.toContain('whitespace-nowrap');
            expect(classes, size).not.toContain('shrink-0');
            expect(classes, size).not.toContain('min-w-0');
            // Two lines of `xs` fit a 32 px row with the padding: 2 × 14 + 2 × 2 (C17). The other sizes keep their leading.
            expect(classes.includes('leading-3.5'), size).toBe(size === 'xs');
        }
        const oneLine = tokens(buttonClasses({size: 'xs'}));
        expect(oneLine).toContain('whitespace-nowrap');
        expect(oneLine).toContain('shrink-0');
        expect(oneLine).not.toContain('leading-3.5');
        // Never two whitespace utilities on one element.
        for (const options of [{}, {wrap: true}, {truncate: true}]) {
            expect(
                tokens(buttonClasses(options)).filter((t) => t.startsWith('whitespace-')),
                JSON.stringify(options),
            ).toHaveLength(1);
        }
    });

    it('truncate: min-w-0 and no shrink-0; without it, shrink-0', () => {
        expect(tokens(buttonClasses({truncate: true}))).toContain('min-w-0');
        expect(tokens(buttonClasses({truncate: true}))).not.toContain('shrink-0');
        expect(tokens(buttonClasses())).toContain('shrink-0');
        expect(tokens(buttonClasses())).not.toContain('min-w-0');
    });

    it('inline (C12): a hair of padding, the small radius, the 24 px target, and the line’s own text size', () => {
        for (const size of SIZES) {
            for (const shape of SHAPES) {
                const classes = tokens(buttonClasses({variant: 'link-muted', size, shape, inline: true}));
                expect(classes).toEqual(expect.arrayContaining(['gap-1', 'p-0.5', 'rounded', 'lf-btn-dense']));
                expect(
                    classes.filter((t) => /^text-(xs|sm|base|lg|\[)/.test(t)),
                    `${size} ${shape}: no text size of its own`,
                ).toEqual([]);
                expect(
                    classes.filter((t) => /^p[xytrbl]?-/.test(t)),
                    'only the hair of padding',
                ).toEqual(['p-0.5']);
                expect(classes).not.toContain('rounded-lg');
            }
        }
    });

    it('link-muted (C12): muted at rest, the link’s colour on a guarded hover', () => {
        const classes = tokens(buttonClasses({variant: 'link-muted'}));
        expect(classes).toContain('text-lf-muted');
        expect(classes).toContain(`${GUARD}text-lf-link`);
        expect(classes.filter((t) => t.startsWith('text-lf-') && !t.includes(':'))).toEqual(['text-lf-muted']);
    });

    it('ghost-strong (C13): the secondary text of the header and of every ghost that is secondary today, no fill', () => {
        const classes = tokens(buttonClasses({variant: 'ghost-strong'}));
        expect(classes.filter((t) => t.startsWith('text-lf-') && !t.includes(':'))).toEqual(['text-lf-secondary']);
        expect(classes).toContain(`${GUARD}bg-lf-hover`);
        expect(classes).toContain(`${GUARD}text-lf-primary`);
        expect(classes.filter((t) => (t.startsWith('bg-') || t.startsWith('border')) && !t.includes(':'))).toEqual([]);
        // The control: plain ghost stays muted.
        expect(tokens(buttonClasses({variant: 'ghost'})).filter((t) => t.startsWith('text-lf-') && !t.includes(':'))).toEqual(['text-lf-muted']);
    });

    it('ai (Q11): the AI accent’s fill and its text; the hover, the same fill a little lighter, only on a live button', () => {
        const classes = tokens(buttonClasses({variant: 'ai'}));
        expect(classes.filter((t) => t.startsWith('bg-lf-') && !t.includes(':'))).toEqual(['bg-lf-ai']);
        expect(classes.filter((t) => t.startsWith('text-lf-') && !t.includes(':'))).toEqual(['text-lf-on-ai']);
        // Every hover of the variant is guarded: an `ai` button off or busy (AI Export's prepare, while preparing) never lights up.
        expect(classes.filter((t) => t.includes('hover:'))).toEqual([`${GUARD}bg-lf-ai/90`]);
    });

    it('an icon button keeps a gap between its icon and a badge or a chevron', () => {
        for (const size of SIZES)
            expect(
                tokens(buttonClasses({size, shape: 'icon'})).some((t) => t.startsWith('gap-')),
                size,
            ).toBe(true);
    });

    it('pill → rounded-full; dense → lf-btn-dense; xs → text-[11px] and a 12 px icon', () => {
        expect(tokens(buttonClasses({pill: true}))).toContain('rounded-full');
        expect(tokens(buttonClasses({pill: true}))).not.toContain('rounded-lg');
        expect(tokens(buttonClasses({dense: true}))).toContain('lf-btn-dense');
        expect(tokens(buttonClasses())).not.toContain('lf-btn-dense');
        expect(tokens(buttonClasses({size: 'xs'}))).toContain('text-[11px]');
        expect(tokens(buttonClasses({size: 'xs', shape: 'icon'}))).toContain('p-1');
        expect(ICON_PX.xs).toBe(12);
    });
});

describe('buttonClasses — dashed (C14): the edge of a row that adds or shows more', () => {
    it('border-dashed only on secondary and chip, never with tint, segment or pressed', () => {
        const failures: string[] = [];
        for (const options of combinations()) {
            if (throwsWithoutTone(options) || !options.dashed) continue;
            const has = tokens(buttonClasses(options)).includes('border-dashed');
            const wanted = (options.variant === 'secondary' || options.variant === 'chip') && !options.tint && !options.segment && options.pressed === undefined;
            if (has !== wanted) failures.push(`${JSON.stringify(options)}: border-dashed ${has}, wanted ${wanted}`);
        }
        expect(failures.slice(0, 10), `${failures.length} combinations`).toEqual([]);
    });

    it('without dashed nothing is dashed; with it, secondary keeps its border and only changes its style', () => {
        for (const variant of VARIANTS) {
            const plain = buttonClasses({variant, tone: variant === 'chip' ? 'info' : undefined});
            expect(tokens(plain), variant).not.toContain('border-dashed');
        }
        const dashed = tokens(buttonClasses({variant: 'secondary', dashed: true}));
        expect(dashed).toEqual(expect.arrayContaining(['border', 'border-lf-input', 'border-dashed']));
        expect(buttonClasses({variant: 'primary', dashed: true}), 'a variant with no edge: unchanged').toBe(buttonClasses({variant: 'primary'}));
    });
});

describe('buttonClasses — a toggle replaces the variant colours', () => {
    const PLAIN_VARIANTS: ButtonVariant[] = ['primary', 'secondary', 'ghost', 'ghost-strong', 'danger', 'danger-solid', 'warning', 'ai', 'link', 'link-muted'];

    it.each(PLAIN_VARIANTS)('%s: pressed true and false carry the toggle colours, not the variant ones', (variant) => {
        const own = roleUtilities(buttonClasses({variant})).filter(plain);
        const on = buttonClasses({variant, pressed: true});
        const off = buttonClasses({variant, pressed: false});
        // Every page variant carries the same toggle, whatever its own colours: the variant does not leak through.
        expect(on).toBe(buttonClasses({variant: 'secondary', pressed: true}));
        expect(off).toBe(buttonClasses({variant: 'secondary', pressed: false}));
        expect(on, 'on and off are drawn differently').not.toBe(off);
        // The variant's own colours are gone, unless the toggle happens to share them (the secondary's card).
        const shared = new Set(roleUtilities(on).concat(roleUtilities(off)));
        for (const token of own.filter((t) => !shared.has(t))) {
            expect(tokens(on)).not.toContain(token);
            expect(tokens(off)).not.toContain(token);
        }
    });
});

describe('buttonClasses — sizes', () => {
    const padding = (classes: string) => tokens(classes).filter((token) => /^p[xytrbl]?-/.test(token));

    it.each(SIZES)('a link of size %s has no padding and the small radius; the others have padding', (size) => {
        for (const variant of ['link', 'bar-link'] as const) {
            expect(padding(buttonClasses({variant, size})), variant).toEqual([]);
            expect(tokens(buttonClasses({variant, size}))).toContain('rounded');
            expect(tokens(buttonClasses({variant, size}))).not.toContain('rounded-lg');
        }
        expect(padding(buttonClasses({variant: 'primary', size})).length).toBeGreaterThan(0);
        expect(padding(buttonClasses({variant: 'ghost', size, shape: 'icon'})).length).toBeGreaterThan(0);
        expect(tokens(buttonClasses({variant: 'primary', size}))).toContain('rounded-lg');
    });

    it('an icon button is square: one padding for both axes', () => {
        for (const size of SIZES) expect(padding(buttonClasses({size, shape: 'icon'})).every((token) => token.startsWith('p-'))).toBe(true);
    });
});

describe('WORD_HIDDEN_BELOW — literal Tailwind classes', () => {
    const source = readFileSync(fileURLToPath(new URL('./buttonClasses.ts', import.meta.url)), 'utf8');

    it.each(Object.entries(WORD_HIDDEN_BELOW))('%s → %s is a whole class written in the source', (threshold, cls) => {
        // `sm` → `max-sm:hidden`, `@2xl` → `@max-2xl:hidden`: Tailwind's own variant names, nothing assembled.
        const expected = threshold.startsWith('@') ? `@max-${threshold.slice(1)}:hidden` : `max-${threshold}:hidden`;
        expect(cls).toBe(expected);
        expect(source.includes(`'${cls}'`), `«${cls}» must appear quoted whole in buttonClasses.ts, or Tailwind never generates it`).toBe(true);
    });
});

/** 85: `spread` — a button as wide as its row, its word to the left (the ▾ then sits at the right edge). */
describe('buttonClasses — spread', () => {
    const tokens = (options: ButtonClassOptions = {}) => buttonClasses(options).split(/\s+/);

    it('off: centred, never justify-start', () => {
        expect(tokens()).toContain('justify-center');
        expect(tokens()).not.toContain('justify-start');
    });

    it('on: justify-start and text-left, never justify-center', () => {
        const spread = tokens({spread: true});
        expect(spread).toContain('justify-start');
        expect(spread).toContain('text-left');
        expect(spread).not.toContain('justify-center');
    });

    it('with truncate: both kept', () => {
        const both = tokens({spread: true, truncate: true});
        expect(both).toContain('justify-start');
        expect(both).not.toContain('justify-center');
        expect(buttonClasses({spread: true, truncate: true})).toBe(buttonClasses({truncate: true}).replace('justify-center', 'justify-start text-left'));
    });
});

/**
 * BTN-COL of project 67 (the developer, 09/12/2026): two looks the standard lacked, on existing roles only.
 * - `outline`: a toggle drawn by its edge, the legend of «Positions return» as it was before BTN-R (on: the card, the
 *   field's edge, the primary text; off: the panel, the subtle edge, the muted text). The data's colour is the swatch.
 * - `tone="ai"`: a pressed segment on the card in the AI accent, the AI panel's choices as they were before BTN-R.
 */
describe('buttonClasses — outline toggle and the AI segment (BTN-COL)', () => {
    it('outline on: the card, the field’s edge, the primary text; off: the panel, the subtle edge, the muted text, a guarded hover', () => {
        const on = tokens(buttonClasses({pressed: true, outline: true}));
        const off = tokens(buttonClasses({pressed: false, outline: true}));
        expect(on).toEqual(expect.arrayContaining(['border', 'border-lf-input', 'bg-lf-card', 'text-lf-primary']));
        expect(off).toEqual(expect.arrayContaining(['border', 'border-lf-subtle', 'bg-lf-panel', 'text-lf-muted', `${GUARD}bg-lf-panel-hover`, `${GUARD}text-lf-secondary`]));
        for (const checked of ['bg-lf-checked', 'border-lf-checked', 'text-lf-on-checked']) expect(on, `no checked fill: ${checked}`).not.toContain(checked);
    });

    it('outline keeps the rules on every variant, size, shape and the shape options, on and off', () => {
        const failures: string[] = [];
        for (const variant of VARIANTS.filter((v) => v !== 'chip'))
            for (const size of SIZES)
                for (const shape of SHAPES)
                    for (const pressed of [true, false])
                        for (const extra of [{}, {pill: true}, {compact: true}, {truncate: true}, {dense: true}, {dashed: true}]) {
                            const options = {variant, size, shape, pressed, outline: true, ...extra};
                            const broken = brokenRules(options);
                            if (broken.length > 0) failures.push(`${JSON.stringify(options)}: ${broken.join('; ')}`);
                            // The bar variants keep their own focus (the green sidebar's); the colours are the toggle's on every variant.
                            if (!variant.startsWith('bar-')) expect(buttonClasses(options), 'the variant does not leak through').toBe(buttonClasses({...options, variant: 'secondary'}));
                        }
        expect(failures.slice(0, 20), `${failures.length} combinations break a rule`).toEqual([]);
    });

    it('outline changes nothing without pressed; with a segment or a tone it throws; a tint still wins', () => {
        for (const variant of VARIANTS.filter((v) => v !== 'chip')) expect(buttonClasses({variant, outline: true})).toBe(buttonClasses({variant}));
        expect(() => buttonClasses({pressed: true, outline: true, segment: true})).toThrow(/outline/);
        for (const tone of [...TONES, 'ai'] as const) expect(() => buttonClasses({pressed: true, outline: true, tone}), tone).toThrow(/outline/);
        expect(buttonClasses({pressed: true, outline: true, tint: 'warning'})).toBe(buttonClasses({pressed: true, tint: 'warning'}));
    });

    it('tone ai on a pressed segment: the card, the AI accent, the card’s shadow; no checked fill and no border', () => {
        const on = tokens(buttonClasses({segment: true, pressed: true, tone: 'ai'}));
        expect(on).toEqual(expect.arrayContaining(['bg-lf-card', 'text-lf-ai', 'shadow-sm', 'shadow-lf-shadow-card']));
        for (const literal of tokens(BUTTON_TONES.segmentPressed.ai)) expect(on).toContain(literal);
        for (const absent of ['bg-lf-checked', 'text-lf-on-checked']) expect(on, absent).not.toContain(absent);
        expect(on.filter((t) => t === 'border' || t.startsWith('border-'))).toEqual([]);
        expect(buttonClasses({segment: true, pressed: false, tone: 'ai'}), 'at rest the tone changes nothing').toBe(buttonClasses({segment: true, pressed: false}));
        expect(buttonClasses({segment: true, joined: true, pressed: false, tone: 'ai'})).toBe(buttonClasses({segment: true, joined: true, pressed: false}));
    });

    it('tone ai keeps the rules on every size, shape and segment option', () => {
        const failures: string[] = [];
        for (const size of SIZES)
            for (const shape of SHAPES)
                for (const pressed of [true, false])
                    for (const extra of [{}, {joined: true}, {compact: true}, {pill: true}, {truncate: true}]) {
                        const options = {size, shape, pressed, segment: true, tone: 'ai' as const, ...extra};
                        const broken = brokenRules(options);
                        if (broken.length > 0) failures.push(`${JSON.stringify(options)}: ${broken.join('; ')}`);
                    }
        expect(failures).toEqual([]);
    });

    it('tone ai anywhere but a segment throws', () => {
        for (const variant of VARIANTS) for (const pressed of PRESSED) expect(() => buttonClasses({variant, pressed, tone: 'ai'}), `${variant} ${String(pressed)}`).toThrow(/segment/);
    });
});
