/**
 * Gate: a text drawn on a chart names its colour and its font, and a legend names the colours ECharts would choose for it.
 *
 * ## What it protects
 *
 * On a phone, the names and the pills of «Your positions» were black in both themes (29/12/2026): a custom series' text takes
 * its colour from `fill`, and the code gave it ECharts' `color`, which the drawing library ignores without a word. The same
 * library knows nothing of the charts' font, and ECharts gives a legend's arrows and page counter colours of its own,
 * the same in both themes: on the dark card the arrow that goes nowhere was brighter than the one to press.
 *
 * ## The rules
 *
 * - **R1, one door.** A drawn text is `drawnText({text, fill, …})` of `$lib/components/charts/drawnText`: its type asks for the
 *   `fill`, it adds the charts' font, and it turns the `color` of a rich style into `fill`. A `{type: 'text', style: …}` written
 *   by hand anywhere else fails.
 * - **R2, the charts' font.** A canvas font written out (`600 11px …`, a `fontFamily`) in a file that draws a chart ends in
 *   `CHART_FONT_FAMILY`, never in a family of its own.
 * - **R3, a legend.** A `legend: {…}`, or any `{type: 'scroll', …}`, spreads `legendColours(…)` of
 *   `$lib/components/charts/legendColours`; `{show: false}` draws nothing and is exempt.
 * - **R4, ECharts' own labels.** An `axisLabel`, a `nameTextStyle`, a `pageTextStyle`, a `textStyle` or an `upperLabel` that is
 *   shown names its `color`, or spreads an object that may hold it.
 * - **R5, an axis pointer** of a tooltip names the colour of what it draws: `lineStyle`, `shadowStyle` or, for a cross,
 *   `crossStyle` and the `label` at its ends.
 *
 * ## What it cannot see
 *
 * It reads the shape of the source, not what a chart paints: a colour that is named but wrong, an option assembled key by key, a
 * text style built in a variable and handed over. What is painted is read in `performanceChartMobileText.test.ts` and
 * `legendColours.test.ts`, on the real ECharts. A new way of drawing a text joins the rules in the change that brings it in.
 *
 * Registered in `front_utility_unit` (`scripts/test_runner/_frontend_utility.py`, action `core-unit`).
 */
import {readdirSync, readFileSync} from 'node:fs';
import {dirname, join, relative, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import ts from 'typescript';
import {describe, expect, it} from 'vitest';

const FRONTEND = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const DOOR = 'src/lib/components/charts/drawnText.ts';
const LEGEND = 'src/lib/components/charts/legendColours.ts';
const FONT = 'src/lib/components/charts/chartFont.ts';

/** A file that draws a chart: it imports ECharts, or a module of the charts' folder, or lives in it. */
const DRAWS_A_CHART = /from '(echarts|\$lib\/components\/charts\/[^']+)'|import\('echarts/;

function sources(dir = join(FRONTEND, 'src'), found: string[] = []): string[] {
    for (const entry of readdirSync(dir, {withFileTypes: true})) {
        const full = join(dir, entry.name);
        const path = relative(FRONTEND, full).replaceAll('\\', '/');
        if (entry.isDirectory()) {
            if (!/^(__tests__|__mocks__|node_modules)$/.test(entry.name)) sources(full, found);
        } else if (/\.(ts|svelte)$/.test(path) && !/\.(test|spec|d|generated)\.ts$/.test(path) && !/\/api\/generated[^/]*\.ts$/.test(path)) found.push(path);
    }
    return found.sort();
}

/** The scripts of a component, everything else blanked: the lines stay the file's. */
function scriptOf(path: string, source: string): string {
    if (!path.endsWith('.svelte')) return source;
    const blank = (text: string) => text.replace(/[^\n]/g, ' ');
    let out = '';
    let last = 0;
    for (const match of source.matchAll(/<script\b[^>]*>([\s\S]*?)<\/script>/g)) {
        const start = match.index + match[0].indexOf('>') + 1;
        out += blank(source.slice(last, start)) + match[1];
        last = start + match[1].length;
    }
    return out + blank(source.slice(last));
}

type Literal = ts.ObjectLiteralExpression;

const bare = (node: ts.Expression): ts.Expression => (ts.isAsExpression(node) || ts.isParenthesizedExpression(node) || ts.isSatisfiesExpression(node) ? bare(node.expression) : node);
const keyOf = (property: ts.ObjectLiteralElementLike): string | null => (property.name && (ts.isIdentifier(property.name) || ts.isStringLiteral(property.name)) ? property.name.text : null);
const has = (object: Literal, key: string): boolean => object.properties.some((property) => keyOf(property) === key);
const spreads = (object: Literal): ts.Expression[] => object.properties.filter(ts.isSpreadAssignment).map((property) => bare(property.expression));

function valueOf(object: Literal, key: string): ts.Expression | null {
    const property = object.properties.find((candidate) => keyOf(candidate) === key);
    return property && ts.isPropertyAssignment(property) ? bare(property.initializer) : null;
}

const saysText = (object: Literal, key: string, text: string): boolean => {
    const value = valueOf(object, key);
    return value !== null && ts.isStringLiteralLike(value) && value.text === text;
};
const hidden = (object: Literal): boolean => valueOf(object, 'show')?.kind === ts.SyntaxKind.FalseKeyword;
const callsTo = (nodes: ts.Expression[], name: string): boolean => nodes.some((node) => ts.isCallExpression(node) && ts.isIdentifier(node.expression) && node.expression.text === name);

/** The labels ECharts writes by itself, by the key only its options use. */
const LABEL_KEYS = new Set(['axisLabel', 'nameTextStyle', 'pageTextStyle', 'textStyle', 'upperLabel']);
/** What a pointer of each type draws. */
const POINTER_STYLES: Record<string, string[]> = {line: ['lineStyle'], shadow: ['shadowStyle'], cross: ['crossStyle', 'label']};

/** A size and what follows it, in a font written out. */
const FONT_SIZE = /(^|\s)\d+(\.\d+)?px\s+[a-z'"]/i;

function findings(path: string, source: string): string[] {
    const file = ts.createSourceFile(path, scriptOf(path, source), ts.ScriptTarget.Latest, true, ts.ScriptKind.TS);
    const chart = path.startsWith('src/lib/components/charts/') || DRAWS_A_CHART.test(source);
    const found: string[] = [];
    const report = (node: ts.Node, rule: string, says: string) => found.push(`${path}:${file.getLineAndCharacterOfPosition(node.getStart(file)).line + 1}  ${rule}  ${says}`);

    function visit(node: ts.Node): void {
        if (ts.isObjectLiteralExpression(node)) {
            if (path !== DOOR && saysText(node, 'type', 'text') && has(node, 'style')) report(node, 'R1', 'a text drawn by hand: write it with drawnText({text, fill, …})');
            if (chart && path !== LEGEND && saysText(node, 'type', 'scroll') && !callsTo(spreads(node), 'legendColours')) report(node, 'R3', 'a paged legend without …legendColours(…)');
        }
        if (chart && ts.isPropertyAssignment(node)) {
            const key = keyOf(node);
            const value = bare(node.initializer);
            if (key !== null && ts.isObjectLiteralExpression(value) && !hidden(value)) {
                if (key === 'legend' && !saysText(value, 'type', 'scroll') && !callsTo(spreads(value), 'legendColours')) report(node, 'R3', 'a legend without …legendColours(…)');
                // The charts' theme sets the font of every text, and no colour: each chart names its own.
                if (LABEL_KEYS.has(key) && path !== FONT && !has(value, 'color') && spreads(value).length === 0 && !onlyFont(value)) report(node, 'R4', `${key} names no color`);
                if (key === 'axisPointer') {
                    const type = valueOf(value, 'type');
                    const styles = type && ts.isStringLiteralLike(type) ? (POINTER_STYLES[type.text] ?? []) : [];
                    for (const style of styles) if (!has(value, style)) report(node, 'R5', `an axis pointer without ${style}`);
                }
            }
            if (key === 'fontFamily' && path !== FONT && ts.isStringLiteralLike(value)) report(node, 'R2', 'a fontFamily of its own: CHART_FONT_FAMILY');
        }
        if (chart && path !== FONT && ts.isStringLiteralLike(node) && FONT_SIZE.test(node.text) && !/[;:<(]/.test(node.text)) report(node, 'R2', `«${node.text}»: a font ends in CHART_FONT_FAMILY`);
        ts.forEachChild(node, visit);
    }

    /** The option's own `textStyle`, which sets the family of every text and leaves the colours to each. */
    function onlyFont(object: Literal): boolean {
        return object.properties.length > 0 && object.properties.every((property) => keyOf(property) === 'fontFamily');
    }

    visit(file);
    return found;
}

/** A text as R1 refuses it, with the rest of a file around it. */
const inChart = (body: string): string[] => findings('src/lib/components/charts/x.ts', body).map((line) => line.split('  ')[1]);

/** Sites that keep a form of their own, each with its reason. A site that no longer needs its line fails below. */
const EXCEPTIONS: Record<string, string> = {
    'src/lib/features/dashboard/GrowthChart.svelte  R4  axisLabel names no color': 'an update of the axis on screen: it merges into the option of growthChartOption.ts, whose axisLabel names the colour',
    'src/lib/features/dashboard/growthLadderAxis.ts  R4  axisLabel names no color': 'the part of an axisLabel the plan decides, spread or merged into the one of growthChartOption.ts, which names the colour',
};

describe('the texts drawn on a chart name their colour and their font', () => {
    it.each([
        ['R1', "const a = {type: 'text', style: {text: 'a', fill: c, fontSize: 11}};"],
        ['R1', "const a = {type: 'text', x: 1, style: value};"],
        ['R1', "const a = {type: 'text' as const, style: {...value, width: 3}};"],
        ['R2', "const F = '600 11px sans-serif';"],
        ['R2', "const a = {fontFamily: 'Inter'};"],
        ['R3', 'const o = {legend: {top: 0, textStyle: {color: c}}};'],
        ['R3', "const o = {type: 'scroll', orient: 'vertical'};"],
        ['R4', 'const o = {xAxis: {axisLabel: {fontSize: 12}}};'],
        ['R4', 'const o = {nameTextStyle: {fontWeight: 700}};'],
        ['R5', "const o = {axisPointer: {type: 'shadow'}};"],
        ['R5', "const o = {axisPointer: {type: 'cross', crossStyle: {color: c}}};"],
    ])('%s catches: %s', (rule, body) => {
        expect(inChart(body)).toEqual([rule]);
    });

    it.each([
        "const column = {type: 'text', header: 'Name', cell: (row) => row.name};",
        "const a = drawnText({text: 'a', fill: c, fontSize: 11}, {x: 1});",
        'const F = `600 11px ${CHART_FONT_FAMILY}`;',
        'const o = {legend: {show: false}};',
        "const o = {legend: {type: 'scroll', ...legendColours(neutrals, 11)}};",
        'const o = {axisLabel: {show: false}, yAxis: {axisLabel: {color: c}}};',
        'const o = {axisLabel: {...shared, rotate: 45}};',
        "const o = {axisPointer: {type: 'line', lineStyle: {color: c}}, xAxis: {axisPointer: {snap: false}}};",
        '// {type: "text", style: {}} and 600 11px sans-serif in a comment',
    ])('leaves alone: %s', (body) => {
        expect(inChart(body)).toEqual([]);
    });

    it('reads the charts: the door is used where texts are drawn, and each legend is found', () => {
        const read = sources().map((path) => ({path, text: readFileSync(join(FRONTEND, path), 'utf8')}));
        expect(read.length).toBeGreaterThan(500);
        const users = (call: string, except: string) => read.filter(({path, text}) => path !== except && text.includes(`${call}(`)).map(({path}) => path);
        expect(users('drawnText', DOOR)).toEqual(expect.arrayContaining(['src/lib/components/charts/timelineLanesOption.ts', 'src/lib/features/brokers/lots/lotGanttSeries.ts', 'src/lib/features/coupon-calendar/CouponMonthBars.svelte', 'src/lib/features/dashboard/performanceChartSeries.ts']));
        expect(users('legendColours', LEGEND)).toEqual(expect.arrayContaining(['src/lib/features/dashboard/growthChartOption.ts', 'src/lib/components/charts/AllocationPieChart.svelte']));
    });

    it('no chart draws a text, a legend or a label outside the rules', () => {
        const found = sources().flatMap((path) => findings(path, readFileSync(join(FRONTEND, path), 'utf8')));
        const site = (line: string) => line.replace(/:\d+ {2}/, '  ');
        expect(found.filter((line) => !(site(line) in EXCEPTIONS))).toEqual([]);
        expect(
            Object.keys(EXCEPTIONS).filter((key) => !found.some((line) => site(line) === key)),
            'exceptions nothing needs any more: remove their line',
        ).toEqual([]);
    }, 60_000);
});
