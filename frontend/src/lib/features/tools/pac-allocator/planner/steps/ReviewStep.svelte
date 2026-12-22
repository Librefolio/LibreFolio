<script lang="ts">
    import {Pencil} from 'lucide-svelte';
    import {MediaQuery} from 'svelte/reactivity';
    import {t} from '$lib/i18n';
    import ExplainLabel from '$lib/components/ui/feedback/ExplainLabel.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import DataTable from '$lib/components/table/DataTable.svelte';
    import type {ColumnDef, EnumOption, RowAction} from '$lib/components/table/types';
    import type {PlannerDraft} from '../draft.svelte';
    import type {ListedIssue} from '../labels';
    import {factOriginState, sectionCounts, snapshotFacts, type FactKind, type FactOriginState, type SnapshotFact} from '../review';
    import {fidelityName, strategyName} from '../strategyText';
    import type {PlannerStep} from '../types';
    import {HINT, NOTICE, SECTION_TITLE} from '../ui';
    import IssueList from '../shared/IssueList.svelte';
    import ReviewCell from '../shared/ReviewCell.svelte';
    import TableColumns from '../shared/TableColumns.svelte';
    import {getPlannerProfile, domId, storageKey, testId} from '../profile';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        draft: PlannerDraft;
        problems: readonly ListedIssue[];
        busy: boolean;
        hasResult: boolean;
        ongoto: (step: PlannerStep) => void;
        oncalculate: () => void;
        onshowresult: () => void;
    }

    let {draft, problems, busy, hasResult, ongoto, oncalculate, onshowresult}: Props = $props();

    interface SectionRow {
        step: PlannerStep;
        blocked: boolean;
        text: string;
        currencies: string[];
    }

    const KEY = 'tools.pacAllocator.planner.review';
    const PLANNER_KEY = 'tools.pacAllocator.planner';
    const SECTIONS: PlannerStep[] = ['scenario', 'liquidity', 'brokers', 'assets', 'routing', 'targets', 'fx', 'strategy', 'tax'];
    const KIND_ORDER: FactKind[] = ['broker', 'cash', 'contribution', 'price', 'position', 'costBasis', 'fx'];
    const KIND_FALLBACKS: Record<Exclude<FactKind, 'position' | 'costBasis'>, string> = {broker: 'Broker', cash: 'Cash', contribution: 'Contribution', price: 'Price', fx: 'Exchange rate'};
    const ORIGIN_ORDER: FactOriginState[] = ['librefolio', 'manual', 'modified'];

    // On a phone (the table's own 768 px breakpoint) the columns are fluid down to a floor each, and the facts' secondary columns are hidden by
    // default, so that a table fits a card some 300 px wide (Y-9); «Columns» brings them back. There is no Action column either (P3): the
    // row's menu opens on a right click or a long press (`enableContextMenu`), and a tap on a row goes to its step.
    const phone = new MediaQuery('max-width: 768px');

    let factsOpen = $state(false);
    let sectionsTable = $state<DataTable<SectionRow>>();
    let factsTable = $state<DataTable<SnapshotFact>>();

    const counts = $derived(sectionCounts(draft));
    const facts = $derived(snapshotFacts(draft));
    const blocked = $derived(new Set(problems.map((problem) => problem.step)));
    /** R9.4: FX is listed only when the scenario needs a rate, or has a problem there. */
    const sections = $derived(SECTIONS.filter((step) => (step !== 'fx' || draft.fxNeeded || blocked.has('fx')) && (step !== 'tax' || draft.selling)));

    function summary(step: PlannerStep): {text: string; currencies: string[]} {
        switch (step) {
            case 'scenario':
                return counts.scenario.currency ? {text: '', currencies: [counts.scenario.currency]} : {text: '—', currencies: []};
            case 'liquidity':
                return {text: $t(`${KEY}.sources`, {default: '{count, plural, one {# source} other {# sources}}', values: {count: counts.liquidity.sources}}), currencies: counts.liquidity.currencies};
            case 'brokers':
                if (profile.positions) return {text: $t('tools.portfolioRebalancer.planner.review.brokers', {values: {operative: counts.brokers.operative, external: counts.brokers.fundingOnly, held: counts.brokers.positionsOnly}}), currencies: []};
                return {
                    text: $t(`${KEY}.brokers`, {
                        default: '{operative, plural, one {# Broker} other {# Brokers}}{external, plural, =0 {} one { · # external account} other { · # external accounts}}',
                        values: {operative: counts.brokers.operative, external: counts.brokers.fundingOnly},
                    }),
                    currencies: [],
                };
            case 'assets':
                if (profile.positions)
                    return {
                        text: $t('tools.portfolioRebalancer.planner.review.assets', {values: {count: counts.assets.count, positions: counts.assets.positions, missing: counts.assets.missing, stale: counts.assets.stale}}),
                        currencies: [],
                    };
                return {
                    text: $t(`${KEY}.assets`, {
                        default: '{count, plural, one {# Asset} other {# Assets}}{missing, plural, =0 {} other { · # without a price}}{stale, plural, =0 {} one { · # price not of today} other { · # prices not of today}}',
                        values: {count: counts.assets.count, missing: counts.assets.missing, stale: counts.assets.stale},
                    }),
                    currencies: [],
                };
            case 'routing':
                return {text: $t(`${KEY}.routes`, {default: '{assets} of {total, plural, one {# Asset} other {# Assets}} can be bought', values: {assets: counts.routing.assetsWithRoute, total: counts.assets.count}}), currencies: []};
            case 'targets':
                return {
                    text:
                        (profile.text === 'rebalancer' || counts.targets.entries > counts.assets.count
                            ? $t('tools.portfolioRebalancer.planner.review.targets', {values: {count: counts.targets.count, total: counts.targets.entries}})
                            : $t(`${KEY}.targets`, {default: '{count} of {total, plural, one {# Asset} other {# Assets}} with a target', values: {count: counts.targets.count, total: counts.assets.count}})) +
                        $t(`${KEY}.limited`, {default: '{count, plural, =0 {} one { · # with a limit} other { · # with limits}}', values: {count: counts.targets.limited}}),
                    currencies: [],
                };
            case 'fx':
                return {
                    text: $t(`${KEY}.fxRated`, {
                        default: '{count, plural, one {# exchange rate} other {# exchange rates}}{missing, plural, =0 {} other { · # without a rate}}{stale, plural, =0 {} other { · # not of today}}',
                        values: {count: counts.fx.needed, missing: counts.fx.missing, stale: counts.fx.stale},
                    }),
                    currencies: [],
                };
            case 'tax':
                return {
                    text: $t('tools.portfolioRebalancer.planner.review.tax', {
                        values: {preset: $t(counts.tax.preset === 'custom' ? 'tools.portfolioRebalancer.planner.tax.presetCustom' : 'tools.portfolioRebalancer.planner.tax.presetNone'), brokers: counts.tax.brokers},
                    }),
                    currencies: [],
                };
            case 'strategy':
                // The strategy and the target fidelity, in both Tools (the PAC's since SLIP-C of project 67).
                return {
                    text: $t('tools.portfolioRebalancer.planner.review.strategy', {values: {strategy: strategyName($t, counts.strategy.policy, profile.positions), fidelity: fidelityName($t, counts.strategy.fidelity)}}),
                    currencies: [],
                };
            default:
                return {text: '', currencies: []};
        }
    }

    const sectionRows = $derived(sections.map((step): SectionRow => ({step, blocked: blocked.has(step), ...summary(step)})));

    const sectionColumns = $derived.by((): ColumnDef<SectionRow>[] => [
        {
            id: 'step',
            header: () => $t(`${KEY}.factStep`, {default: 'Step'}),
            type: 'custom',
            sortable: false,
            filterable: false,
            minWidth: phone.current ? 84 : 140,
            cell: (row) => ({type: 'custom', component: ReviewCell, props: {cell: {type: 'step', step: row.step, blocked: row.blocked}}}),
        },
        {
            id: 'summary',
            header: () => $t(`${KEY}.colSummary`, {default: 'Summary'}),
            type: 'custom',
            sortable: false,
            filterable: false,
            minWidth: phone.current ? 110 : 200,
            cell: (row) => ({type: 'custom', component: ReviewCell, props: {cell: {type: 'summary', text: row.text, currencies: row.currencies}}}),
        },
    ]);

    const sectionActions = $derived.by((): RowAction<SectionRow>[] => [{id: 'edit', icon: Pencil, label: () => $t(`${KEY}.edit`, {default: 'Edit'}), onClick: (row) => ongoto(row.step), testid: testId('review-goto', profile)}]);

    function kindLabel(kind: FactKind): string {
        if (kind === 'position') return $t('tools.portfolioRebalancer.planner.review.kindPosition');
        if (kind === 'costBasis') return $t('tools.portfolioRebalancer.planner.review.costBasis');
        return $t(`${KEY}.kind.${kind}`, {default: KIND_FALLBACKS[kind]});
    }

    function originLabel(origin: FactOriginState): string {
        if (origin === 'librefolio') return $t(`${KEY}.origin.librefolio`, {default: 'LibreFolio'});
        return $t(`${PLANNER_KEY}.origin.${origin}`, {default: origin === 'manual' ? 'Manual' : 'Modified'});
    }

    /** The name plus its currency codes, so the text filter also finds «USD». */
    function searchText(fact: SnapshotFact): string {
        const subject = fact.subject;
        const codes = subject.type === 'cash' || subject.type === 'contribution' ? [subject.currency] : subject.type === 'pair' ? [subject.base, subject.quote] : [];
        return [fact.entity, ...codes].join(' ');
    }

    const kindOptions = $derived.by((): EnumOption[] => {
        const present = new Set(facts.map((fact) => fact.kind));
        return KIND_ORDER.filter((kind) => present.has(kind)).map((kind) => ({value: kind, label: kindLabel(kind)}));
    });
    const originOptions = $derived.by((): EnumOption[] => {
        const present = new Set(facts.map((fact) => factOriginState(fact)));
        return ORIGIN_ORDER.filter((origin) => present.has(origin)).map((origin) => ({value: origin, label: originLabel(origin)}));
    });

    const factColumns = $derived.by((): ColumnDef<SnapshotFact>[] => [
        {
            id: 'entity',
            header: () => $t(`${KEY}.factEntity`, {default: 'Item'}),
            type: 'text',
            minWidth: phone.current ? 100 : 180,
            getValue: (fact) => searchText(fact),
            cell: (fact) => ({
                type: 'custom',
                component: ReviewCell,
                props: {
                    cell: {
                        type: 'entity',
                        fact,
                        broker: fact.subject.type === 'broker' || fact.subject.type === 'cash' ? (draft.broker(fact.subject.brokerKey) ?? null) : null,
                        asset: fact.subject.type === 'asset' || fact.subject.type === 'position' ? (draft.asset(fact.subject.assetKey) ?? null) : null,
                    },
                },
            }),
        },
        {
            id: 'kind',
            header: () => $t(`${KEY}.colKind`, {default: 'Type'}),
            type: 'enum',
            enumOptions: kindOptions,
            minWidth: 110,
            hiddenByDefault: phone.current,
            getValue: (fact) => fact.kind,
            sortFn: (a, b) => KIND_ORDER.indexOf(a.kind) - KIND_ORDER.indexOf(b.kind),
            cell: (fact) => ({
                type: 'custom',
                component: ReviewCell,
                props: {cell: {type: 'kind', label: kindLabel(fact.kind)}},
            }),
        },
        {
            id: 'value',
            header: () => $t(`${KEY}.factValue`, {default: 'Value'}),
            type: 'custom',
            sortable: false,
            filterable: false,
            minWidth: phone.current ? 100 : 160,
            cell: (fact) => ({type: 'custom', component: ReviewCell, props: {cell: {type: 'value', fact}}}),
        },
        {
            id: 'origin',
            header: () => $t(`${KEY}.factOrigin`, {default: 'Origin'}),
            type: 'enum',
            enumOptions: originOptions,
            minWidth: 120,
            hiddenByDefault: phone.current,
            getValue: (fact) => factOriginState(fact),
            sortFn: (a, b) => ORIGIN_ORDER.indexOf(factOriginState(a)) - ORIGIN_ORDER.indexOf(factOriginState(b)),
            cell: (fact) => ({type: 'custom', component: ReviewCell, props: {cell: {type: 'origin', fact}}}),
        },
    ]);

    const factActions = $derived.by((): RowAction<SnapshotFact>[] => [{id: 'edit', icon: Pencil, label: () => $t(`${KEY}.edit`, {default: 'Edit'}), onClick: (fact) => ongoto(fact.step), testid: testId('review-fact-goto', profile)}]);
</script>

<div class="space-y-4" data-testid={testId('review', profile)}>
    <div class="flex flex-wrap items-center gap-1">
        <p class="text-sm text-lf-secondary">
            <ExplainLabel
                text={$t(`${KEY}.lead`, {default: 'Last check before the calculation.'})}
                help={$t(`${KEY}.help`, {
                    default: 'The calculation uses only the data listed here. Just before it, LibreFolio reads again the prices, rates and balances you took from LibreFolio without changing them; the ones you typed or changed stay as they are.',
                })}
                testId={testId('review-help', profile)}
            />
        </p>
        <TableColumns table={sectionsTable} testid={testId('review-sections-columns', profile)} />
    </div>

    <div data-testid={testId('review-sections', profile)}>
        <DataTable
            bind:this={sectionsTable}
            data={sectionRows}
            columns={sectionColumns}
            getRowId={(row) => row.step}
            storageKey={storageKey('review-sections', profile)}
            onRowClick={(row) => ongoto(row.step)}
            enableSorting={false}
            enablePagination={false}
            enableSelection={false}
            selectionMode="none"
            enableColumnVisibility
            enableColumnFilters={false}
            enableColumnResize
            enableContextMenu
            enableActions={!phone.current}
            rowActions={sectionActions}
            actionsColumnWidth="64px"
            tableLayout="auto"
        />
    </div>

    {#if problems.length > 0}
        <div class={NOTICE.warning} role="alert" data-testid={testId('review-problems', profile)}>
            <p class="mb-2 font-medium">{$t(`${KEY}.problems`, {default: 'Complete these fields before calculating:'})}</p>
            <IssueList items={problems} {ongoto} testid={testId('review-problem', profile)} />
        </div>
    {/if}

    {#if facts.length > 0}
        <section class="space-y-2">
            <Button
                variant="ghost"
                inline
                label={$t(`${KEY}.factsToggle`, {default: 'Calculation data ({count})', values: {count: facts.length}})}
                expanded={factsOpen}
                aria-controls={domId('review-facts-body', profile)}
                data-testid={testId('review-facts-toggle', profile)}
                onclick={() => (factsOpen = !factsOpen)}
            >
                {#snippet children()}<span class={SECTION_TITLE}>{$t(`${KEY}.factsToggle`, {default: 'Calculation data ({count})', values: {count: facts.length}})}</span>{/snippet}
            </Button>
            <div id={domId('review-facts-body', profile)} hidden={!factsOpen}>
                {#if factsOpen}
                    <div class="space-y-2" data-testid={testId('review-facts', profile)}>
                        <TableColumns table={factsTable} testid={testId('review-facts-columns', profile)} />
                        <DataTable
                            bind:this={factsTable}
                            data={facts}
                            columns={factColumns}
                            getRowId={(fact) => fact.id}
                            storageKey={storageKey('review-facts', profile)}
                            enableSorting
                            enablePagination={false}
                            enableSelection={false}
                            selectionMode="none"
                            enableColumnVisibility
                            enableColumnFilters
                            enableColumnResize
                            enableContextMenu
                            enableActions={!phone.current}
                            rowActions={factActions}
                            onRowClick={phone.current ? (fact) => ongoto(fact.step) : undefined}
                            actionsColumnWidth="64px"
                            tableLayout="auto"
                            emptyMessage={$t(`${KEY}.factsEmpty`, {default: 'No item matches these filters.'})}
                        />
                    </div>
                {/if}
            </div>
        </section>
    {/if}

    <div class="space-y-2">
        <div class="flex flex-wrap justify-center gap-3">
            {#if hasResult}
                <Button label={$t(`${KEY}.showResult`, {default: 'See the last result'})} data-testid={testId('show-result', profile)} onclick={onshowresult} />
            {/if}
            <Button variant="primary" label={$t(`${KEY}.calculate`, {default: 'Calculate plan'})} disabled={busy || problems.length > 0} data-testid={testId('calculate', profile)} onclick={oncalculate} />
        </div>
        <p class="text-center {HINT}">{$t(`${KEY}.noOrdersHint`, {default: 'The calculation sends no order to the Brokers.'})}</p>
    </div>
</div>
