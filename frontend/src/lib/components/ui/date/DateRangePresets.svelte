<!--
  The quick periods of DateRangePicker: the preset buttons, the custom window, and the "jolly" presets
  that only appear where the row has room for them (measured, `align="start"` only). The picker owns the
  range; this reports the choice.
-->
<script lang="ts">
    import {tick} from 'svelte';
    import {_} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {buttonClasses} from '$lib/components/ui/button/buttonClasses';
    import type {LayoutMode} from '$lib/utils/layout/responsiveLayout.svelte';
    import CompactDurationBadge from './CompactDurationBadge.svelte';
    import {MAX_CUSTOM_AMOUNT} from './datePresets';
    import type {Granularity, QuickPreset} from './DateRangePicker.svelte';

    interface Props {
        /** `start` measures the row and fills it with jolly presets; `center` draws a plain wrapping row. */
        align: 'center' | 'start';
        /** One row or two (`align="start"` only), decided by the page's `layoutMode`. */
        isSingleRow: boolean;
        layoutMode?: LayoutMode;
        showPresets: boolean;
        showCustomWindow: boolean;
        excludePresets: readonly QuickPreset[];
        /** The preset to light up. */
        effectivePreset: QuickPreset | 'custom' | null;
        customAmount: number;
        customGranularity: Granularity;
        customEditing: boolean;
        onPreset: (preset: QuickPreset) => void;
        onCustomApply: () => void;
    }

    let {align, isSingleRow, layoutMode, showPresets, showCustomWindow, excludePresets, effectivePreset, customAmount = $bindable(), customGranularity = $bindable(), customEditing = $bindable(), onPreset, onCustomApply}: Props = $props();

    // Labels follow the interface language: the unit letter of a count-based preset is the reader's
    // (1W/1Y in English, 1S/1A in Italian, French and Spanish); the keys stay the same everywhere.
    const weeksLabel = (n: number) => $_('datePicker.presets.weeks', {values: {n}});
    const monthsLabel = (n: number) => $_('datePicker.presets.months', {values: {n}});
    const yearsLabel = (n: number) => $_('datePicker.presets.years', {values: {n}});

    let presets: {key: QuickPreset; label: string}[] = $derived([
        {key: '1W', label: weeksLabel(1)},
        {key: '1M', label: monthsLabel(1)},
        {key: '3M', label: monthsLabel(3)},
        {key: '6M', label: monthsLabel(6)},
        {key: '1Y', label: yearsLabel(1)},
        {key: '2Y', label: yearsLabel(2)},
        {key: 'YTD', label: $_('datePicker.presets.ytd')},
        {key: 'MAX', label: $_('datePicker.presets.max')},
    ]);

    /**
     * Whether a quick preset is drawn: all of them, except those the caller leaves out. Applied
     * inside each group, so leaving one out never moves another into a different group.
     */
    function isOffered(preset: {key: QuickPreset}): boolean {
        return !excludePresets.includes(preset.key);
    }

    // "Jolly" fill badges — two independent pools, each belonging to one of the two visual
    // blocks (Block A = core presets, Block B = YTD/Tutti/Personalizzato). They are NEVER shown
    // via fixed CSS breakpoints — a real JS measurement (see "JS-measured jolly fill" below)
    // decides how many of each to render, only to fill leftover space that would otherwise stay
    // empty, never as the cause of an extra line wrap.
    // Duration pool — extends the core year progression (Block A).
    let durationFillPresets: {key: QuickPreset; label: string}[] = $derived([
        {key: '3Y', label: yearsLabel(3)},
        {key: '5Y', label: yearsLabel(5)},
        {key: '10Y', label: yearsLabel(10)},
    ]);
    // Period pool — extends the "start of period to today" family alongside YTD (Block B).
    let periodFillPresets: {key: QuickPreset; label: string}[] = $derived([
        {key: 'MTD', label: $_('datePicker.presets.mtd')},
        {key: 'QTD', label: $_('datePicker.presets.qtd')},
        {key: 'WTD', label: $_('datePicker.presets.wtd')},
    ]);

    const granularityOptions: {value: Granularity; labelKey: string; shortKey: string}[] = [
        {value: 'days', labelKey: 'datePicker.granularity.days', shortKey: 'datePicker.granularity.daysShort'},
        {value: 'weeks', labelKey: 'datePicker.granularity.weeks', shortKey: 'datePicker.granularity.weeksShort'},
        {value: 'months', labelKey: 'datePicker.granularity.months', shortKey: 'datePicker.granularity.monthsShort'},
        {value: 'years', labelKey: 'datePicker.granularity.years', shortKey: 'datePicker.granularity.yearsShort'},
    ];

    // Granularity short options for the compact native select (must be after granularityOptions)
    let granularitySelectOptions = $derived(granularityOptions.map((o) => ({value: o.value, label: $_(o.shortKey).toUpperCase()})));

    // Ref for the custom edit container
    let customEditRef: HTMLDivElement | null = $state(null);

    // =========================================================================
    // JS-measured "jolly" fill badges (align='start' toolbar mode only)
    // =========================================================================
    // Two independent pools of extra badges fill LEFTOVER horizontal space instead of ever
    // causing an extra line wrap — durationFillPresets (3Y/5Y/10Y) belong to Row 1 (core
    // presets), periodFillPresets (WTD/MTD/QTD) belong to Row 2 (YTD/Tutti/Personalizzato).
    // JS decides ONLY (a) how many jolly badges of each pool to show and (b) whether everything
    // fits on ONE row or needs to split into TWO — the template then renders either a single
    // flat flex-wrap row (all badges as direct siblings) or two separate full-width rows
    // (stacked), each with native CSS `justify-between` doing the actual spreading. This avoids
    // ever computing pixel-perfect spacing in JS: with badges always siblings in a real
    // flex-wrap context (never just 2 fixed blocks), `justify-between` naturally distributes
    // leftover space across every gap instead of dumping it all into one seam (Round 5b bug) or
    // leaving it as unfilled trailing margin (Round 5b's fixed-gap-1 regression).
    let presetRowRef: HTMLDivElement | null = $state(null);
    let coreBadgeRefs: (HTMLElement | undefined)[] = $state([]);
    let trailingBadgeRefs: (HTMLElement | undefined)[] = $state([]); // YTD, Tutti (2 items)
    let customPlainBtnRef: HTMLElement | undefined = $state(undefined); // "Personalizzato" button (not editing)
    // Hidden (position:absolute; visibility:hidden — never in normal flow), always rendered
    // with all 6 possible jolly badges so their REAL widths can be measured — replaces an
    // earlier proxy-estimate approach ("reuse 2Y/YTD width + fudge factor") that Playwright
    // testing proved inaccurate enough to cause visible overflow/wrap once actually rendered.
    let durationMeasureRefs: (HTMLElement | null)[] = $state([]);
    let periodMeasureRefs: (HTMLElement | null)[] = $state([]);
    // The presets' size, shared by the real Buttons and by the hidden measurement clones: the clones call buttonClasses
    // with exactly the options the real presets take, never a minimal copy of their classes.
    const PRESET_SIZE = 'sm';
    /** The presets are segments (C16): filled toggles without a border, one step lower (`compact`), so pressed or not they
     *  keep one width. The hidden measuring copies take the very same classes. */
    const PRESET_MEASURE_CLASSES = buttonClasses({size: PRESET_SIZE, compact: true, segment: true, pressed: false});

    let extrasToShowDuration = $state(0);
    let extrasToShowPeriod = $state(0);

    const JOLLY_GAP_PX = 4; // matches gap-1 (0.25rem) used on every row

    function sumWidths(widths: number[]): number {
        return widths.reduce((sum, w) => sum + w, 0) + JOLLY_GAP_PX * Math.max(0, widths.length - 1);
    }

    // Greedy fill: every additional item (whichever pool) costs its own width + exactly one new
    // gap, uniformly — true regardless of how many are already shown, since each is just one
    // more direct sibling in a real flex row (unlike Round 5b's fixed-2-block structure, where
    // the very first jolly didn't need its own connecting gap).
    function greedyFillCount(budget: number, widths: number[]): number {
        let used = 0;
        let count = 0;
        for (const w of widths) {
            const cost = w + JOLLY_GAP_PX;
            if (used + cost > budget) break;
            used += cost;
            count++;
        }
        return count;
    }

    // Shared-budget variant for the single-row case: both pools contribute a candidate per round
    // while it still fits, naturally interleaving rather than exhausting one pool before the other.
    function greedyFillShared(budget: number, poolA: number[], poolB: number[]): {a: number; b: number} {
        let a = 0;
        let b = 0;
        let remaining = budget;
        let addedSomething = true;
        while (addedSomething && (a < poolA.length || b < poolB.length)) {
            addedSomething = false;
            if (a < poolA.length) {
                const cost = poolA[a] + JOLLY_GAP_PX;
                if (cost <= remaining) {
                    remaining -= cost;
                    a++;
                    addedSomething = true;
                }
            }
            if (b < poolB.length) {
                const cost = poolB[b] + JOLLY_GAP_PX;
                if (cost <= remaining) {
                    remaining -= cost;
                    b++;
                    addedSomething = true;
                }
            }
        }
        return {a, b};
    }

    // Single synchronous pass — no async/tick() needed for the jolly-fill count. A badge's width
    // is intrinsic (its own text + padding), unaffected by which row/block wraps it, so both
    // jolly counts can be decided correctly in one shot from the CURRENT measurements in the
    // vast majority of cases. A separate, narrowly-scoped verify+shed pass below (see
    // verifyNoWrap) catches the rare cases where a small measurement margin makes the COUNT
    // (not the row split — that's fixed by `isSingleRow`/`layoutMode`, see below) wrong.
    //
    // Round 10: `isSingleRow` is no longer decided here from a width-fit computation — it's a
    // direct, deterministic function of the externally-provided `layoutMode` prop (the picker
    // derives it), driven by the page's own `oneRow` PageToolbar threshold. This
    // was a deliberate architecture change (explicit user request): thresholds should have full
    // control over the whole row, not an autonomous content-measurement decision. Only the JOLLY
    // COUNT within whichever row-count is already fixed still comes from real measurement.
    //
    // Bounded-retry note: `layoutMode` changing swaps the {#if}/{:else} DOM branch (Svelte
    // destroys the old row structure and creates the new one), which changes presetRowRef's
    // OWN height (1 line ↔ 2 lines) — that alone re-fires the ResizeObserver almost
    // immediately. If THAT follow-up run reads coreBadgeRefs/trailingBadgeRefs before Svelte
    // has finished re-assigning bind:this to the freshly-created elements, it sees stale
    // (detached, 0-width) refs. Silently giving up in that case froze the layout forever at a
    // stale decision (confirmed via Playwright: fx page got stuck in an incorrectly-narrow
    // 2-row split even at 1400px, because every recompute attempt kept hitting this exact
    // zero-width guard and bailing without ever retrying) — so a zero-width read now retries
    // via requestAnimationFrame (bounded attempts) instead of abandoning the update entirely.
    let measureRetryCount = 0;
    const MAX_MEASURE_RETRIES = 5;

    // Bumped every time measureAndFill reaches a tentative decision — lets a verifyNoWrap()
    // chain detect it's been superseded by a newer recompute (e.g. another resize came in while
    // it was still awaiting a tick()) and bail out instead of shedding against stale state.
    let measureGeneration = 0;

    function measureAndFill() {
        if (align !== 'start' || !presetRowRef) return;
        const availableWidth = presetRowRef.getBoundingClientRect().width;

        const coreWidths = coreBadgeRefs.map((el) => el?.getBoundingClientRect().width ?? 0);
        const trailingWidths = trailingBadgeRefs.map((el) => el?.getBoundingClientRect().width ?? 0);
        const customWidth = (customEditing ? customEditRef : customPlainBtnRef)?.getBoundingClientRect().width ?? 0;
        const durationWidths = durationMeasureRefs.map((el) => el?.getBoundingClientRect().width ?? 0);
        const periodWidths = periodMeasureRefs.map((el) => el?.getBoundingClientRect().width ?? 0);

        const notReady = !availableWidth || coreWidths.some((w) => w === 0) || trailingWidths.some((w) => w === 0) || customWidth === 0 || durationWidths.some((w) => w === 0) || periodWidths.some((w) => w === 0);
        if (notReady) {
            if (measureRetryCount < MAX_MEASURE_RETRIES) {
                measureRetryCount++;
                requestAnimationFrame(() => measureAndFill());
            }
            return;
        }
        measureRetryCount = 0;

        // Baseline: core + trailing + custom rendered flat, adjacent, zero jollies — gaps
        // between EVERY pair (not a single fixed gap at one seam).
        const coreBaseWidth = sumWidths(coreWidths);
        const trailingBaseWidth = sumWidths([...trailingWidths, customWidth]);

        if (isSingleRow) {
            const baseWidth = coreBaseWidth + JOLLY_GAP_PX + trailingBaseWidth;
            const {a, b} = greedyFillShared(availableWidth - baseWidth, durationWidths, periodWidths);
            extrasToShowDuration = a;
            extrasToShowPeriod = b;
        } else {
            extrasToShowDuration = greedyFillCount(availableWidth - coreBaseWidth, durationWidths);
            extrasToShowPeriod = greedyFillCount(availableWidth - trailingBaseWidth, periodWidths);
        }

        measureGeneration++;
        void verifyNoWrap(measureGeneration);
    }

    // =========================================================================
    // Verify + shed — catches the rare case where the jolly-count math above is wrong
    // =========================================================================
    // Reported bug (confirmed via user report, Round 8): the picker rendered correctly at
    // first, then broke after a window resize and STAYED broken (never self-corrected on
    // further resizes). Root cause at the time: the greedy-fill math used REAL measured widths
    // (not estimates), but a small margin — e.g. the hidden measurement clone's minimal classes
    // vs the real badge's full class list, or JOLLY_GAP_PX=4 not exactly matching gap-1's real
    // computed pixel value — could still make it overestimate by one badge at some widths.
    //
    // Since Round 10, `isSingleRow` itself can no longer be "wrong" (it's a direct function of
    // `layoutMode`, not a measurement) — but the JOLLY COUNT within a given, already-fixed row
    // can still be off by one from the same measurement-margin issue, which is what this verify
    // pass continues to guard against: after Svelte commits the tentative decision to the DOM
    // (tick()), verify it actually rendered without an unwanted wrap — group each row's badges
    // by their shared direct parent and check they all share the same rendered `top`. If not,
    // shed the most-recently-relevant jolly badge and re-verify, bounded to the max possible
    // extras (3 duration + 3 period = 6) so this can never loop forever. Runs on EVERY recompute
    // (not just the first), so it also self-heals rather than getting stuck.
    function anyRowWrapped(container: HTMLElement): boolean {
        const rows = new Map<Element, HTMLElement[]>();
        for (const btn of container.querySelectorAll('button')) {
            const parent = btn.parentElement;
            if (!parent) continue;
            const group = rows.get(parent) ?? [];
            group.push(btn as HTMLElement);
            rows.set(parent, group);
        }
        for (const group of rows.values()) {
            if (group.length < 2) continue; // a lone badge can't "wrap" against itself
            const firstTop = group[0].getBoundingClientRect().top;
            if (group.some((b) => Math.abs(b.getBoundingClientRect().top - firstTop) > 1)) return true;
        }
        return false;
    }

    // Sheds one jolly from whichever pool currently shows more (balances the 2 pools instead of
    // fully draining one before touching the other); ties prefer duration. Returns false once
    // both pools are already at 0 (nothing left to shed — accept the wrap as a last resort).
    function shedOneJolly(): boolean {
        if (extrasToShowDuration === 0 && extrasToShowPeriod === 0) return false;
        if (extrasToShowDuration >= extrasToShowPeriod) {
            extrasToShowDuration--;
        } else {
            extrasToShowPeriod--;
        }
        return true;
    }

    async function verifyNoWrap(generation: number, attemptsLeft = 6) {
        await tick();
        if (generation !== measureGeneration) return; // superseded by a newer measureAndFill() run
        if (align !== 'start' || !presetRowRef) return;
        if (!anyRowWrapped(presetRowRef)) return; // verified — genuinely fits on one line each
        if (attemptsLeft <= 0) return; // safety valve — never loop forever
        if (!shedOneJolly()) return; // nothing left to shed
        await verifyNoWrap(generation, attemptsLeft - 1);
    }

    // Debounced re-measure on container resize — a live window drag fires the native resize
    // event continuously (many times/second), and re-measuring on every single one caused a
    // visible slowdown. Only the LAST event in a burst (~100ms of quiet) actually triggers a
    // recompute; ResizeObserver's own guaranteed initial callback still covers first mount.
    let resizeDebounceTimer: ReturnType<typeof setTimeout> | null = null;
    function scheduleMeasure() {
        if (resizeDebounceTimer) clearTimeout(resizeDebounceTimer);
        resizeDebounceTimer = setTimeout(() => {
            resizeDebounceTimer = null;
            measureRetryCount = 0; // fresh retry budget for this new trigger
            measureAndFill();
        }, 100);
    }

    $effect(() => {
        if (align !== 'start' || !presetRowRef) return;
        const ro = new ResizeObserver(() => scheduleMeasure());
        ro.observe(presetRowRef);
        return () => {
            ro.disconnect();
            if (resizeDebounceTimer) clearTimeout(resizeDebounceTimer);
        };
    });

    // Re-measure when Row 2's base content changes width for reasons the row's OWN size doesn't
    // reflect: toggling the custom-window editor, a locale switch resizing translated labels
    // (Tutti/Personalizzato), or the externally-provided `layoutMode` changing (Round 10 — e.g.
    // a live console threshold edit crossing the `oneRow` boundary, with no resize event at
    // all). Discrete, infrequent events — no debounce needed, immediate via rAF.
    $effect(() => {
        if (align !== 'start' || !presetRowRef) return;
        void customEditing;
        void $_('common.custom');
        void $_('datePicker.presets.max');
        void layoutMode;
        const raf = requestAnimationFrame(() => {
            measureRetryCount = 0; // fresh retry budget for this new trigger
            measureAndFill();
        });
        return () => cancelAnimationFrame(raf);
    });
</script>

{#snippet coreButtons()}
    {#each presets.slice(0, 6).filter(isOffered) as preset, i}
        <Button
            label={preset.label}
            size={PRESET_SIZE}
            compact
            segment
            pressed={effectivePreset === preset.key}
            bind:element={coreBadgeRefs[i]}
            onclick={() => onPreset(preset.key)}
            data-testid="date-preset-{preset.key.toLowerCase()}"
            data-active={effectivePreset === preset.key ? 'true' : 'false'}
        />
    {/each}
{/snippet}

{#snippet durationJollyButtons()}
    <!-- Duration pool (3Y/5Y/10Y) — JS-measured, never a fixed CSS breakpoint set. Fills
         leftover space in Block A only up to how many actually fit (see measureAndFill). -->
    {#each durationFillPresets.slice(0, extrasToShowDuration).filter(isOffered) as preset}
        <Button label={preset.label} size={PRESET_SIZE} compact segment pressed={effectivePreset === preset.key} onclick={() => onPreset(preset.key)} data-testid="date-preset-{preset.key.toLowerCase()}" data-active={effectivePreset === preset.key ? 'true' : 'false'} />
    {/each}
{/snippet}

{#snippet periodJollyButtons()}
    <!-- Period pool (WTD/MTD/QTD) — same idea as durationJollyButtons but for Block B. -->
    {#each periodFillPresets.slice(0, extrasToShowPeriod).filter(isOffered) as preset}
        <Button label={preset.label} size={PRESET_SIZE} compact segment pressed={effectivePreset === preset.key} onclick={() => onPreset(preset.key)} data-testid="date-preset-{preset.key.toLowerCase()}" data-active={effectivePreset === preset.key ? 'true' : 'false'} />
    {/each}
{/snippet}

{#snippet trailingButtons()}
    {#each presets.slice(6).filter(isOffered) as preset, i}
        <Button
            label={preset.label}
            size={PRESET_SIZE}
            compact
            segment
            pressed={effectivePreset === preset.key}
            bind:element={trailingBadgeRefs[i]}
            onclick={() => onPreset(preset.key)}
            data-testid="date-preset-{preset.key.toLowerCase()}"
            data-active={effectivePreset === preset.key ? 'true' : 'false'}
        />
    {/each}
{/snippet}

{#snippet customWindowArea()}
    {#if showCustomWindow}
        <CompactDurationBadge
            bind:amount={customAmount}
            bind:unit={customGranularity}
            bind:editing={customEditing}
            bind:buttonElement={customPlainBtnRef}
            bind:editorElement={customEditRef}
            active={effectivePreset === 'custom'}
            options={granularitySelectOptions}
            customLabel={$_('common.custom')}
            min={1}
            max={MAX_CUSTOM_AMOUNT}
            buttonTestId="date-preset-custom"
            amountTestId="date-range-custom-amount"
            onapply={onCustomApply}
        />
    {/if}
{/snippet}

{#if showPresets}
    <!-- align='start': JS decides ONLY isSingleRow + jolly counts (see measureAndFill) —
         the actual spreading/"giustificato" look is native CSS justify-between, applied to
         whichever real structure is rendered below. Never a fixed gap AND never a
         justify-between with just 2 fake "block" children (both tried and rejected in
         earlier rounds — see history above). -->
    <div bind:this={presetRowRef} class={align === 'start' ? 'w-full' : 'flex items-center gap-1 flex-wrap justify-center'}>
        {#if align === 'start'}
            {#if isSingleRow}
                <!-- Single row: ALL badges are direct siblings in ONE flex-wrap row — CSS
                     justify-between distributes any leftover space across every gap between
                     them, never concentrated in one seam, and genuinely spans the full
                     available width. -->
                <div class="flex items-center gap-1 flex-wrap w-full justify-between">
                    {@render coreButtons()}
                    {@render durationJollyButtons()}
                    {@render periodJollyButtons()}
                    {@render trailingButtons()}
                    {@render customWindowArea()}
                </div>
            {:else}
                <!-- Two rows: each is its OWN full-width flex-wrap row with its OWN
                     justify-between — row 1 (core+duration jolly) and row 2 (period
                     jolly+trailing+custom) each spread independently across the same full
                     width, filled only from their own pool (see measureAndFill). -->
                <div class="flex flex-col gap-1.5">
                    <div class="flex items-center gap-1 flex-wrap w-full justify-between">
                        {@render coreButtons()}
                        {@render durationJollyButtons()}
                    </div>
                    <div class="flex items-center gap-1 flex-wrap w-full justify-between">
                        {@render periodJollyButtons()}
                        {@render trailingButtons()}
                        {@render customWindowArea()}
                    </div>
                </div>
            {/if}
        {:else}
            {@render coreButtons()}
            <span class="inline-flex items-center gap-1">
                {@render trailingButtons()}
                {@render customWindowArea()}
            </span>
        {/if}
    </div>
{/if}

{#if align === 'start'}
    <!-- Hidden measurement-only clone of all 6 jolly badges — position:absolute +
         invisible keeps it OUT of normal flow/paint entirely, purely so measureAndFill()
         can read their REAL widths (not a guessed proxy). aria-hidden since it's never
         meant to be seen or interacted with. -->
    <div class="absolute invisible pointer-events-none" style="top: 0; left: 0;" aria-hidden="true">
        {#each durationFillPresets as preset, i}
            <span bind:this={durationMeasureRefs[i]} class={PRESET_MEASURE_CLASSES} inert aria-hidden="true"><span>{preset.label}</span></span>
        {/each}
        {#each periodFillPresets as preset, i}
            <span bind:this={periodMeasureRefs[i]} class={PRESET_MEASURE_CLASSES} inert aria-hidden="true"><span>{preset.label}</span></span>
        {/each}
    </div>
{/if}
