<script lang="ts">
    /**
     * ReturnHistogramChart — the distribution of daily returns, drawn by ECharts.
     *
     * The decisions (the real bar edges on an axis of returns, the colour of each bar, the cut line, the hit area that gives an
     * empty bin its tooltip) are in `returnHistogramChartHelpers.ts`, pure and unit-tested; this file is the drawing and its life
     * cycle, through the shared host (`createEChartHost`): the instance is made once and disposed with the element, redrawn when the
     * option, the language or the colours change, and publishes `data-chart-ready` because a canvas says nothing to a test.
     *
     * The component takes no i18n and no figure rule of its own: the axis, the cut's label and every line of the tooltip come in
     * already written, by the caller that owns the catalogue and the share rule.
     */
    import {onMount, tick} from 'svelte';

    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {renderInlineMathText} from '$lib/utils/inlineMath';
    import {loadKatex, whenKatexReady} from '$lib/utils/katexLoader.svelte';

    import {createEChartHost} from './echartHost.svelte';
    import type {ECharts} from './echarts';
    import {CHART_ANIMATION_CONFIG, CHART_SET_OPTION_OPTS} from './echartsAnimationConfig';
    import {buildTooltipTheme} from './echartsTooltipHelpers';
    import {attachDataZoomTouchPan} from './echartsDataZoomTouchPan';
    import {buildReturnHistogramOption, histogramTooltipPosition, SLIDER_ROOM_PX, type HistogramBin} from './returnHistogramChartHelpers';

    interface Props {
        bins: readonly HistogramBin[];
        /** The VaR cut in percent units, or `null`. */
        cut: number | null;
        /** A position on the return axis, in percent units, written. */
        formatAxis: (percent: number) => string;
        /** The label of the cut line, written. */
        cutLabel: string;
        /** The lines of one bar's tooltip, written; the first is the heading. A `$…$` stretch in a line is typeset as LaTeX (KaTeX), the rest is text. */
        tooltipLines: (bin: HistogramBin, index: number) => string[];
        height?: string;
        testId?: string;
    }

    let {bins, cut, formatAxis, cutLabel, tooltipLines, height = '140px', testId = 'risk-l1-histogram-chart'}: Props = $props();

    let container: HTMLDivElement | undefined = $state(undefined);
    const host = createEChartHost({
        name: () => testId,
        setup: (chart, element) => {
            // Two fingers move the window on a touch screen; one is left to the page's own scroll (D3, as on the other charts).
            const touchPan = attachDataZoomTouchPan(chart, element);
            return () => touchPan.dispose();
        },
    });

    /** Rebuilt on a theme switch and on the Designer Lab's colour edits: its roles are read again. */
    let built = $derived.by(() => {
        void host.colorsRevision;
        return buildReturnHistogramOption({bins, cut, dark: host.dark, scope: container ?? null, formatAxis, cutLabel});
    });

    // The tooltips are formulas: KaTeX is asked for with the chart, ahead of the first hover.
    onMount(() => void loadKatex());

    $effect(() => {
        void built;
        // The axis and the tooltip are written in the interface language: a switch redraws them.
        void uiLocale();
        void tick().then(() => {
            // Going empty removes the canvas host and would leave the instance bound to a detached node.
            if (built.isEmpty || !container) {
                host.dispose();
                return;
            }
            const element = container;
            host.draw(element, (chart) => draw(chart, element));
        });
    });

    function draw(chart: ECharts, element: HTMLDivElement): void {
        const box = buildTooltipTheme(host.dark, element);
        chart.setOption(
            {
                ...CHART_ANIMATION_CONFIG,
                ...built.option,
                tooltip: {
                    trigger: 'item',
                    // Beside the pointer on a desktop, above the finger on a touch screen (F8, 06/11/2026).
                    position: histogramTooltipPosition,
                    confine: true,
                    backgroundColor: box.bg,
                    borderColor: box.border,
                    // The size of the other charts' tooltips; the family is the chart theme's.
                    textStyle: {color: box.textColor, fontSize: 12},
                    formatter: (params: {data?: {binIndex?: number}}, ticket: string, callback: (ticket: string, html: string) => void) => {
                        const index = params.data?.binIndex;
                        const bin = index === undefined ? undefined : bins[index];
                        if (index === undefined || !bin) return '';
                        const [heading, ...rest] = tooltipLines(bin, index);
                        // Written text, escaped before it is typeset, as every tooltip here: a name or a figure never reaches the box as
                        // markup, and only a `$…$` stretch becomes LaTeX.
                        const markup = () => [`<div style="font-weight:600">${renderInlineMathText(heading ?? '')}</div>`, ...rest.map((line) => `<div style="color:${box.mutedColor}">${renderInlineMathText(line)}</div>`)].join('');
                        // Hovered before KaTeX arrived, the box shows the source and is filled again when it does.
                        whenKatexReady(() => {
                            if (!chart.isDisposed()) callback(ticket, markup());
                        });
                        return markup();
                    },
                },
            },
            CHART_SET_OPTION_OPTS,
        );
    }
</script>

<div bind:this={container} class="w-full" style:height={built.hasSlider ? `calc(${height} + ${SLIDER_ROOM_PX}px)` : height} data-testid={testId} data-has-slider={built.hasSlider}></div>
