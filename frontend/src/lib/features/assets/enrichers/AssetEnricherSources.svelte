<!--
  AssetEnricherSources — the asset's enrichers in their priority order, each with a link to its page on the source for
  this asset (82 ENR-LINK): the user checks a value against the source by eye, as the price provider's badge does.

  - `enrichers` is the asset's `enrichers` of `GET /assets`: the order of the keys of `config` is the priority, and
    `page_urls` gives, by code, the page of an enricher that has one (the backend leaves out an enricher not served, a
    source without a page per instrument such as ESMA, and an address that would show a secret).
  - Names and icons come from the enrichers' catalogue (`loadProfileSources`, read once per session); an enricher the
    instance does not serve shows its code.
  - No enricher: nothing is drawn (the «Profilo» tab has its own box with «Configura»).
  - The name is read in full: what follows it (the link, or «no page») takes a line of its own when the two do not fit
    one, as on a phone.
  - Each row publishes `data-code`, `data-position` and `data-has-page`; the link opens in a new tab.
-->
<script lang="ts">
    import {ExternalLink} from 'lucide-svelte';
    import {_ as t} from '$lib/i18n';
    import Button from '$lib/components/ui/button/Button.svelte';
    import {loadProfileSources, type ProfileSource} from '$lib/features/assets/profile/profileSources';
    import EnricherTile from './EnricherTile.svelte';

    interface Props {
        /** The asset's enrichers as `GET /assets` answers them; `null`: none, or not known yet. */
        enrichers: {config?: Record<string, unknown> | null; page_urls?: Record<string, string> | null} | null;
    }

    let {enrichers}: Props = $props();

    let known = $state<Record<string, ProfileSource>>({});
    $effect(() => {
        let alive = true;
        void loadProfileSources().then((sources) => {
            if (alive) known = sources;
        });
        return () => {
            alive = false;
        };
    });

    const rows = $derived(
        Object.keys(enrichers?.config ?? {}).map((code, index) => ({
            code,
            position: index + 1,
            name: known[code]?.name ?? code,
            icon: known[code]?.icon ?? null,
            pageUrl: enrichers?.page_urls?.[code] || null,
        })),
    );
</script>

{#if rows.length > 0}
    <section class="rounded-xl border border-lf-subtle bg-lf-card p-4 text-lf-primary shadow-sm shadow-lf-shadow-card" data-testid="asset-enricher-sources">
        <h3 class="text-xs font-semibold uppercase tracking-wide text-lf-muted">{$t('assets.enrichers.title')}</h3>
        <p class="mt-1 mb-3 text-xs text-lf-secondary">{$t('assets.enrichers.sources.hint')}</p>
        <ol class="flex flex-col divide-y divide-lf-subtle">
            {#each rows as row (row.code)}
                <li class="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-1 py-2" data-testid="asset-enricher-source-{row.code}" data-code={row.code} data-position={row.position} data-has-page={row.pageUrl ? 'true' : 'false'}>
                    <span class="flex min-w-0 grow items-center gap-3">
                        <span class="w-6 shrink-0 text-xs font-semibold tabular-nums text-lf-muted">{$t('assets.enrichers.position', {values: {n: row.position}})}</span>
                        <EnricherTile code={row.code} name={row.name} icon={row.icon} size="sm" />
                        <span class="min-w-0 break-words text-sm" data-testid="asset-enricher-name-{row.code}">{row.name}</span>
                    </span>
                    {#if row.pageUrl}
                        <Button
                            href={row.pageUrl}
                            target="_blank"
                            rel="noopener noreferrer"
                            variant="link"
                            size="xs"
                            icon={ExternalLink}
                            label={$t('assets.enrichers.sources.openOn', {values: {name: row.name}})}
                            shortLabel={$t('assets.enrichers.sources.open')}
                            class="ml-auto"
                            data-testid="asset-enricher-source-link-{row.code}"
                        />
                    {:else}
                        <span class="ml-auto text-xs text-lf-muted">{$t('assets.enrichers.sources.noPage')}</span>
                    {/if}
                </li>
            {/each}
        </ol>
    </section>
{/if}
