/**
 * The end of an icon's chain (release 1.5, D15 of the privacy plan): an icon that cannot load shows a generic one of the
 * instance, never a broken square. A broker ends on its briefcase (`BrokerIcon`), an asset on its type's drawing
 * (`getAssetTypeIconUrl`), a user on a silhouette or their initials; a source of prices or rates and an import plugin end
 * on the file below.
 */
import {FALLBACKS_ATTRIBUTE, HIDE_ON_ERROR_ATTRIBUTE} from '$lib/features/security/imageErrorFallback';
import {getAssetTypeIconUrl} from '$lib/utils/assetTypes';
import {escapeHtml} from '$lib/utils/core/escapeHtml';

export const GENERIC_SOURCE_ICON_URL = '/icons/generic/source.svg';
/** The briefcase as a file, for a broker's icon where only an image address fits (the options of a column's filter). */
export const GENERIC_BROKER_ICON_URL = '/icons/generic/broker.svg';

/**
 * The attributes of an `<img>` written in an HTML string: the addresses it tries when its own cannot load, then what it
 * does once they are spent. `imageErrorFallback.ts` reads them. Never on a Svelte `<img>` whose `src` can change: the
 * listener consumes the chain and hides the element behind Svelte's back (use `FallbackImage` or `SourceIcon` there).
 */
export function iconFallbackAttributes(fallbacks: readonly string[], onExhausted: 'display' | 'visibility' = 'display'): string {
    const chain = fallbacks.length > 0 ? ` ${FALLBACKS_ATTRIBUTE}="${escapeHtml(JSON.stringify(fallbacks))}"` : '';
    return `${chain} ${HIDE_ON_ERROR_ATTRIBUTE}="${onExhausted}"`;
}

/**
 * The same for an asset's icon in an HTML string: its own image gives way to its type's drawing. It takes whether the
 * image is the asset's own, never its address: the addresses it writes are the instance's alone.
 */
export function assetIconFallbackAttributes(hasOwnIcon: boolean, assetType: string | null | undefined, onExhausted: 'display' | 'visibility' = 'display'): string {
    return iconFallbackAttributes(hasOwnIcon ? [getAssetTypeIconUrl(assetType)] : [], onExhausted);
}

/** The same for the icon of a price or rate source, or of an import plugin: its image gives way to the generic one. */
export function sourceIconFallbackAttributes(): string {
    return iconFallbackAttributes([GENERIC_SOURCE_ICON_URL]);
}
