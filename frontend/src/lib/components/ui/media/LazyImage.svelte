<script lang="ts">
    /**
     * LazyImage - Image loading with placeholder, fallback, and optional preview cache.
     *
     * Two modes:
     * - Normal: pass `src` — renders <img> with lazy loading placeholder.
     * - Cache-aware: pass `fileId` + `previewUrl` — fetches as blob, caches objectUrl,
     *   reuses higher-res cached previews for lower-res requests.
     */

    import {cachePreview, extractFileIdFromUrl, getCachedPreview, parsePreviewWidth} from '$lib/stores/files/imagePreviewCache';
    import {imagePlaceholderColors} from '$lib/theme/drawnColors';
    import {chartRoles} from '$lib/theme/roleColors';
    import {isDarkTheme, onChartColorsChange, onThemeClassChange} from '$lib/theme/themeMode';

    interface Props {
        /** Normal mode: direct image URL */
        src?: string;
        alt?: string;
        fallback?: string;
        placeholder?: 'generic' | 'avatar' | 'broker' | 'icon';
        width?: string;
        height?: string;
        rounded?: boolean;
        circle?: boolean;
        /** Cache mode: file UUID (both fileId and previewUrl required) */
        fileId?: string;
        /** Cache mode: full preview URL e.g. `${file.url}?img_preview=120x120` */
        previewUrl?: string;
        /** What the image's request says about this page: an address typed by the user learns nothing. */
        referrerpolicy?: ReferrerPolicy;
    }

    let {src = '', alt = '', fallback = '', placeholder = 'generic', width = '100%', height = '100%', rounded = false, circle = false, fileId, previewUrl, referrerpolicy}: Props = $props();

    let loaded = $state(false);
    let imgElement: HTMLImageElement | undefined = $state(undefined);
    let resolvedSrc = $state('');

    // Determine if we're in cache mode
    const cacheMode = $derived(!!(fileId && previewUrl));

    // The placeholder's colours are roles. An SVG data URL cannot follow a `var()`, so they are read on the container
    // while the placeholder shows, and again at a theme switch or a Designer Lab edit (contract C4) until it goes.
    let container: HTMLDivElement | undefined = $state(undefined);
    let placeholderColors = $state(imagePlaceholderColors(chartRoles(isDarkTheme())));

    $effect(() => {
        if (loaded) return;
        const scope = container;
        const refresh = () => (placeholderColors = imagePlaceholderColors(chartRoles(isDarkTheme(), scope)));
        refresh();
        const themeChange = onThemeClassChange(refresh);
        const labChange = onChartColorsChange(refresh);
        return () => {
            themeChange.disconnect();
            labChange.disconnect();
        };
    });

    // Placeholder SVGs
    const placeholders: Record<string, string> = $derived({
        generic: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" fill="none">
            <rect width="100" height="100" fill="${placeholderColors.background}"/>
            <path d="M30 65 L50 40 L70 65" stroke="${placeholderColors.shape}" stroke-width="3" fill="none"/>
            <circle cx="35" cy="35" r="8" fill="${placeholderColors.shape}"/>
        </svg>`,
        avatar: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" fill="none">
            <rect width="100" height="100" fill="${placeholderColors.background}"/>
            <circle cx="50" cy="35" r="18" fill="${placeholderColors.shape}"/>
            <ellipse cx="50" cy="85" rx="30" ry="25" fill="${placeholderColors.shape}"/>
        </svg>`,
        broker: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" fill="none">
            <rect width="100" height="100" fill="${placeholderColors.background}"/>
            <rect x="20" y="25" width="60" height="50" rx="5" stroke="${placeholderColors.shape}" stroke-width="3" fill="none"/>
            <path d="M35 50 h30 M35 60 h20" stroke="${placeholderColors.shape}" stroke-width="3"/>
        </svg>`,
        icon: `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" fill="none">
            <rect width="100" height="100" fill="${placeholderColors.background}" rx="10"/>
            <circle cx="50" cy="50" r="25" stroke="${placeholderColors.shape}" stroke-width="3" fill="none"/>
        </svg>`,
    });

    const placeholderDataUrl = $derived(`data:image/svg+xml,${encodeURIComponent(placeholders[placeholder])}`);

    const containerClass = $derived(['lazy-image-container', rounded ? 'rounded-lg' : '', circle ? 'rounded-full' : '', 'overflow-hidden'].filter(Boolean).join(' '));

    // Normal mode: auto-detect preview URLs for caching, or plain src passthrough
    $effect(() => {
        if (cacheMode) return;

        // Try auto-detect: if src is a preview URL, use blob cache
        const detectedFileId = src ? extractFileIdFromUrl(src) : null;
        const detectedWidth = src ? parsePreviewWidth(src) : 0;

        if (detectedFileId && detectedWidth > 0) {
            // Auto-detected preview URL → use cache logic
            loaded = false;

            const cached = getCachedPreview(detectedFileId, detectedWidth);
            if (cached) {
                resolvedSrc = cached;
                loaded = true;
                return;
            }

            const controller = new AbortController();
            fetch(src, {signal: controller.signal, priority: 'low'})
                .then((r) => {
                    if (!r.ok) throw new Error(`HTTP ${r.status}`);
                    return r.blob();
                })
                .then((blob) => {
                    if (controller.signal.aborted) return;
                    const objectUrl = URL.createObjectURL(blob);
                    cachePreview(detectedFileId, objectUrl, detectedWidth);
                    resolvedSrc = objectUrl;
                })
                // The placeholder stays.
                .catch(() => {});

            return () => {
                controller.abort();
            };
        }

        // Plain mode: no caching, just pass src through
        resolvedSrc = src;
        loaded = false;
    });

    // Cache mode: check cache first, then fetch as blob
    $effect(() => {
        if (!cacheMode) return;

        const currentFileId = fileId!;
        const currentPreviewUrl = previewUrl!;
        const requestedWidth = parsePreviewWidth(currentPreviewUrl);

        // Reset state for new image
        loaded = false;

        // Check cache
        const cached = getCachedPreview(currentFileId, requestedWidth);
        if (cached) {
            resolvedSrc = cached;
            loaded = true;
            return;
        }

        // Fetch from backend as blob, at low priority: a folder asks for all its thumbnails at once and the browser runs
        // six requests at a time, so the preview the user opens would wait behind every one of them.
        const controller = new AbortController();
        fetch(currentPreviewUrl, {signal: controller.signal, priority: 'low'})
            .then((r) => {
                if (!r.ok) throw new Error(`HTTP ${r.status}`);
                return r.blob();
            })
            .then((blob) => {
                if (controller.signal.aborted) return;
                const objectUrl = URL.createObjectURL(blob);
                cachePreview(currentFileId, objectUrl, requestedWidth);
                resolvedSrc = objectUrl;
            })
            // The placeholder stays.
            .catch(() => {});

        return () => {
            controller.abort();
        };
    });

    function handleLoad() {
        loaded = true;
    }

    function handleError() {
        if (fallback && imgElement && imgElement.getAttribute('src') !== fallback) {
            imgElement.src = fallback;
        }
    }
</script>

<div bind:this={container} class={containerClass} style="width: {width}; height: {height};">
    <!-- An image that cannot load keeps its placeholder: the circle of an avatar is never left empty. -->
    {#if !loaded}
        <img src={placeholderDataUrl} {alt} class="placeholder-img" />
    {/if}

    <img {alt} bind:this={imgElement} class="actual-img" class:hidden={!loaded} class:loaded onerror={handleError} onload={handleLoad} {referrerpolicy} src={resolvedSrc} />
</div>

<style>
    .lazy-image-container {
        position: relative;
        display: block;
        /* Transparent background to avoid border in dark mode */
        background-color: transparent;
    }

    .placeholder-img {
        width: 100%;
        height: 100%;
        object-fit: cover;
    }

    .actual-img {
        width: 100%;
        height: 100%;
        object-fit: cover;
        opacity: 0;
        transition: opacity 0.3s ease-in-out;
    }

    .actual-img.loaded {
        opacity: 1;
    }

    .actual-img.hidden {
        position: absolute;
        top: 0;
        left: 0;
    }
</style>
