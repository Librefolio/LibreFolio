<!--
  RiskLevelNav — the way among the Risk tab's questions (release 1.5, TJ-F8), a row that sticks under the app's header.

  On a narrow tab one question shows at a time: ‹ its name › with its place, and the name opens the menu of them all, each
  with its main figures. On a wide tab every question is on the page: the row holds their short names, each goes to its
  section, and the one the reader has reached is marked. The figures and their colours come ready from `riskLevelNav.ts`;
  this component draws them and says what was chosen.
-->
<script module lang="ts">
    import type {QuestionBadge, QuestionProblem, RiskQuestionId} from './riskLevelNav';

    /** One question, as the row and the menu show it. */
    export interface RiskNavQuestion {
        id: RiskQuestionId;
        /** The whole question. */
        title: string;
        /** Its one-word name. */
        short: string;
        /** Its main figures; a question without any has a line of words instead, '' for none. */
        badges: QuestionBadge[];
        caption: string;
        problem: QuestionProblem | null;
    }
</script>

<script lang="ts">
    import {tick} from 'svelte';
    import {ChevronLeft, ChevronRight} from 'lucide-svelte';

    import Button from '$lib/components/ui/button/Button.svelte';
    import {_ as t} from '$lib/i18n';
    import {isOutsideClick} from '$lib/utils/core/clickOutside';
    import {clearOfHeader, HEADER_OFFSET_EVENT, START_GAP, watchStuck} from '$lib/utils/layout/headerOffset';
    import {revealInRow, SIDE_FADE_CLASSES, sideFade, type SideFade} from '$lib/utils/layout/sideScroll';

    import {neighbourQuestion, questionOnScreen} from './riskLevelNav';
    import RiskQuestionBadges from './RiskQuestionBadges.svelte';

    interface Props {
        questions: RiskNavQuestion[];
        narrow: boolean;
        /** Narrow: the question on screen. */
        chosen: RiskQuestionId;
        /** Wide: where a question's section starts. */
        startOf: (id: RiskQuestionId) => HTMLElement | null | undefined;
        /** A question was asked for; `under` is the room this row takes under the header, in px. */
        onpick: (id: RiskQuestionId, under: number) => void | Promise<void>;
    }

    let {questions, narrow, chosen, startOf, onpick}: Props = $props();

    let ids = $derived(questions.map((question) => question.id));
    let shown = $derived(questions.find((question) => question.id === chosen) ?? questions[0]);
    let previous = $derived(neighbourQuestion(ids, chosen, -1));
    let next = $derived(neighbourQuestion(ids, chosen, 1));
    let position = $derived($t('risk.levels.nav.position', {values: {current: ids.indexOf(chosen) + 1, total: ids.length}}));

    /** What a problem's dot says to a screen reader. */
    const problemWords = (problem: QuestionProblem): string => $t(problem === 'error' ? 'risk.levels.nav.error' : 'risk.levels.nav.warning');

    let sentinelRef = $state<HTMLDivElement | null>(null);
    let boxRef = $state<HTMLDivElement | null>(null);
    let nameRef = $state<HTMLElement>();
    let stuck = $state(false);
    let open = $state(false);
    const menuId = $props.id();

    $effect(() => (sentinelRef ? watchStuck(sentinelRef, (now) => (stuck = now)) : undefined));

    const roomUnderHeader = (): number => boxRef?.offsetHeight ?? 0;

    function pick(id: RiskQuestionId): void {
        void onpick(id, roomUnderHeader());
    }

    // ---- the menu ----
    function close(): void {
        open = false;
        nameRef?.focus({preventScroll: true});
    }

    function choose(id: RiskQuestionId): void {
        close();
        pick(id);
    }

    $effect(() => {
        if (!narrow) open = false;
    });

    $effect(() => {
        if (!open) return;
        const outside = (event: MouseEvent): void => {
            if (isOutsideClick(event.target, (element) => boxRef?.contains(element) === true && !element.hasAttribute('data-backdrop'))) open = false;
        };
        const escape = (event: KeyboardEvent): void => {
            if (event.key !== 'Escape') return;
            event.stopPropagation();
            close();
        };
        document.addEventListener('click', outside);
        document.addEventListener('keydown', escape);
        return () => {
            document.removeEventListener('click', outside);
            document.removeEventListener('keydown', escape);
        };
    });

    // ---- the bar of names ----
    let onScreen = $state<RiskQuestionId | null>(null);
    /** A name just asked for stays marked where the jump stopped: a short page may not bring its section up to the line. */
    let asked: {id: RiskQuestionId; at: number} | null = null;

    function locate(): void {
        if (asked && Math.abs(window.scrollY - asked.at) <= 1) {
            onScreen = asked.id;
            return;
        }
        asked = null;
        const starts = questions.flatMap(({id}) => {
            const start = startOf(id);
            return start ? [{id, top: start.getBoundingClientRect().top}] : [];
        });
        const atEnd = window.scrollY > 0 && window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 1;
        // The line a jump stops at, whether the header shows or not.
        onScreen = questionOnScreen(starts, clearOfHeader() + roomUnderHeader() + START_GAP + 1, atEnd);
    }

    async function go(id: RiskQuestionId): Promise<void> {
        await onpick(id, roomUnderHeader());
        asked = {id, at: window.scrollY};
        onScreen = id;
    }

    $effect(() => {
        if (narrow || !boxRef) return;
        void ids;
        let frame = 0;
        const schedule = (): void => {
            cancelAnimationFrame(frame);
            frame = requestAnimationFrame(locate);
        };
        schedule();
        const resized = new ResizeObserver(schedule);
        if (boxRef.parentElement) resized.observe(boxRef.parentElement);
        window.addEventListener('scroll', schedule, {passive: true});
        window.addEventListener('resize', schedule);
        window.addEventListener(HEADER_OFFSET_EVENT, schedule);
        return () => {
            cancelAnimationFrame(frame);
            resized.disconnect();
            window.removeEventListener('scroll', schedule);
            window.removeEventListener('resize', schedule);
            window.removeEventListener(HEADER_OFFSET_EVENT, schedule);
        };
    });

    let scrollerRef = $state<HTMLElement | null>(null);
    let names = $state<Partial<Record<RiskQuestionId, HTMLElement | null>>>({});
    let fade = $state<SideFade>('none');

    // The names that do not fit scroll inside the bar, the current one kept whole in view: on a change, a resize, a language switch.
    $effect(() => {
        const scroller = scrollerRef;
        const name = onScreen ? names[onScreen] : null;
        if (!scroller) return;
        void questions.map((question) => question.short).join('|');
        const settle = (): void => {
            if (name) revealInRow(scroller, name);
            fade = sideFade(scroller);
        };
        const resized = new ResizeObserver(settle);
        resized.observe(scroller);
        void tick().then(settle);
        return () => resized.disconnect();
    });
</script>

{#snippet dot(id: RiskQuestionId, problem: QuestionProblem)}
    <span class="size-2 shrink-0 rounded-full {problem === 'error' ? 'bg-lf-danger' : 'bg-lf-warning'}" data-testid="risk-level-nav-problem-{id}" data-problem={problem}>
        <span class="sr-only">{problemWords(problem)}</span>
    </span>
{/snippet}

<!-- Where the row would stand if it were not stuck. No margin: the panel spaces its blocks by their bottom margin. -->
<div bind:this={sentinelRef} class="mb-0 h-0" aria-hidden="true"></div>
<!-- The strip is opaque and as wide as the sections, so nothing shows through the card's corners. Over the header while the
     menu is open: its backdrop covers the whole page. Nothing changes size when it sticks. -->
<div
    bind:this={boxRef}
    class="sticky top-[var(--lf-header-offset,0px)] bg-lf-app py-1 text-lf-primary transition-[top] duration-200 motion-reduce:transition-none {open ? 'z-40' : 'z-20'}"
    data-testid="risk-level-nav"
    data-layout={narrow ? 'narrow' : 'wide'}
    data-current={(narrow ? chosen : onScreen) ?? ''}
    data-stuck={stuck ? 'true' : 'false'}
>
    {#if narrow}
        {#if open}
            <div class="fixed inset-0 bg-lf-overlay" aria-hidden="true" data-backdrop></div>
        {/if}
        <div class="relative border border-lf-subtle bg-lf-card transition-shadow motion-reduce:transition-none {open ? 'rounded-t-xl' : 'rounded-xl'} {stuck ? 'shadow-md shadow-lf-shadow' : ''}">
            <div class="flex items-center gap-1 p-1">
                <Button label={$t('risk.levels.nav.previous')} icon={ChevronLeft} display="icon" size="lg" variant="ghost-strong" disabled={previous === null} onclick={() => previous && pick(previous)} data-testid="risk-level-nav-previous" />
                <Button
                    bind:element={nameRef}
                    label="{$t('risk.levels.nav.choose')}: {shown.short}, {position}"
                    variant="ghost-strong"
                    class="min-w-0 flex-1"
                    expanded={open}
                    onclick={() => (open = !open)}
                    aria-haspopup="listbox"
                    aria-controls={open ? menuId : undefined}
                    data-testid="risk-level-nav-name"
                >
                    <span class="block text-base font-semibold leading-tight text-lf-primary" data-testid="risk-level-nav-short">{shown.short}</span>
                    <span class="block text-xs leading-tight text-lf-muted" data-testid="risk-level-nav-position">{position}</span>
                </Button>
                <Button label={$t('risk.levels.nav.next')} icon={ChevronRight} display="icon" size="lg" variant="ghost-strong" disabled={next === null} onclick={() => next && pick(next)} data-testid="risk-level-nav-next" />
            </div>
            {#if open}
                <div
                    id={menuId}
                    class="absolute -inset-x-px top-full max-h-[70dvh] divide-y divide-lf-subtle overflow-y-auto overscroll-contain rounded-b-xl border border-lf-raised bg-lf-card shadow-lg shadow-lf-shadow"
                    role="listbox"
                    aria-label={$t('risk.levels.nav.choose')}
                    data-testid="risk-level-nav-menu"
                >
                    {#each questions as question (question.id)}
                        <button
                            type="button"
                            role="option"
                            aria-selected={question.id === chosen}
                            onclick={() => choose(question.id)}
                            class="flex w-full items-center gap-2 px-3.5 py-3 text-left focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-lf-focus {question.id === chosen ? 'bg-lf-panel' : 'hover:bg-lf-hover'}"
                            data-testid="risk-level-nav-option-{question.id}"
                        >
                            <span class="min-w-0 flex-1">
                                <span class="flex items-center gap-2 text-sm font-semibold text-lf-primary">
                                    {question.title}
                                    {#if question.problem}{@render dot(question.id, question.problem)}{/if}
                                </span>
                                {#if question.badges.length > 0}
                                    <span class="mt-1.5 block"><RiskQuestionBadges badges={question.badges} testId="risk-level-nav-badges-{question.id}" /></span>
                                {:else if question.caption}
                                    <span class="mt-0.5 block text-xs text-lf-muted" data-testid="risk-level-nav-caption-{question.id}">{question.caption}</span>
                                {/if}
                            </span>
                            <ChevronRight size={16} class="shrink-0 text-lf-muted" aria-hidden="true" />
                        </button>
                    {/each}
                </div>
            {/if}
        </div>
    {:else}
        <nav class="rounded-xl border border-lf-subtle bg-lf-card transition-shadow motion-reduce:transition-none {stuck ? 'shadow-md shadow-lf-shadow' : ''}" aria-label={$t('risk.levels.nav.label')}>
            <!-- The padding keeps the names' focus ring inside the box that scrolls. -->
            <div bind:this={scrollerRef} class="overflow-x-auto p-1 [scrollbar-width:none] {SIDE_FADE_CLASSES[fade]}" onscroll={() => scrollerRef && (fade = sideFade(scrollerRef))} data-fade={fade} data-testid="risk-level-nav-scroller">
                <div class="flex w-max min-w-full gap-1">
                    {#each questions as question (question.id)}
                        <span bind:this={names[question.id]} class="border-b-2 pb-0.5 {question.id === onScreen ? 'border-lf-focus' : 'border-transparent'}">
                            <Button label={question.short} variant={question.id === onScreen ? 'ghost-strong' : 'ghost'} onclick={() => go(question.id)} aria-current={question.id === onScreen ? 'true' : 'false'} data-testid="risk-level-nav-go-{question.id}">
                                {#snippet badge()}
                                    {#if question.problem}{@render dot(question.id, question.problem)}{/if}
                                {/snippet}
                            </Button>
                        </span>
                    {/each}
                </div>
            </div>
        </nav>
    {/if}
</div>
