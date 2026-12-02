<script lang="ts">
    import {onDestroy, tick, untrack} from 'svelte';
    import {get} from 'svelte/store';
    import {Brain, LoaderCircle} from 'lucide-svelte';

    import {clientSessionUserId, getClientSessionGeneration, getClientSessionUserId, isClientSessionCurrent} from '$lib/stores/app/clientSession';
    import {currentLanguage} from '$lib/stores/app/language';
    import {getFixedDropdownPosition} from '$lib/utils/layout/dropdownPosition';

    import ConfirmModal from '$lib/components/ui/modals/ConfirmModal.svelte';

    import AiExportOptionsPanel from './AiExportOptionsPanel.svelte';
    import {AiExportClipboardUnavailableError, writePreparedAiExport, type AiExportStep, type PreparedAiExport} from './aiExportClipboard';
    import {loadAiExportMemory, saveAiExportMemory, type AiExportMemoryKey} from './aiExportMemory';
    import {aiExportOptionsFingerprint, areAiExportOptionsEqual, estimateAiExportTokenSeverity, type AiExportOptionsPanelLabels, type AiExportOptionsSelection} from './aiExportOptions';
    import type {AiExportCatalogCompatibilityResult} from './catalog/compatibility';
    import type {AiExportDomain, AiExportSelectionId} from './catalog/shared';
    import {aiExportResponseLanguageFromLocale} from './ui';
    import {uiLocale} from '$lib/stores/app/uiLocale';

    /** The acceptance notice (78 R1); the third line is split around its bold opening. */
    export interface AiExportAcceptanceLabels {
        readonly title: string;
        readonly line1: string;
        readonly line2: string;
        readonly line3Before: string;
        readonly line3Strong: string;
        readonly line3After: string;
        readonly accept: string;
        readonly cancel: string;
    }

    export interface AiExportMenuLabels {
        readonly triggerLabel: string;
        readonly panelLabel: string;
        readonly acceptance: AiExportAcceptanceLabels;
        readonly options: AiExportOptionsPanelLabels;
    }

    interface Props {
        domain: AiExportDomain;
        compatibility: AiExportCatalogCompatibilityResult;
        memoryKey: AiExportMemoryKey;
        defaultSelectionId: AiExportSelectionId;
        disabled?: boolean;
        labels: AiExportMenuLabels;
        align?: 'start' | 'end';
        showLabel?: boolean;
        /** `onstep` is told when a step of the preparation begins, for the progress the menu shows. */
        onprepare: (options: AiExportOptionsSelection, onstep: (step: AiExportStep) => void) => Promise<PreparedAiExport>;
        oncopied: (result: PreparedAiExport) => void;
        onerror: (error: unknown) => void;
    }

    interface PreparationContext {
        readonly contextEpoch: number;
        readonly operationId: number;
        readonly sessionGeneration: number;
        readonly sessionUserId: string | null;
        readonly memoryKey: AiExportMemoryKey;
        readonly optionsFingerprint: string;
    }

    let {domain, compatibility, memoryKey, defaultSelectionId, disabled = false, labels, align = 'end', showLabel = true, onprepare, oncopied, onerror}: Props = $props();

    const componentId = $props.id();
    const panelId = `${componentId}-panel`;
    let open = $state(false);
    let loading = $state(false);
    let triggerEl = $state<HTMLButtonElement | null>(null);
    let panelEl = $state<HTMLDivElement | null>(null);
    let position = $state({left: 8, top: 8});
    let activeMemoryKey = $state<AiExportMemoryKey>(untrack(() => memoryKey));
    let activeSessionUserId = $state<string | null>(untrack(getClientSessionUserId));
    let responseLanguage = $derived(aiExportResponseLanguageFromLocale($currentLanguage));
    let memory = $state(
        untrack(() =>
            loadAiExportMemory({
                memoryKey: activeMemoryKey,
                domain,
                compatibility,
                responseLanguage: aiExportResponseLanguageFromLocale(get(currentLanguage)),
                defaultSelectionId,
            }),
        ),
    );
    let draft = $state<AiExportOptionsSelection>(memory.options);
    let draftUserNotes = $state(memory.userNotesDraft);
    let copyAnywayFingerprint = $state<string | undefined>(memory.copyAnywayFingerprint);
    let pending = $state<PreparedAiExport | undefined>(undefined);
    let pendingContext = $state<PreparationContext | undefined>(undefined);
    /** The browser refused to copy `pending`: it waits for the user's press («Copy the ready text»), with no new request. */
    let copyRefused = $state(false);
    let step = $state<AiExportStep | undefined>(undefined);
    let catalogSignature = $state('');
    let draftRevision = $state(0);
    /** The options of a press waiting for the acceptance notice (78 R1); the notice is open while this is set. */
    let awaitingAcceptance = $state<AiExportOptionsSelection | undefined>(undefined);
    let contextEpoch = 0;
    let nextOperationId = 0;
    let activeOperationId: number | undefined;

    function portalToBody(node: HTMLElement) {
        document.body.appendChild(node);
        return {
            destroy() {
                if (node.parentNode === document.body) node.remove();
            },
        };
    }

    function loadDraft(key: AiExportMemoryKey) {
        contextEpoch += 1;
        activeOperationId = undefined;
        loading = false;
        const loaded = loadAiExportMemory({memoryKey: key, domain, compatibility, responseLanguage, defaultSelectionId});
        draft = loaded.options;
        draftUserNotes = loaded.userNotesDraft;
        copyAnywayFingerprint = loaded.copyAnywayFingerprint;
        pending = undefined;
        pendingContext = undefined;
        copyRefused = false;
        step = undefined;
        draftRevision += 1;
    }

    function saveDraft(options: AiExportOptionsSelection, overrideFingerprint = copyAnywayFingerprint, notesDraft = draftUserNotes) {
        const normalized = {...options, responseLanguage};
        if (!areAiExportOptionsEqual(draft, normalized)) draft = normalized;
        draftUserNotes = notesDraft;
        copyAnywayFingerprint = overrideFingerprint;
        if (getClientSessionUserId() !== activeSessionUserId) return;
        saveAiExportMemory({memoryKey: activeMemoryKey, options: normalized, userNotesDraft: notesDraft, copyAnywayFingerprint});
    }

    function handleDraftChange(options: AiExportOptionsSelection, notesDraft: string) {
        saveDraft(options, copyAnywayFingerprint, notesDraft);
        if (pendingContext && pendingContext.optionsFingerprint !== aiExportOptionsFingerprint(options)) {
            contextEpoch += 1;
            activeOperationId = undefined;
            loading = false;
            pending = undefined;
            pendingContext = undefined;
            copyRefused = false;
            step = undefined;
        }
    }

    async function reposition() {
        await tick();
        if (open) position = getFixedDropdownPosition(triggerEl, panelEl, align);
    }

    async function openMenu() {
        if (disabled || loading) return;
        loadDraft(activeMemoryKey);
        open = true;
        await reposition();
        panelEl?.querySelector<HTMLElement>('[data-testid="ai-export-selection-button"]')?.focus();
    }

    function closeMenu() {
        contextEpoch += 1;
        activeOperationId = undefined;
        loading = false;
        open = false;
        awaitingAcceptance = undefined;
        pending = undefined;
        pendingContext = undefined;
        copyRefused = false;
        step = undefined;
        triggerEl?.focus();
    }

    function capturePreparationContext(options: AiExportOptionsSelection): PreparationContext {
        const operationId = ++nextOperationId;
        activeOperationId = operationId;
        return {
            contextEpoch,
            operationId,
            sessionGeneration: getClientSessionGeneration(),
            sessionUserId: activeSessionUserId,
            memoryKey: activeMemoryKey,
            optionsFingerprint: aiExportOptionsFingerprint(options),
        };
    }

    function isPreparationContextCurrent(context: PreparationContext): boolean {
        return (
            context.contextEpoch === contextEpoch &&
            context.operationId === activeOperationId &&
            isClientSessionCurrent(context.sessionGeneration) &&
            activeSessionUserId === context.sessionUserId &&
            activeMemoryKey === context.memoryKey &&
            aiExportOptionsFingerprint(draft) === context.optionsFingerprint
        );
    }

    async function copyPrepared(result: PreparedAiExport, rememberOverride: boolean, context: PreparationContext) {
        if (!isPreparationContextCurrent(context)) return;
        step = 'copy';
        copyRefused = false;
        try {
            await writePreparedAiExport(result);
        } catch (error) {
            // The text stays ready: a press of the user's copies it, and nothing is computed again
            if (error instanceof AiExportClipboardUnavailableError && isPreparationContextCurrent(context)) copyRefused = true;
            throw error;
        }
        if (!isPreparationContextCurrent(context)) return;
        saveDraft(result.options, rememberOverride ? result.optionsFingerprint : copyAnywayFingerprint);
        oncopied(result);
        closeMenu();
    }

    async function prepare(options: AiExportOptionsSelection) {
        if (loading) return;
        loading = true;
        pending = undefined;
        pendingContext = undefined;
        copyRefused = false;
        step = undefined;
        saveDraft(options);
        const context = capturePreparationContext({...options, responseLanguage});
        pendingContext = context;
        try {
            const result = await onprepare({...options, responseLanguage}, (current) => {
                if (isPreparationContextCurrent(context)) step = current;
            });
            if (!isPreparationContextCurrent(context)) return;
            pending = result;
            const severity = estimateAiExportTokenSeverity(result.stats.finalPrompt.estimatedTokens);
            if (severity === 'normal' || copyAnywayFingerprint === result.optionsFingerprint) await copyPrepared(result, false, context);
        } catch (error) {
            if (isPreparationContextCurrent(context)) onerror(error);
            // A refused copy keeps the prepared text and its context (TL 25/11): «Copy the ready text» needs both
            if (context.operationId === activeOperationId && !copyRefused) pendingContext = undefined;
        } finally {
            if (context.operationId === activeOperationId) {
                loading = false;
                step = undefined;
                if (pendingContext?.operationId !== context.operationId) activeOperationId = undefined;
            }
        }
    }

    /** Whether the selection asks the user to accept the notice first: the catalogue's flag, on analyses only. */
    function requiresAcceptance(options: AiExportOptionsSelection): boolean {
        const selection = compatibility.selections.find((candidate) => candidate.kind === options.selectionKind && candidate.id === options.selectionId);
        return selection?.entry.kind === 'analysis' && selection.entry.requires_acceptance === true;
    }

    /**
     * The panel's press (78 R1). A flagged analysis waits for the notice: nothing is requested until the user accepts.
     * The acceptance covers what follows from this press while the menu stays open («Use Compact», «Copy anyway», «Copy
     * the ready text» call `prepare` and `copyAnyway` directly); a new press asks again. Nothing is remembered.
     */
    function requestPrepare(options: AiExportOptionsSelection) {
        if (loading) return;
        if (requiresAcceptance(options)) {
            awaitingAcceptance = options;
            return;
        }
        void prepare(options);
    }

    function acceptNotice() {
        const options = awaitingAcceptance;
        awaitingAcceptance = undefined;
        if (options) void prepare(options);
    }

    function declineNotice() {
        awaitingAcceptance = undefined;
    }

    async function copyAnyway() {
        if (!pending || !pendingContext || loading) return;
        const context = pendingContext;
        if (!isPreparationContextCurrent(context)) return;
        loading = true;
        try {
            // «Copy anyway» remembers the choice for these options; «Copy the ready text» of a normal-size text has nothing to remember
            await copyPrepared(pending, estimateAiExportTokenSeverity(pending.stats.finalPrompt.estimatedTokens) !== 'normal', context);
        } catch (error) {
            if (isPreparationContextCurrent(context)) onerror(error);
        } finally {
            if (context.operationId === activeOperationId) {
                loading = false;
                step = undefined;
            }
        }
    }

    $effect(() => {
        const key = memoryKey;
        if (key !== activeMemoryKey) {
            activeMemoryKey = key;
            if (open) closeMenu();
            loadDraft(key);
        }
    });

    onDestroy(() => {
        contextEpoch += 1;
        activeOperationId = undefined;
    });

    $effect(() => {
        const userId = $clientSessionUserId;
        if (userId !== activeSessionUserId) {
            activeSessionUserId = userId;
            loadDraft(activeMemoryKey);
        }
    });

    $effect(() => {
        const signature = compatibility.selections.map((selection) => `${selection.kind}:${selection.id}:${selection.version}`).join('|');
        if (signature !== catalogSignature) {
            catalogSignature = signature;
            loadDraft(activeMemoryKey);
        }
    });

    $effect(() => {
        // 78 R1: while the notice is open it owns the pointer and Escape; the menu waits under it
        if (!open || awaitingAcceptance) return;
        const pointer = (event: PointerEvent) => {
            const path = event.composedPath();
            const portal = event.target instanceof Element ? event.target.closest('[data-simpleselect-dropdown]') : null;
            if (!(triggerEl && path.includes(triggerEl)) && !(panelEl && path.includes(panelEl)) && !portal) closeMenu();
        };
        const keyboard = (event: KeyboardEvent) => {
            if (event.key !== 'Escape') return;
            // This Escape is the menu's: it must not go on to close the layer under it (C-12).
            event.stopPropagation();
            closeMenu();
        };
        document.addEventListener('pointerdown', pointer, true);
        document.addEventListener('keydown', keyboard, true);
        return () => {
            document.removeEventListener('pointerdown', pointer, true);
            document.removeEventListener('keydown', keyboard, true);
        };
    });

    $effect(() => {
        if (!open) return;

        const handleViewportChange = () => void reposition();
        window.addEventListener('resize', handleViewportChange);
        window.addEventListener('scroll', handleViewportChange, true);

        const observer =
            typeof ResizeObserver !== 'undefined' && panelEl
                ? new ResizeObserver(() => {
                      void reposition();
                  })
                : undefined;
        if (panelEl) observer?.observe(panelEl);

        return () => {
            window.removeEventListener('resize', handleViewportChange);
            window.removeEventListener('scroll', handleViewportChange, true);
            observer?.disconnect();
        };
    });
</script>

<button
    bind:this={triggerEl}
    type="button"
    disabled={disabled || loading}
    aria-busy={loading}
    aria-expanded={open}
    aria-controls={panelId}
    aria-haspopup="dialog"
    aria-label={labels.triggerLabel}
    class="flex items-center justify-center gap-1.5 rounded-lg border border-lf-subtle bg-lf-card px-2.5 py-1.5 text-xs font-medium text-lf-secondary transition-colors hover:bg-lf-hover disabled:cursor-not-allowed disabled:opacity-50"
    onclick={() => (open ? closeMenu() : void openMenu())}
    data-testid="ai-export-button"
>
    {#if loading}<LoaderCircle size={14} class="animate-spin" />{:else}<Brain size={14} />{/if}
    {#if showLabel}<span>{labels.triggerLabel}</span>{/if}
</button>

{#if open}
    <div
        use:portalToBody
        bind:this={panelEl}
        id={panelId}
        role="dialog"
        aria-label={labels.panelLabel}
        tabindex="-1"
        class="fixed z-[9000] max-h-[calc(100vh-1rem)] w-[30rem] max-w-[calc(100vw-1rem)] overflow-y-auto rounded-xl border border-lf-raised bg-lf-card text-lf-primary shadow-xl shadow-lf-shadow outline-none"
        style:left={`${position.left}px`}
        style:top={`${position.top}px`}
        data-testid="ai-export-menu-panel"
    >
        {#key draftRevision}
            <AiExportOptionsPanel
                {domain}
                {compatibility}
                initialOptions={draft}
                initialUserNotes={draftUserNotes}
                {responseLanguage}
                {pending}
                {copyRefused}
                {step}
                {disabled}
                {loading}
                labels={labels.options}
                locale={uiLocale()}
                onprepare={requestPrepare}
                oncopyanyway={() => void copyAnyway()}
                onusecompact={(options) => void prepare(options)}
                ondraftchange={handleDraftChange}
            />
        {/key}
    </div>
{/if}

{#if awaitingAcceptance}
    <!-- 78 R1: above the menu's panel (z-index 9000); the focus starts on the notice, never on «Accept» -->
    <ConfirmModal open warning zIndex={9100} testId="ai-export-acceptance-modal" title={labels.acceptance.title} message={labels.acceptance.line1} confirmText={labels.acceptance.accept} cancelText={labels.acceptance.cancel} onConfirm={acceptNotice} onCancel={declineNotice}>
        {#snippet details()}
            <!-- The three lines weigh the same: the second and the third take the message's look, not the muted description's -->
            <p class="mt-2 leading-relaxed text-lf-secondary" data-testid="ai-export-acceptance-line2">{labels.acceptance.line2}</p>
            <p class="mt-2 leading-relaxed text-lf-secondary" data-testid="ai-export-acceptance-line3">
                {labels.acceptance.line3Before}<strong class="font-semibold text-lf-primary">{labels.acceptance.line3Strong}</strong>{labels.acceptance.line3After}
            </p>
        {/snippet}
    </ConfirmModal>
{/if}
