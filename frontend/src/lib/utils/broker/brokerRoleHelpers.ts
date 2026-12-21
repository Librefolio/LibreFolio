/**
 * Shared helpers for broker role icons, colors, labels, and access checks.
 *
 * Extracted from BrokerSharingModal (Step 1, Plan B — Phase 07).
 * Consumed by BrokerBadge, BrokerSearchSelect, TransactionsTable, BulkModal.
 */
import {Crown, Pencil, Eye, Lock} from 'lucide-svelte';
import crownRaw from 'lucide-static/icons/crown.svg?raw';
import eyeRaw from 'lucide-static/icons/eye.svg?raw';
import lockRaw from 'lucide-static/icons/lock.svg?raw';
import pencilRaw from 'lucide-static/icons/pencil.svg?raw';
import {iconSvg} from '$lib/utils/icons/iconSvg';

// =========================================================================
// Role icon / color / label
// =========================================================================

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export function getRoleIcon(role: string | null | undefined): any {
    switch (role) {
        case 'OWNER':
            return Crown;
        case 'EDITOR':
            return Pencil;
        case 'VIEWER':
            return Eye;
        default:
            return Lock;
    }
}

export function getRoleIconColor(role: string | null | undefined): string {
    switch (role) {
        case 'OWNER':
            /* colour: closest role, to review: owner amber is a category of the broker roles, not a warning; warning is the nearest */
            return 'text-lf-warning';
        case 'EDITOR':
            /* colour: closest role, to review: editor blue is a category of the broker roles, not information; info is the nearest */
            return 'text-lf-info';
        case 'VIEWER':
            return 'text-lf-muted';
        default:
            /* colour: closest role, to review: locked (no access) red; danger is the nearest */
            return 'text-lf-danger';
    }
}

export function getRoleShortLabel(role: string | null | undefined, t: (key: string) => string): string {
    switch (role) {
        case 'OWNER':
            return t('brokers.sharing.roleOwnerShort');
        case 'EDITOR':
            return t('brokers.sharing.roleEditorShort');
        case 'VIEWER':
            return t('brokers.sharing.roleViewerShort');
        default:
            return '—';
    }
}

// =========================================================================
// Access predicates
// =========================================================================

/** True if user can mutate (edit/delete) transactions on this broker. */
export function canEditWithRole(role: string | null | undefined): boolean {
    return role === 'OWNER' || role === 'EDITOR';
}

// =========================================================================
// Paired access level
// =========================================================================

export type PairedAccessLevel = 'full' | 'viewer' | 'none';

const ROLE_RANK: Record<string, number> = {OWNER: 3, EDITOR: 2, VIEWER: 1};

export function getRoleRank(role: string | null | undefined): number {
    return role ? (ROLE_RANK[role] ?? 0) : 0;
}

/** The role icons of `getRoleIcon`, as strings for inline HTML rendering (BulkModal cells etc.). */
export const ROLE_SVG: Record<string, string> = {
    OWNER: iconSvg(crownRaw, {width: 14}),
    EDITOR: iconSvg(pencilRaw, {width: 14}),
    VIEWER: iconSvg(eyeRaw, {width: 14}),
    LOCKED: iconSvg(lockRaw, {width: 14}),
};

/** Get inline SVG HTML for a role (for use in HTML string cells). */
export function getRoleSvgHtml(role: string | null | undefined): string {
    const color = getRoleIconColor(role);
    const svg = ROLE_SVG[role ?? ''] ?? ROLE_SVG.LOCKED;
    return `<span class="${color} inline-flex align-middle ml-0.5">${svg}</span>`;
}
