<!--
  LineShapePicker — the three shapes a chart can draw its lines in (FB-3): segments, steps, smooth curve.

  A controlled segmented choice: it never changes `value`, it calls `onchange(next)`.
  Used by: ChartAestheticsSection (detail pages and the chart settings), the welcome tour, the user settings.
  85 BTN-3: a `ButtonGroup` of `pressed` Buttons; off, each button is natively disabled.
-->
<script lang="ts">
    import Button from '$lib/components/ui/button/Button.svelte';
    import ButtonGroup from '$lib/components/ui/button/ButtonGroup.svelte';
    import {_ as t} from '$lib/i18n';
    import {LINE_SHAPES, type LineShape} from './lineShape';

    interface Props {
        value: LineShape;
        onchange: (next: LineShape) => void;
        /** Prefix of the buttons' `data-testid` (`<prefix>-<shape>`). */
        testIdPrefix?: string;
        disabled?: boolean;
    }

    let {value, onchange, testIdPrefix = 'line-shape', disabled = false}: Props = $props();

    const LABEL_KEY: Record<LineShape, string> = {
        segments: 'chartSettings.lineShapeSegments',
        steps: 'chartSettings.lineShapeSteps',
        spline: 'chartSettings.lineShapeSpline',
    };
</script>

<ButtonGroup label={$t('chartSettings.lineShape')} data-testid={testIdPrefix} data-value={value}>
    {#each LINE_SHAPES as shape (shape)}
        <Button label={$t(LABEL_KEY[shape])} size="sm" compact pressed={value === shape} {disabled} onclick={() => onchange(shape)} data-testid="{testIdPrefix}-{shape}" />
    {/each}
</ButtonGroup>
