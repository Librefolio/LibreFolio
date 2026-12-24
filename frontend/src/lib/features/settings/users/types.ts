/** Shapes of the Users tab (administrators), as `GET /users` and `GET /users/account-links` return them. */

export interface AdminAccount {
    id: number;
    username: string;
    email: string;
    is_active: boolean;
    is_superuser: boolean;
    created_at: string;
    /** Nobody may delete, deactivate or demote it (the paying administrator of a managed instance). */
    protected: boolean;
    /** False for an account that only comes in from the sign-in provider (release 1.5). */
    has_password: boolean;
    /** Whether the instance lets it use a password (the setting «Password sign-in»). */
    password_allowed: boolean;
    /** Linked to today's sign-in provider. */
    provider_linked: boolean;
    /** Its last sign-in from the provider; null when there was none. */
    provider_last_login_at?: string | null;
    /** False when it has neither a password it may use nor a link to the provider. */
    has_way_in: boolean;
    /** Inactive and waiting for its email verification with a live link: its place is already counted (workstream E). */
    holds_place?: boolean;
    /** The initial administrator of LIBREFOLIO_ADMIN_EMAIL waiting for its setup link (F02): never reactivated here. */
    pending_setup?: boolean;
    /** Inactive and waiting for its email verification, its link live or expired (E-7): badged instead of «Deactivated». */
    pending_verification?: boolean;
    /** A change of address asked from Profile waits for its link (project 71): the address is not the account's yet; the link is in the account links. */
    pending_email_change?: boolean;
    /** The account's avatar (an uploaded image or an address), drawn after the row's chevron (N69-4); null without one. */
    avatar_url?: string | null;
}

export type AccountLinkPurpose = 'invite' | 'password_reset' | 'email_verification' | 'admin_setup' | 'email_change';
export type AccountLinkState = 'open' | 'used' | 'expired' | 'revoked';

/** One account link (lot UA3): never its token. The backend decides its state and whether it can be revoked here. */
export interface AccountLink {
    id: number;
    purpose: AccountLinkPurpose;
    state: AccountLinkState;
    revocable: boolean;
    username?: string | null;
    email?: string | null;
    grants_admin: boolean;
    created_by_username?: string | null;
    created_at: string;
    expires_at: string;
    used_at?: string | null;
    used_by_username?: string | null;
    revoked_at?: string | null;
}

export interface AccountsUsage {
    used: number;
    max_users?: number | null;
    billing_url?: string | null;
}

export type UserAction = 'deactivate' | 'reactivate' | 'cancel-setup' | 'promote' | 'demote' | 'reset-link' | 'sign-out' | 'restart-guides' | 'delete';
