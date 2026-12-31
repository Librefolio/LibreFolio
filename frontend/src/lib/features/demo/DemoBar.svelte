<!--
  The static demo's bar (SD-3), above the whole app: what the demo is, how to install the app, and, in amber, what the
  demo could not do with the last thing asked (`demoNotice.ts`). Only the demo build asks for this file.

  - It reads the notice from `globalThis.__lfDemo` and follows the window event; when the page changes it takes the
    notices away, before the next page asks anything.
  - When the notice changes it gives the app the signal of «Aggiorna»: what the app holds stays on screen, and is asked
    again at the next choice. The first script sees only what is asked, so a page drawn again from the app's memory would
    keep a notice no longer true, or lack one.
  - The green button is there only when `/demo/links.json`, published beside the demo, gives `{"cloud": "https://…"}`: it
    can be turned on without recording again. Without it the bar is the one of a single link.
  - With the button, below 1024 px the short sentence takes the place of the one with the day; on a phone the two choices
    have a row of their own, and under a notice the button leaves its place to the notice.
  - While it is on screen `<html>` carries `lf-demo-bar` and `--lf-demo-bar` (its height), and the style below moves
    what starts at the top of the screen under it. Those rules travel with this file, so no other build has them.
-->
<script lang="ts">
    import {onMount} from 'svelte';
    import {onNavigate} from '$app/navigation';
    import {BookOpen, Info} from 'lucide-svelte';
    import {buttonClasses} from '$lib/components/ui/button/buttonClasses';
    import {_} from '$lib/i18n';
    import {currentLanguage} from '$lib/stores/app/language';
    import {uiLocale} from '$lib/stores/app/uiLocale';
    import {requestPortfolioRefresh} from '$lib/stores/portfolio/portfolioMutation';
    import {clearAssetPageAnswers, fxSignalAnswers} from '$lib/stores/signalResultCache';
    import {docsUrl} from '$lib/utils/docs/docsUrl';
    import {PUBLIC_PROJECT_URL} from '$lib/features/support/supportLinks';
    import {DEMO_NOTICE_EVENT, type DemoNotice, type DemoNotices} from './demoNotice';
    import {demoBarText, writeMessage, type BarMessage} from './demoBarText';

    const LINKS_FILE = '/demo/links.json';
    const LINK = 'inline-flex items-center gap-1 whitespace-nowrap rounded-sm font-semibold text-lf-link underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-lf-focus';

    // What the demo's first script left on the page. Read here, never imported: that script is another bundle.
    const demo = globalThis as unknown as {__lfDemo?: Partial<DemoNotices>; __LF_DEMO_MANIFEST__?: {recordedOn?: string}};

    let notice = $state<DemoNotice | null>(null);
    let cloudUrl = $state<string | null>(null);
    let bar: HTMLElement;

    const text = $derived(demoBarText(notice, demo.__LF_DEMO_MANIFEST__?.recordedOn, uiLocale()));
    // The demo's site has no guide of its own: the link goes to the public one, in the interface's language.
    const installUrl = $derived(docsUrl('/mkdocs/user/installation/', $currentLanguage).replace('/mkdocs/', PUBLIC_PROJECT_URL));

    const say = (message: BarMessage) => writeMessage(message, $_);
    // At rest the sentence the sidebar already says follows: not advice. A notice may be one sentence only: no line under it.
    const sentence = $derived([text.body ? say(text.body) : '', notice ? '' : $_('legal.disclaimerShort')].join(' ').trim());

    // Beside the button there is no room for the day, but on a wide screen: its place is the period's own field.
    const short = $derived(cloudUrl && !notice ? `${$_('demoBar.simulated')} ${$_('legal.disclaimerShort')}` : '');

    /** Every answer the app holds is old: at once, because a new page asks right after the notices are taken away. */
    function askAgain(): void {
        requestPortfolioRefresh();
        // The indicators of the two detail pages do not listen to that signal.
        clearAssetPageAnswers();
        fxSignalAnswers.clear();
    }

    onNavigate((navigation) => {
        // A period or a filter kept in the address is the same page: its notice stays.
        if (navigation.from && navigation.to && navigation.from.url.pathname !== navigation.to.url.pathname) demo.__lfDemo?.clearNotices?.();
    });

    async function readLinks(): Promise<void> {
        try {
            const answer = await fetch(LINKS_FILE, {cache: 'no-cache'});
            const cloud = answer.ok ? ((await answer.json()) as {cloud?: unknown}).cloud : null;
            if (typeof cloud === 'string' && cloud.startsWith('https://')) cloudUrl = cloud;
        } catch {
            // No file, or a page in its place: there is no button to show.
        }
    }

    onMount(() => {
        const follow = (event: Event) => {
            notice = (event as CustomEvent<DemoNotice | null>).detail ?? null;
            askAgain();
        };
        window.addEventListener(DEMO_NOTICE_EVENT, follow);
        notice = demo.__lfDemo?.notice ?? null;
        if (notice) askAgain();
        void readLinks();

        const root = document.documentElement;
        const publish = () => root.style.setProperty('--lf-demo-bar', `${bar.offsetHeight}px`);
        const observer = typeof ResizeObserver === 'undefined' ? null : new ResizeObserver(publish);
        observer?.observe(bar);
        publish();
        root.classList.add('lf-demo-bar');

        return () => {
            window.removeEventListener(DEMO_NOTICE_EVENT, follow);
            observer?.disconnect();
            root.classList.remove('lf-demo-bar');
            root.style.removeProperty('--lf-demo-bar');
        };
    });
</script>

<!-- The room of the bar in the page: the bar itself is fixed, so a modal's scroll lock does not carry it away. -->
<div style="height: var(--lf-demo-bar, 2.25rem)" aria-hidden="true"></div>

<div
    bind:this={bar}
    class="fixed inset-x-0 top-0 z-40 flex flex-wrap items-center gap-x-3.5 gap-y-1 border-b px-2.5 py-1.5 text-xs sm:flex-nowrap sm:px-4 sm:text-[13px] {notice ? 'border-lf-warning-line bg-lf-warning-soft text-lf-warning-on-soft' : 'border-lf-info-line bg-lf-info-soft text-lf-info-on-soft'}"
    role="region"
    aria-label={$_('demoBar.region')}
    aria-live="polite"
    data-testid="demo-bar"
    data-state={notice?.kind ?? 'normal'}
>
    <Info class="hidden h-4 w-4 shrink-0 sm:block" aria-hidden="true" />
    <!-- On a phone the bold sentence and the link share the first line, and the second sentence goes under both; with the button too, one line each. -->
    <div class="contents sm:flex sm:min-w-0 sm:flex-1 sm:flex-wrap sm:items-baseline sm:gap-x-2.5">
        <strong class="min-w-0 {short ? 'basis-full sm:basis-auto' : 'flex-1'} text-[13px] sm:flex-none sm:text-sm" data-testid="demo-bar-title">{say(text.title)}</strong>
        {#if sentence}
            <span class="order-2 basis-full sm:basis-auto {short ? 'max-lg:hidden' : ''}" data-testid="demo-bar-body">{sentence}</span>
        {/if}
        {#if short}
            <span class="order-2 basis-full sm:basis-auto lg:hidden" data-testid="demo-bar-short">{short}</span>
        {/if}
    </div>
    <div class="flex shrink-0 items-center gap-3.5 {short ? 'order-3 basis-full justify-between sm:order-none sm:basis-auto' : ''}">
        <a class={LINK} href={installUrl} target="_blank" rel="noopener noreferrer" data-testid="demo-bar-install">
            <BookOpen class="h-3.5 w-3.5" aria-hidden="true" />
            {$_('demoBar.install')}
            <span class="sr-only">({$_('demoBar.newTab')})</span>
        </a>
        {#if cloudUrl}
            <a class="{buttonClasses({variant: 'primary', size: 'sm'})} {notice ? 'max-sm:hidden' : ''}" href={cloudUrl} target="_blank" rel="noopener noreferrer" data-testid="demo-bar-cloud">
                <!-- The logo on its tile, as in the side menu. -->
                <span class="mr-1 flex h-4.5 w-4.5 items-center justify-center rounded-sm bg-lf-logo p-px"><img src="/logo.png" alt="" class="max-h-full max-w-full object-contain" /></span>
                {$_('demoBar.cloud')}
                <span class="sr-only">({$_('demoBar.cloudNewTab')})</span>
            </a>
        {/if}
    </div>
</div>

<style>
    :global(html.lf-demo-bar) {
        scroll-padding-top: var(--lf-demo-bar);
    }
    :global(html.lf-demo-bar [data-testid='app-header']) {
        top: var(--lf-demo-bar);
    }
    /* The side menu, and on a phone its backdrop. */
    :global(html.lf-demo-bar [data-testid='app-shell'] > nav) {
        top: var(--lf-demo-bar);
        bottom: 0;
        height: auto;
    }
    :global(html.lf-demo-bar [data-testid='app-shell'] > [role='button']) {
        top: var(--lf-demo-bar);
    }
    /* A page as tall as the screen does not scroll because of the bar. */
    :global(html.lf-demo-bar [data-testid='app-shell'] > .min-h-screen) {
        min-height: calc(100vh - var(--lf-demo-bar));
    }
    :global(html.lf-demo-bar [data-testid='toast-region']) {
        top: calc(var(--lf-demo-bar) + 1rem);
    }
    /* A dialog taller than what is left scrolls, its top in reach: its own heights stay as they are. */
    :global(html.lf-demo-bar .modal-backdrop) {
        top: var(--lf-demo-bar);
        overflow-y: auto;
        align-items: safe center;
    }
    /* The settings' category menu and the Risk tab's questions stick under the header, which now sticks under the bar. */
    :global(html.lf-demo-bar [data-testid$='-mobile-category-box']),
    :global(html.lf-demo-bar [data-testid='risk-level-nav']) {
        top: calc(var(--lf-demo-bar) + var(--lf-header-offset, 0px));
    }
    :global(html.lf-demo-bar [data-testid$='-category-nav']) {
        top: calc(var(--lf-demo-bar) + var(--lf-header-offset, 0px) + 1rem);
        max-height: calc(100dvh - var(--lf-demo-bar) - var(--lf-header-offset, 0px) - 2rem);
    }
</style>
