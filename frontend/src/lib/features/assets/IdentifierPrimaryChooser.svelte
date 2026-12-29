<!--
  IdentifierPrimaryChooser.svelte — Pick which identifier is *primary* when several
  candidates for the same structured type are in play.

  ## Why this exists

  Before this component the only choices on an identifier conflict were "replace" or
  "just assign" — both destructive, because either way one of the two codes was lost.
  The missing third outcome is the one users actually want: **keep both, choose which
  one leads**.

  The motivating case is a security bought at issue under a placement code that grants a
  hold-to-maturity bonus and, precisely because it is not meant to be traded, has no market
  price; selling it means converting into the tradeable line, which carries a different ISIN.
  (Italian retail BTPs are the case that surfaced it, but the pattern is not Italian.) In
  LibreFolio the two are one asset: the quoted code goes in `identifier_isin` — the only one
  a price provider can index, since a price *is* the last trade — and the placement code goes
  in `identifier_other`, so every future import quoting it still finds the asset.

  Nothing is lost on the pricing side: `AssetProviderAssignment` carries its own
  identifier, decoupled from `Asset.identifier_isin`. Choosing the primary is an
  *identity* decision, not a pricing one.

  ## Contract

  - N values, not just two — a unified group can carry several.
  - Every value shows **where it came from** (provider / report / already saved).
    Without the origin the user has no basis to decide.
  - The default preselects the provider's value when present: that is the quoted one.
    The typical case is therefore two clicks — open, confirm.
  - An opening line states the disagreement in plain terms before asking about it; it is
    shown only when a provider value actually sits opposite another source.
  - The issuance note appears only when it is pertinent (ISIN type, ≥ 2 values), so it is
    not a permanent wall of text.

  Callers: the import wizard (assign / create) and the provider-comparison modal.

  Svelte 5 runes, `data-testid` on every row for E2E.
-->
<script module lang="ts">
    /** Where a candidate value came from — shown as a badge next to it. */
    export type IdentifierOrigin = 'provider' | 'report' | 'stored';

    export interface IdentifierChoice {
        /** The identifier value itself (e.g. an ISIN). */
        value: string;
        /** Provenance, rendered as a badge. */
        origin: IdentifierOrigin;
        /** Optional extra context (e.g. the file name the value came from). */
        detail?: string;
    }
</script>

<script lang="ts">
    import {Info} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';

    interface Props {
        /** Candidate values. Duplicates (case-insensitive) are collapsed. */
        choices: IdentifierChoice[];
        /** Asset name, shown in the question. */
        assetName: string;
        /** Human label of the identifier type (e.g. "ISIN", "Ticker"). */
        typeLabel?: string;
        /** True when the values are ISINs — enables the placement-code explanation. */
        isIsin?: boolean;
        /** Human name of the provider that proposed a value, for the opening line. */
        providerName?: string;
        /** Currently selected primary value (bindable). */
        primary?: string | null;
        /** Test id prefix. */
        testid?: string;
        /** Fired whenever the selection changes, with the primary and the leftovers. */
        onchange?: (primary: string, alternates: string[]) => void;
    }

    let {choices, assetName, typeLabel, isIsin = false, providerName, primary = $bindable(null), testid = 'identifier-primary-chooser', onchange}: Props = $props();

    /**
     * Collapse duplicates case-insensitively, keeping the strongest provenance.
     *
     * The same code legitimately arrives from two sources at once (the provider returns
     * what the report already said); showing it twice would be noise, and the provider
     * label is the more informative of the two.
     */
    const ORIGIN_RANK: Record<IdentifierOrigin, number> = {provider: 0, report: 1, stored: 2};

    let uniqueChoices = $derived.by<IdentifierChoice[]>(() => {
        const byValue = new Map<string, IdentifierChoice>();
        for (const c of choices) {
            const key = (c.value ?? '').trim().toUpperCase();
            if (key === '') continue;
            const existing = byValue.get(key);
            if (!existing) {
                byValue.set(key, {...c, value: c.value.trim()});
                continue;
            }
            if (ORIGIN_RANK[c.origin] < ORIGIN_RANK[existing.origin]) {
                byValue.set(key, {...c, value: existing.value});
            }
        }
        return [...byValue.values()];
    });

    /** The provider's value is the quoted one, so it is the safest default. */
    let defaultPrimary = $derived(uniqueChoices.find((c) => c.origin === 'provider')?.value ?? uniqueChoices.find((c) => c.origin === 'stored')?.value ?? uniqueChoices[0]?.value ?? null);

    $effect(() => {
        // Seed (or repair) the selection when the candidate list changes underneath us.
        const valid = uniqueChoices.some((c) => c.value === primary);
        if (!valid && defaultPrimary) {
            primary = defaultPrimary;
            onchange?.(defaultPrimary, alternatesFor(defaultPrimary));
        }
    });

    function alternatesFor(selected: string): string[] {
        return uniqueChoices.filter((c) => c.value !== selected).map((c) => c.value);
    }

    /** Everything that is not primary becomes an alternate — that is the whole point. */
    let alternates = $derived(primary ? alternatesFor(primary) : []);

    /** An alternate keeps the colour of where it came from, so the badge stays readable. */
    function originOf(value: string): IdentifierOrigin {
        return uniqueChoices.find((c) => c.value === value)?.origin ?? 'report';
    }

    function select(value: string): void {
        primary = value;
        onchange?.(value, alternatesFor(value));
    }

    function originLabel(origin: IdentifierOrigin): string {
        if (origin === 'provider') return $t('assets.identifiers.primaryChooser.originProvider');
        if (origin === 'report') return $t('assets.identifiers.primaryChooser.originReport');
        return $t('assets.identifiers.primaryChooser.originStored');
    }

    /**
     * Colour ranks the *authority* of a source, not its novelty: the provider is the only
     * origin that comes with a price feed behind it, so it gets the loudest badge. What the
     * archive already holds keeps the brand colour — it is yours. The report is plain: it is a
     * document, informative but mute. The brand badge writes in the primary text wherever a
     * second surface lies under its tint, since the link's colour fades there: on the `chosen`
     * row, tinted as the badge is, and on another `row` under the pointer.
     */
    function originClass(origin: IdentifierOrigin, on: 'card' | 'row' | 'chosen' = 'card'): string {
        /* colour: closest role, to review: provider = info tint, stored = selected tint with link text (brand), report = neutral chip */
        if (origin === 'provider') return 'bg-lf-info-soft text-lf-info-on-soft';
        if (origin === 'stored') return on === 'chosen' ? 'bg-lf-selected text-lf-primary' : on === 'row' ? 'bg-lf-selected text-lf-link group-hover/choice:text-lf-primary' : 'bg-lf-selected text-lf-link';
        return 'bg-lf-neutral text-lf-secondary';
    }

    /**
     * One factual line before the question: *why* there is something to decide at all.
     * Only shown when a provider value actually sits opposite something else — otherwise the
     * disagreement it describes does not exist.
     */
    let preamble = $derived.by<string | null>(() => {
        const fromProvider = uniqueChoices.some((c) => c.origin === 'provider');
        const others = uniqueChoices.filter((c) => c.origin !== 'provider');
        if (!fromProvider || others.length === 0) return null;
        const values = {
            provider: providerName?.trim() || $t('assets.identifiers.primaryChooser.providerGeneric'),
            type: typeLabel || $t('assets.identifiers.primaryChooser.typeGeneric'),
        };
        const key = others.some((c) => c.origin === 'report') ? 'preambleReport' : 'preambleStored';
        return $t(`assets.identifiers.primaryChooser.${key}`, {values});
    });

    let title = $derived(typeLabel ? $t('assets.identifiers.primaryChooser.title', {values: {type: typeLabel, asset: assetName}}) : $t('assets.identifiers.primaryChooser.titleGeneric', {values: {asset: assetName}}));

    /** Only worth explaining when there is an actual ISIN choice to make. */
    let showIssuanceNote = $derived(isIsin && uniqueChoices.length >= 2);

    /**
     * Render `**bold**` segments from the translated note without `{@html}`.
     * The note is the one place where emphasis carries the recommendation.
     */
    let issuanceNoteParts = $derived.by<Array<{text: string; bold: boolean}>>(() => {
        const raw = $t('assets.identifiers.primaryChooser.issuanceNote');
        return raw.split(/\*\*(.+?)\*\*/g).map((segment, i) => ({text: segment, bold: i % 2 === 1}));
    });
</script>

<div data-testid={testid} class="space-y-3">
    {#if preamble}
        <p data-testid="{testid}-preamble" class="text-xs text-lf-secondary">{preamble}</p>
    {/if}
    <p class="text-sm font-medium text-lf-primary">{title}</p>

    <div class="space-y-1.5" role="radiogroup" aria-label={title}>
        {#each uniqueChoices as choice (choice.value)}
            <button
                type="button"
                role="radio"
                aria-checked={primary === choice.value}
                data-testid="{testid}-option-{choice.value}"
                class="group/choice w-full flex items-center gap-2.5 px-3 py-2 rounded-lg border text-left transition-colors {primary === choice.value ? 'border-lf-focus bg-lf-selected' : 'border-lf-subtle hover:border-lf-input-hover hover:bg-lf-hover'}"
                onclick={() => select(choice.value)}
            >
                <span class="shrink-0 w-4 h-4 rounded-full border-2 flex items-center justify-center {primary === choice.value ? 'border-lf-checked' : 'border-lf-input'}">
                    {#if primary === choice.value}
                        <span class="w-2 h-2 rounded-full bg-lf-checked"></span>
                    {/if}
                </span>
                <span class="font-mono text-sm text-lf-primary truncate">{choice.value}</span>
                <span class="shrink-0 ml-auto text-[10px] px-1.5 py-0.5 rounded font-medium {originClass(choice.origin, primary === choice.value ? 'chosen' : 'row')}">
                    {originLabel(choice.origin)}
                </span>
            </button>
            {#if choice.detail}
                <p class="pl-9 -mt-0.5 text-[11px] text-lf-muted truncate">{choice.detail}</p>
            {/if}
        {/each}
    </div>

    <p class="text-xs text-lf-secondary">{$t('assets.identifiers.primaryChooser.hint')}</p>

    {#if alternates.length > 0}
        <div data-testid="{testid}-alternates" class="flex flex-wrap items-center gap-1.5 text-xs text-lf-muted">
            <span class="font-medium">{$t('assets.identifiers.primaryChooser.keepAlternates')}</span>
            {#each alternates as value (value)}
                <span class="font-mono text-[11px] px-1.5 py-0.5 rounded {originClass(originOf(value))}">{value}</span>
            {/each}
        </div>
    {/if}

    {#if showIssuanceNote}
        <div data-testid="{testid}-issuance-note" class="flex gap-2 p-2.5 rounded-lg bg-lf-info-soft text-[11px] leading-relaxed text-lf-info-on-soft">
            <Info class="w-3.5 h-3.5 shrink-0 mt-0.5" />
            <p>
                {#each issuanceNoteParts as part, i (i)}{#if part.bold}<strong>{part.text}</strong>{:else}{part.text}{/if}{/each}
            </p>
        </div>
    {/if}
</div>
