<!--
    The image body of the file preview: the picture, its zoom, and the pan of a zoomed picture, by dragging or with the
    arrow keys. The header's zoom buttons call `zoomIn`, `zoomOut` and `resetZoom` through `bind:this`.
-->
<script lang="ts">
    import type {FilePreviewResponse} from '$lib/types';
    import {normalizeNumber, normalizeString} from './previewFields';

    let {open, preview}: {open: boolean; preview: FilePreviewResponse} = $props();

    let imageZoom = $state(1);
    let imageStage: HTMLDivElement | null = $state(null);
    let imageDragging = $state(false);
    let imageDragPointerId: number | null = null;
    let imageDragStartX = 0;
    let imageDragStartY = 0;
    let imageDragStartScrollLeft = 0;
    let imageDragStartScrollTop = 0;

    const imageWidth = $derived(normalizeNumber(preview.image_width));
    const imageHeight = $derived(normalizeNumber(preview.image_height));
    const imagePreviewSource = $derived(normalizeString(preview.preview_url));
    const imageFullSource = $derived(normalizeString(preview.source_url));
    const imageSource = $derived((imageZoom > 1 ? imageFullSource : imagePreviewSource) || imagePreviewSource || imageFullSource);
    const canPanImage = $derived(imageZoom > 1);
    const imageDisplayWidth = $derived(imageWidth > 0 ? Math.max(Math.round(imageWidth * imageZoom), 1) : null);
    const imageDisplayHeight = $derived(imageHeight > 0 ? Math.max(Math.round(imageHeight * imageZoom), 1) : null);

    $effect(() => {
        if (!open) resetImageViewport();
    });

    $effect(() => {
        const currentImage = open ? normalizeString(preview.source_url) : '';
        if (!currentImage) return;

        resetImageViewport();
        queueMicrotask(() => {
            imageStage?.scrollTo({left: 0, top: 0});
        });
    });

    export function zoomIn() {
        imageZoom = Math.min(imageZoom + 0.25, 4);
    }

    export function zoomOut() {
        imageZoom = Math.max(imageZoom - 0.25, 0.25);
        if (imageZoom <= 1) {
            resetImageViewport();
        }
    }

    export function resetZoom() {
        resetImageViewport();
    }

    function resetImageViewport() {
        imageZoom = 1;
        imageDragging = false;
        releaseImagePointerCapture();
        imageStage?.scrollTo({left: 0, top: 0});
    }

    function startImagePan(event: PointerEvent) {
        if (!canPanImage || !imageStage) return;
        if (event.pointerType === 'mouse' && event.button !== 0) return;

        imageDragging = true;
        imageDragPointerId = event.pointerId;
        imageDragStartX = event.clientX;
        imageDragStartY = event.clientY;
        imageDragStartScrollLeft = imageStage.scrollLeft;
        imageDragStartScrollTop = imageStage.scrollTop;
        imageStage.setPointerCapture?.(event.pointerId);
        event.preventDefault();
    }

    function handleImagePan(event: PointerEvent) {
        if (!imageDragging || !imageStage || imageDragPointerId !== event.pointerId) return;

        event.preventDefault();
        imageStage.scrollLeft = imageDragStartScrollLeft - (event.clientX - imageDragStartX);
        imageStage.scrollTop = imageDragStartScrollTop - (event.clientY - imageDragStartY);
    }

    const PAN_STEP_PX = 40;
    const PAN_KEYS: Record<string, [x: number, y: number]> = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]};

    /** The keyboard's way to do what dragging does: the arrow keys move a zoomed image, wherever the focus is in the dialog. */
    function panWithKeys(event: KeyboardEvent) {
        const step = PAN_KEYS[event.key];
        if (!step || !open || !canPanImage || !imageStage) return;
        if (event.defaultPrevented || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
        event.preventDefault();
        imageStage.scrollLeft += step[0] * PAN_STEP_PX;
        imageStage.scrollTop += step[1] * PAN_STEP_PX;
    }

    function stopImagePan(event: PointerEvent) {
        if (imageDragPointerId !== event.pointerId) return;
        imageDragging = false;
        releaseImagePointerCapture();
    }

    function releaseImagePointerCapture() {
        if (!imageStage || imageDragPointerId === null) {
            imageDragPointerId = null;
            return;
        }

        try {
            imageStage.releasePointerCapture?.(imageDragPointerId);
        } catch {
            // Ignore lost-capture races while closing the modal.
        }
        imageDragPointerId = null;
    }
</script>

<svelte:window onkeydown={panWithKeys} />

<!-- A group, not a control: the pointer drags the zoomed image, and the arrow keys move it from anywhere in the dialog. -->
<div
    class="image-stage"
    class:pannable={canPanImage}
    class:dragging={imageDragging}
    bind:this={imageStage}
    role="group"
    aria-label={preview.filename}
    data-testid="file-preview-image"
    onpointerdown={startImagePan}
    onpointermove={handleImagePan}
    onpointerup={stopImagePan}
    onpointercancel={stopImagePan}
>
    <div class="image-canvas">
        <img src={imageSource} alt={preview.filename} width={imageDisplayWidth ?? undefined} height={imageDisplayHeight ?? undefined} draggable="false" decoding="async" />
    </div>
</div>

<style>
    .image-stage {
        flex: 1;
        min-height: 0;
        overflow: auto;
        border-radius: 0.75rem;
        background: var(--lf-surface-panel);
        padding: 1rem;
        overscroll-behavior: contain;
    }

    .image-stage.pannable {
        cursor: grab;
        touch-action: none;
    }

    .image-stage.dragging,
    .image-stage.dragging * {
        cursor: grabbing;
    }

    .image-canvas {
        width: max-content;
        min-width: 100%;
        min-height: 100%;
        display: flex;
        justify-content: center;
        align-items: flex-start;
    }

    .image-stage img {
        display: block;
        max-width: none;
        user-select: none;
        -webkit-user-drag: none;
        transition:
            width 0.12s ease,
            height 0.12s ease;
    }
</style>
