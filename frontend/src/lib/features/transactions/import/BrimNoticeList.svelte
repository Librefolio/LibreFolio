<!--
  BrimNoticeList.svelte — P1 Crédit Agricole pre-alarm net

  Renders a list of `BrimNotice` entries produced by a BRIM plugin.

  Two severities, two colours:
    - `info`    → sky/blue: the plugin explains a deliberate choice it made
                  (e.g. "these 36 rows are transfers, booked as adjustments").
    - `warning` → amber: something needs the user's attention.

  Both severities still trigger the Step 3 confirmation modal — an `info` notice
  is not noise to be skipped, it is a decision the user should be aware of before
  the data lands in the portfolio.

  A notice whose `context.report_issue` is `true` carries, under its message, the fix step's link «open an issue on
  GitHub» (`importWizard.fixStep.reportIssueLink`), on every instance. Two uses: a warning for rows the plugin left out
  because it does not know them (W-B85, Danske Bank's `excluded_status`), and a note from a plugin in beta that suspects
  its own reading (Fineco's `fineco_incomplete_rows`, W-B83).

  A notice whose `context.beta === true` comes from a plugin in beta that skipped a row: under it, in place of the plain
  link, the two beta sentences (`importWizard.betaImporter.*`) and one link to the project's beta issue form, which
  carries the plugin's code (`broker`, from `pluginCodeOf`, left out when unknown) and the notice's code
  (`notice-code`): never a row, a count or a value of the file.

  Legacy plugins that append plain strings are coerced backend-side into
  `{severity: 'warning', code: 'generic', message: <string>}`, so this component
  never has to deal with bare strings.
-->
<script lang="ts">
    import {AlertTriangle, Info} from 'lucide-svelte';
    import {t} from 'svelte-i18n';
    import BrimEvidenceTable from './BrimEvidenceTable.svelte';
    import {noticeSeverity} from '$lib/features/transactions/import/importNotices';
    import {resolveBrimEvidenceComment, resolveBrimNoticeMessage} from '$lib/features/transactions/resolveBrimNotice';
    import {GITHUB_NEW_ISSUE_URL} from '$lib/features/support/supportChannel';
    import type {BrimNotice} from '$lib/types';

    interface Props {
        notices: BrimNotice[];
        /** Compact spacing for dense contexts (confirmation modal accordions). */
        dense?: boolean;
        /** Fold the evidence tables behind a toggle — see `BrimEvidenceTable`. */
        collapsibleEvidence?: boolean;
        /** Open the source file at a given 1-based line — see `BrimEvidenceTable`. */
        onGotoRow?: (rowNumbers: number[]) => void;
        /** The code of the plugin that read the file a notice belongs to: it goes to the beta issue link. */
        pluginCodeOf?: (notice: BrimNotice) => string | null | undefined;
    }

    let {notices, dense = false, collapsibleEvidence = false, onGotoRow, pluginCodeOf}: Props = $props();

    /** Whether the plugin marks the notice as coming from an importer in beta (`context.beta`, the boolean `true` only). */
    function isBeta(notice: BrimNotice): boolean {
        return (notice.context as Record<string, unknown> | null | undefined)?.beta === true;
    }

    /** The beta issue form, told only which importer and which notice: nothing of the file. */
    function betaIssueHref(notice: BrimNotice): string {
        const query = new URLSearchParams({template: 'beta_importer_problem.yml'});
        const plugin = pluginCodeOf?.(notice);
        if (plugin) query.set('broker', plugin);
        if (notice.code) query.set('notice-code', notice.code);
        return `${GITHUB_NEW_ISSUE_URL}?${query.toString()}`;
    }

    /** Whether the plugin asks the user to report its reading (`context.report_issue`, the boolean `true` only). */
    function reportsIssue(notice: BrimNotice): boolean {
        return (notice.context as Record<string, unknown> | null | undefined)?.report_issue === true;
    }
</script>

<ul class={dense ? 'space-y-1.5' : 'space-y-2'} data-testid="brim-notice-list">
    {#each notices as notice}
        {@const severity = noticeSeverity(notice)}
        <li class="flex items-start gap-2" data-testid="brim-notice" data-severity={severity}>
            {#if severity === 'info'}
                <Info size={dense ? 12 : 14} class="mt-0.5 shrink-0 text-lf-info" />
            {:else}
                <AlertTriangle size={dense ? 12 : 14} class="mt-0.5 shrink-0 text-lf-warning" />
            {/if}
            <div class="min-w-0 flex-1 space-y-1.5">
                <p class="{dense ? 'text-xs' : 'text-sm'} leading-relaxed whitespace-pre-line {severity === 'info' ? 'text-lf-info' : 'text-lf-warning'}" data-testid="brim-notice-message">
                    {resolveBrimNoticeMessage(notice, $t)}
                </p>
                {#if isBeta(notice)}
                    <p class="{dense ? 'text-xs' : 'text-sm'} leading-relaxed {severity === 'info' ? 'text-lf-info' : 'text-lf-warning'}" data-testid="brim-notice-beta">
                        {$t('importWizard.betaImporter.help')}
                        {$t('importWizard.betaImporter.totals')}
                    </p>
                    <a
                        href={betaIssueHref(notice)}
                        target="_blank"
                        rel="noopener noreferrer"
                        class="inline-block {dense ? 'text-xs' : 'text-sm'} font-medium underline underline-offset-2 hover:opacity-80 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-lf-focus {severity === 'info' ? 'text-lf-info' : 'text-lf-warning'}"
                        data-testid="brim-notice-beta-issue">{$t('importWizard.fixStep.reportIssueLink')}</a
                    >
                {:else if reportsIssue(notice)}
                    <a
                        href={GITHUB_NEW_ISSUE_URL}
                        target="_blank"
                        rel="noopener noreferrer"
                        class="inline-block {dense ? 'text-xs' : 'text-sm'} font-medium underline underline-offset-2 hover:opacity-80 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-lf-focus {severity === 'info' ? 'text-lf-info' : 'text-lf-warning'}"
                        data-testid="brim-notice-report-issue">{$t('importWizard.fixStep.reportIssueLink')}</a
                    >
                {/if}
                {#each notice.evidence ?? [] as evidence}
                    <BrimEvidenceTable
                        evidence={{...evidence, title: evidence.title || $t('importWizard.evidenceRowsTitle'), comment: resolveBrimEvidenceComment(notice, evidence.comment, $t, (evidence as {comment_code?: string | null}).comment_code)}}
                        tone={severity}
                        collapsible={collapsibleEvidence}
                        {onGotoRow}
                    />
                {/each}
            </div>
        </li>
    {/each}
</ul>
