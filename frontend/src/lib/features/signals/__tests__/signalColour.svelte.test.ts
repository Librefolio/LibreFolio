// @vitest-environment jsdom
//
// The docblock above is load-bearing: the colour of a signal depends on the `<html>` class, and the last cases read it
// inside a `$derived`.
/**
 * signalColour — the colour a signal is drawn in (designer's round 5, GR-6, decision GR-D8).
 *
 * Twenty positions, a colour per theme each. A new signal takes the first free position in order; a saved hex that is in
 * either list, or among the six old proposed colours, is drawn with the value of the theme in use; a colour of the
 * user's own never changes. Only **saved** hexes are converted: the role colours of an indicator's parts stay theirs,
 * even where one equals an old proposed colour (the dark warning is the old amber).
 *
 * The expected hexes are written here, from the designer's table (`tokens_definitivi.json`, `signals_w3_20`), and not
 * read from the module under test.
 *
 * @module lib/features/signals/__tests__/signalColour.svelte.test
 */
import {afterEach, beforeAll, describe, expect, it} from 'vitest';
import {flushSync} from 'svelte';

import {setupI18n} from '$test/component';
import {deltaE00} from '$test/colorDistance';
import type {LineDataPoint} from '$lib/components/charts/LineChart.svelte';
import {SIGNAL_DEFAULT_PALETTE} from '$lib/theme/chartPalettes';

import {AssetComparisonSignal} from '../AssetComparisonSignal';
import {renderBackendSignalResult} from '../backendRenderer';
import {backendSignalSchemas, type BackendSignalResult} from '../backendTypes';
import {renderCalendarComparisons, renderCalendarPairComparisons, renderLocalSignals} from '../chartSignalRendering';
import type {SignalConfig, SignalDefinition, SignalStyle} from '../ChartSignal';
import {FxPairSignal} from '../FxPairSignal';
import {createSignal, signalFromConfig} from '../registry';
import {drawnSignalColour, drawnSignalConfig, drawnSignalStyle, firstFreeSignalColour, signalPosition} from '../signalColour';
import {readTokens, resolveColour, toHex} from '../../../../../scripts/theme/theme-roles.mjs';

/** Positions 1–8, 15 and 20 of the designer's two lists, as `[light, dark]`. */
const P1 = ['#1A5BB8', '#64A0F8'] as const;
const P2 = ['#B82D22', '#F07466'] as const;
const P3 = ['#882EA8', '#D27EEB'] as const;
const P4 = ['#946B08', '#E6C65A'] as const;
const P5 = ['#B52468', '#ED6FA8'] as const;
const P6 = ['#3B2CA8', '#8F85F2'] as const;
const P8 = ['#0D6F9E', '#4EC0E8'] as const;
const P15 = ['#7D6210', '#D6BC5C'] as const;
const P20 = ['#1A3B7A', '#6B8DD6'] as const;

/** A colour nobody proposed. */
const OWN = '#123456';

const html = document.documentElement;

/** A local signal names itself from the catalogue (its label), which svelte-i18n formats only once it is initialised. */
beforeAll(async () => {
    await setupI18n('en');
});

afterEach(() => {
    html.classList.remove('dark');
});

/** Switches the theme class and waits for the class observer (a microtask) and for Svelte to settle. */
async function switchTheme(dark: boolean): Promise<void> {
    html.classList.toggle('dark', dark);
    await Promise.resolve();
    await new Promise((resolve) => setTimeout(resolve, 0));
    flushSync();
}

const style = (color: string): SignalStyle => ({color, lineWidth: 2, lineType: 'solid', markerStart: null, markerEnd: null});

const base: LineDataPoint[] = [
    {date: '2026-07-22', value: 100},
    {date: '2026-07-23', value: 110},
];

describe('the lists — twenty positions, a colour per theme', () => {
    it('holds the designer’s colours at the positions this file reads', () => {
        expect(SIGNAL_DEFAULT_PALETTE.light).toHaveLength(20);
        expect(SIGNAL_DEFAULT_PALETTE.dark).toHaveLength(20);
        const read = [1, 2, 3, 4, 5, 6, 8, 15, 20].map((position) => [SIGNAL_DEFAULT_PALETTE.light[position - 1], SIGNAL_DEFAULT_PALETTE.dark[position - 1]]);
        expect(read).toEqual([P1, P2, P3, P4, P5, P6, P8, P15, P20].map((pair) => [...pair]));
    });
});

describe('signalPosition — which proposed colour a saved hex is', () => {
    it('knows a colour of either list, whatever its case', () => {
        expect(signalPosition(P1[0])).toBe(0);
        expect(signalPosition(P1[1])).toBe(0);
        expect(signalPosition(P20[0].toLowerCase())).toBe(19);
        expect(signalPosition(P20[1].toLowerCase())).toBe(19);
    });

    it('sends the six old proposed colours to their new positions', () => {
        // blue 1, amber 4, violet 6, pink 5, cyan 8, lime 15
        expect(['#3b82f6', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4', '#84cc16'].map(signalPosition)).toEqual([0, 3, 5, 4, 7, 14]);
        expect(signalPosition('#F59E0B'), 'a hex saved in capitals').toBe(3);
    });

    it('says nothing of a colour of the user’s own', () => {
        expect(signalPosition(OWN)).toBeNull();
        expect(signalPosition('')).toBeNull();
    });
});

describe('drawnSignalColour — the value of the theme in use', () => {
    it.each([
        ['the light value of a position', P4[0]],
        ['the dark value of a position', P4[1]],
        ['an old proposed colour', '#f59e0b'],
    ])('draws %s with the light colour in light and the dark one in dark', (_label, saved) => {
        expect(drawnSignalColour(saved)).toBe(P4[0]);
        html.classList.add('dark');
        expect(drawnSignalColour(saved)).toBe(P4[1]);
    });

    it('never touches a colour of the user’s own', () => {
        expect(drawnSignalColour(OWN)).toBe(OWN);
        html.classList.add('dark');
        expect(drawnSignalColour(OWN)).toBe(OWN);
    });

    it('converts a style’s colour and nothing else, leaving the saved style alone', () => {
        html.classList.add('dark');
        const saved: SignalStyle = {color: P2[0], lineWidth: 3, lineType: 'dotted', markerStart: 'circle', markerEnd: null};
        expect(drawnSignalStyle(saved)).toEqual({...saved, color: P2[1]});
        expect(saved.color, 'the saved style keeps the hex it was saved with').toBe(P2[0]);
    });

    it('converts every saved colour of a config, its parts and its slices', () => {
        html.classList.add('dark');
        const config: SignalConfig = {
            id: 'c',
            signalType: 'x',
            params: {},
            style: style(P1[0]),
            componentStyles: {a: style('#8b5cf6'), b: style(OWN)},
            partitionStyles: {'a:high': style(P3[0])},
        };
        const drawn = drawnSignalConfig(config);
        expect(drawn.style.color).toBe(P1[1]);
        expect(drawn.componentStyles?.a.color).toBe(P6[1]);
        expect(drawn.componentStyles?.b.color).toBe(OWN);
        expect(drawn.partitionStyles?.['a:high'].color).toBe(P3[1]);
        expect(config.componentStyles?.a.color, 'the saved config is not rewritten').toBe('#8b5cf6');
    });
});

describe('firstFreeSignalColour — the next colour in order', () => {
    it('gives the first position when nothing is in use', () => {
        expect(firstFreeSignalColour([])).toBe(P1[0]);
    });

    it('gives the first position not in use, in order', () => {
        expect(firstFreeSignalColour([P1[0]])).toBe(P2[0]);
        expect(firstFreeSignalColour([P1[0], P2[0]])).toBe(P3[0]);
    });

    it('frees the position of a removed signal', () => {
        expect(firstFreeSignalColour([P1[0], P3[0]]), 'the second was removed').toBe(P2[0]);
    });

    it('takes a position held by its dark value, or by an old proposed colour, as used', () => {
        expect(firstFreeSignalColour([P1[1]])).toBe(P2[0]);
        expect(firstFreeSignalColour(['#3b82f6', P2[0], P3[0]]), 'the old blue is position 1').toBe(P4[0]);
    });

    it('lets a colour of the user’s own occupy no position', () => {
        expect(firstFreeSignalColour([OWN, OWN])).toBe(P1[0]);
    });

    it('starts again from the first after the twentieth, and then walks on', () => {
        const all = [...SIGNAL_DEFAULT_PALETTE.light];
        expect(firstFreeSignalColour(all), 'the twenty-first signal').toBe(P1[0]);
        expect(firstFreeSignalColour([...all, P1[0]]), 'the twenty-second').toBe(P2[0]);
    });
});

describe('a new signal takes the first free position, stored with its light value', () => {
    it('in order, whatever the theme it is born in', () => {
        html.classList.add('dark');
        const first = createSignal('linear', 0)?.style.color;
        const second = createSignal('linear', 1, [first!])?.style.color;
        expect([first, second]).toEqual([P1[0], P2[0]]);
    });
});

describe('where a saved colour reaches a chart', () => {
    const local = (color: string, type = 'linear'): SignalConfig => ({id: 's', signalType: type, params: {}, style: style(color)});

    it('a local signal born in light changes with the theme, a colour chosen by hand does not', () => {
        const draw = (color: string) => signalFromConfig(local(color))!.render(base, 'absolute').color;
        expect([draw(P1[0]), draw(OWN)]).toEqual([P1[0], OWN]);
        html.classList.add('dark');
        expect([draw(P1[0]), draw(OWN)]).toEqual([P1[1], OWN]);
        expect(draw('#f59e0b'), 'an old proposed colour follows too').toBe(P4[1]);
    });

    it('a comparison with an asset, and its unconverted ghost', () => {
        html.classList.add('dark');
        const signal = new AssetComparisonSignal('a', style(P2[0]), {
            assetId: '7',
            _resolvedData: [
                {date: '2026-07-22', value: 10, originalValue: 11, originalCurrency: 'USD'},
                {date: '2026-07-23', value: 12, originalValue: 13, originalCurrency: 'USD'},
            ],
        });
        const drawn = signal.renderMulti(base, 'absolute');
        expect(drawn, 'the line and its ghost').toHaveLength(2);
        expect(drawn.map((line) => line.color)).toEqual([P2[1], P2[1]]);
    });

    it('a comparison with an FX pair', () => {
        html.classList.add('dark');
        const signal = new FxPairSignal('p', style(P3[0]), {pairSlug: 'EUR-USD', _resolvedData: [{date: '2026-07-22', value: 1.1}]});
        expect(signal.render(base, 'absolute').color).toBe(P3[1]);
    });

    it('through renderLocalSignals, as the pages draw them', () => {
        html.classList.add('dark');
        const definitions = new Map<string, SignalDefinition>([['linear', {type: 'linear', displayName: 'Linear', icon: 'activity', category: 'benchmark', paramDescriptors: [], source: 'local'}]]);
        const drawn = renderLocalSignals([local(P5[0])], definitions, base, 'absolute', {assetPoints: () => [], fxPairPoints: () => [], assetNames: () => null});
        expect(drawn.map((line) => line.color)).toEqual([P5[1]]);
    });

    it('the rolling returns of the assets and of the FX pairs compared', () => {
        html.classList.add('dark');
        const view = {state: 'ready' as const, points: [{date: '2026-07-22', value: 1}]};
        const asset: SignalConfig = {id: 'a', signalType: 'asset-comparison', params: {assetId: '7'}, style: style(P6[0])};
        const pair: SignalConfig = {id: 'p', signalType: 'fx-pair', params: {pairSlug: 'EUR-USD'}, style: style(P8[0])};
        const assets = renderCalendarComparisons(
            [asset],
            new Map([[7, view]]),
            () => null,
            () => 'Asset',
        );
        const pairs = renderCalendarPairComparisons([pair], new Map([['p', view]]));
        expect(assets.map((line) => line.color)).toEqual([P6[1]]);
        expect(pairs.map((line) => line.color)).toEqual([P8[1]]);
    });
});

describe('a backend indicator: its saved colours follow the theme, its role colours stay theirs', () => {
    /** The dark `--lf-warning`, the role of a «secondary» part: it equals the old proposed amber, and must stay. */
    const DARK_WARNING = '#f59e0b';

    const definition: SignalDefinition = {
        type: 'backend-signal',
        displayName: 'Backend signal',
        icon: 'activity',
        category: 'indicator',
        paramDescriptors: [],
        source: 'backend',
        visualComponents: (['macd', 'signal'] as const).map((key) => ({
            key,
            labelKey: `signals.${key}`,
            kind: 'line' as const,
            aggregationProfile: 'last_with_range' as const,
            style: {colorRole: key === 'signal' ? ('secondary' as const) : ('primary' as const), lineWidthDelta: 0, opacity: 1, fillOpacity: 0.2},
            fullyPartitioned: false,
        })),
    };

    function series(key: 'macd' | 'signal', colorRole: 'primary' | 'secondary') {
        return {
            key,
            label_key: `signals.${key}`,
            semantic_id: `test.${key}`,
            semantic_description: `Canonical test output for ${key}.`,
            unit: 'index',
            axis: {key: 'momentum', role: 'independent'},
            kind: 'line',
            style: {color_role: colorRole},
            points: [
                {date: '2026-07-22', value: 1},
                {date: '2026-07-23', value: 2},
            ],
        };
    }

    const result: BackendSignalResult = backendSignalSchemas.result.parse({
        instance_id: 'backend',
        signal_code: 'MACD',
        status: 'ok',
        series: [series('macd', 'primary'), series('signal', 'secondary')],
        warnings: [],
    });

    const draw = (config: SignalConfig) => renderBackendSignalResult(result, config, {definition, baseData: base, viewMode: 'absolute'}).signals.map((line) => line.color);

    const config = (color: string, extra: Partial<SignalConfig> = {}): SignalConfig => ({id: 'backend', signalType: 'backend-signal', params: {}, style: style(color), ...extra});

    it('draws the primary part with the theme’s value of its saved colour, and leaves the role part alone', () => {
        html.classList.add('dark');
        expect(draw(config('#3b82f6')), 'the old blue on the primary part; the dark warning on the secondary one').toEqual([P1[1], DARK_WARNING]);
    });

    it('draws a part’s own saved colour with the theme’s value, the old amber too', () => {
        html.classList.add('dark');
        const own = config(OWN, {componentStyles: {signal: style('#f59e0b')}});
        expect(draw(own)).toEqual([OWN, P4[1]]);
    });

    it('rereads the lines of an indicator inside a $derived with no reload', async () => {
        let colours: (string | undefined)[] = [];
        const dispose = $effect.root(() => {
            const lines = $derived(draw(config(P1[0])));
            $effect(() => {
                colours = lines;
            });
        });
        flushSync();
        expect(colours[0], 'built in the light theme').toBe(P1[0]);

        await switchTheme(true);
        expect(colours[0], 'the dark theme after the switch, with no new overlay built').toBe(P1[1]);

        await switchTheme(false);
        expect(colours[0], 'and back').toBe(P1[0]);
        dispose();
    });

    it('rereads a local line inside a $derived with no reload', async () => {
        let colour = '';
        const dispose = $effect.root(() => {
            const line = $derived(signalFromConfig({id: 's', signalType: 'linear', params: {}, style: style(P15[0])})!.render(base, 'absolute'));
            $effect(() => {
                colour = line.color;
            });
        });
        flushSync();
        expect(colour).toBe(P15[0]);

        await switchTheme(true);
        expect(colour).toBe(P15[1]);
        dispose();
    });
});

/**
 * The price line is on the chart with every signal (round 5, §5), so it is told apart from all twenty, not only from the
 * first six of the colour context. Read from tokens.css (`--lf-series-nav`, D14); 10 is the designer's «distinct».
 */
describe('the price line beside the twenty signals', () => {
    const tokens = readTokens();

    it.each(['light', 'dark'] as const)('%s', (theme) => {
        const price = toHex(resolveColour(tokens, 'var(--lf-series-nav)', theme));
        const lines = SIGNAL_DEFAULT_PALETTE[theme];
        expect(lines, 'barrier: the twenty signals').toHaveLength(20);
        expect(
            lines.filter((colour) => deltaE00(price, colour) < 10),
            `too near the price ${price}`,
        ).toEqual([]);
    });
});
