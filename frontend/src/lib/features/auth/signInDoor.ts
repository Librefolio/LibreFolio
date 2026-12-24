/** The ways into this instance (`accounts` of `GET /system/instance`): its sign-in provider and the rule on passwords. */

import type {InstanceConfig} from '$lib/features/instance/instanceConfig.svelte';
import {safeScalar} from '$lib/types/common';
import type {PasswordLogin} from './oidcErrors';

/** The name of a provider the instance does not name, or no longer has: the server's own default. */
const DEFAULT_LABEL = 'SSO';

export interface SignInDoor {
    /** Whether a round through the provider can start here. */
    provider: boolean;
    /** How the texts call the provider. */
    label: string;
    /** Who may sign in with a password; everyone, without a provider. */
    mode: PasswordLogin;
    /** The address that starts a sign-in and comes back to `redirect`; `null` without a provider. */
    startHref: (redirect: string) => string | null;
}

export function signInDoor(config: InstanceConfig): SignInDoor {
    const {password_login} = config.accounts;
    const provider = safeScalar(config.accounts.provider);
    return {
        provider: Boolean(provider),
        label: provider?.label ?? DEFAULT_LABEL,
        mode: provider ? (password_login ?? 'on') : 'on',
        startHref: (redirect) => {
            if (!provider) return null;
            const start = new URL(provider.start_url);
            start.searchParams.set('redirect', redirect);
            return start.href;
        },
    };
}
