/**
 * The line under a dead setup link, and the support link beside it (A5-6).
 *
 * A managed instance never names a command of the server: nobody there has a terminal. Its line says what to do next:
 * a used link leads to the sign-in, or to «Forgotten password»; an expired one is replaced by the hosting provider, by
 * itself or on request; for any other, support has the next one. Where support is the remedy, a link to the instance's
 * support address (`support_url`, `LIBREFOLIO_SUPPORT_URL`) when it has one. The texts are `auth.setup.*ManagedHint`.
 *
 * A self-hosted instance keeps the line with the command that makes a new link, whatever happened to the old one.
 */
import {supportChannel} from '$lib/features/support/supportChannel';

export interface SetupLinkNotice {
    /** The i18n key of the line under the message; null for no line. */
    hintKey: string | null;
    /** Where the support link goes, or null for no link. */
    supportHref: string | null;
}

/** The href of the instance's support address: a mailto or an http(s) page, nothing else (never a GitHub page). */
function supportHref(value: string | null | undefined): string | null {
    const channel = supportChannel(value, {githubFallback: false});
    if (channel === null) return null;
    return channel.kind === 'mailto' ? `mailto:${channel.address}` : channel.url;
}

/**
 * What `/setup` shows under a link that cannot be used. `status` is the link's. `managed` says whether the server
 * confirmed a managed instance (`managedConfirmed()`: the profile is compared in `profile.ts` only); null while it has
 * not answered yet, and then there is no line: the command must not appear, even for a moment, where nobody can run it.
 */
export function setupLinkNotice(status: string, managed: boolean | null, supportUrl: string | null | undefined): SetupLinkNotice {
    if (managed === null) return {hintKey: null, supportHref: null};
    if (!managed) return {hintKey: 'auth.setup.newLinkHint', supportHref: null};
    if (status === 'consumed') return {hintKey: 'auth.setup.usedManagedHint', supportHref: null};
    return {hintKey: status === 'expired' ? 'auth.setup.expiredManagedHint' : 'auth.setup.newLinkManagedHint', supportHref: supportHref(supportUrl)};
}
