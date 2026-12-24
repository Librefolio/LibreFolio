<script lang="ts">
    /** Why the search ended with its plan still open to improvement (lot PN-P3 of release 1.5): one line, in the place of the pause. */
    import {t} from '$lib/i18n';
    import {getPlannerProfile, testId} from '../profile';
    import type {RunClosed} from '../run.svelte';
    import {pauseMinutes} from './model';

    /** Read once, while the component is created: the Tool's profile (F1 of project 67), the PAC's when none is set. */
    const profile = getPlannerProfile();

    interface Props {
        closed: RunClosed;
        /** The draft is not the one of the plan any more. */
        stale: boolean;
    }

    let {closed, stale}: Props = $props();

    const KEY = 'tools.pacAllocator.planner.pause.closed';
    const text = $derived.by(() => {
        switch (closed.reason) {
            case 'unanswered':
                return $t(`${KEY}.unanswered`, {
                    default: 'Search closed: no answer in {minutes, plural, one {# minute} other {# minutes}}. The plan below stays the answer.',
                    values: {minutes: pauseMinutes(closed.answerWithinMs ?? 0)},
                });
            case 'yielded':
                return $t(`${KEY}.yielded`, {default: 'Search closed to let another calculation start on the server. The plan below stays the answer.'});
            case 'replaced':
                return $t(`${KEY}.replaced`, {default: 'Search closed: you asked for a new plan in another tab. The plan below stays the answer.'});
            case 'memory':
                return $t(`${KEY}.memory`, {default: 'The server has no memory for another round: the plan below is the answer.'});
            case 'failed':
                return $t(`${KEY}.failed`, {default: 'The next search stopped on an error: the plan below stays the answer.'});
            case 'server_stopping':
                return $t(`${KEY}.serverStopping`, {default: 'Search closed: the server is stopping. The plan below stays the answer.'});
            case 'connection_lost':
                return $t(`${KEY}.connectionLost`, {default: 'The connection with the server dropped: the plan below stays the answer.'});
            case 'configuration':
                return stale ? $t(`${KEY}.changed`, {default: 'Search closed: you changed the configuration.'}) : $t(`${KEY}.reopened`, {default: 'Search closed: you went back to the configuration. The plan below stays the answer.'});
        }
    });
</script>

<p class="rounded-lg border border-lf-subtle bg-lf-panel p-3 text-sm text-lf-primary" role="status" data-testid={testId('pause-closed', profile)} data-reason={closed.reason}>{text}</p>
