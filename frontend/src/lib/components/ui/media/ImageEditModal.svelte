<!--
  ImageEditModal - Modal for editing/cropping images before upload

  Features:
  - Wraps ImageCropper with modal UI
  - Preset configurations for different use cases
  - Handles upload to backend and returns URL
  - Editable output size with scale factor
  - Preview ellipse overlay for circular crops
  - Quality control for JPEG/WebP
  - The standard buttons (85 BTN-2b): the ✕ is `CloseButton`; the presets, the ratios and the round preview are toggles
    (`pressed`); while the editor is not ready (`editReady`) the controls say why they are off (`reason`), the confirm
    stays natively disabled; the confirm is `busy` while it uploads
-->
<script lang="ts">
    import {untrack} from 'svelte';
    import {_} from '$lib/i18n';
    import {Eye, EyeOff, Loader2, Lock, Minus, Plus, RefreshCw, Upload} from 'lucide-svelte';
    import {uploadFile} from '$lib/utils/files/upload';
    import StorageLimitRefusal from '$lib/components/ui/feedback/StorageLimitRefusal.svelte';
    import {storageLimitNumbersOfError, type StorageLimitNumbers} from '$lib/utils/files/storageLimit';
    import ImageCropper from './ImageCropper.svelte';
    import ModalBase from '$lib/components/ui/modals/ModalBase.svelte';
    import Button from '$lib/components/ui/button/Button.svelte';
    import ButtonGroup from '$lib/components/ui/button/ButtonGroup.svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import {blobToFile, getCroppedImageFromCropper, IMAGE_PRESETS, type PresetName} from '$lib/utils/files/imageCrop';
    import type {UploadScope} from '$lib/types';

    import {numericArrows} from '$lib/actions/numericArrows';
    interface Props {
        open?: boolean;
        zIndex?: number;
        file?: File | null;
        preset?: PresetName;
        customConfig?: Partial<{aspectRatio: number; outputWidth: number | null; outputHeight: number | null; outputQuality: number}> | null;
        allowPresetChange?: boolean;
        uploadOnComplete?: boolean;
        /** Who sees the uploaded image: common for the image pickers (icons, logos, photos, avatars); the Files page passes personal */
        scope?: UploadScope;
        /** The cropped image is ready; `url` is null when it was not uploaded here. */
        oncomplete?: (detail: {url: string | null; file: File}) => void;
        oncancel?: () => void;
        onerror?: (detail: {message: string}) => void;
    }

    let {open = false, zIndex = 50, file = null, preset = 'custom', customConfig = null, allowPresetChange = true, uploadOnComplete = true, scope = 'common', oncomplete, oncancel, onerror}: Props = $props();

    const presetOptions: Array<{value: PresetName; labelKey: string}> = [
        {value: 'avatar', labelKey: 'common.avatar'},
        {value: 'broker-icon', labelKey: 'common.icon'},
        {value: 'custom', labelKey: 'common.custom'},
    ];

    /** A ratio is written as numbers (no translation); the free one has a word: `labelKey`. `id` is its test id. */
    const aspectOptions: Array<{value: number; id: string; label?: string; labelKey?: string}> = [
        {value: 1, id: '1x1', label: '1:1'},
        {value: 16 / 9, id: '16x9', label: '16:9'},
        {value: 4 / 3, id: '4x3', label: '4:3'},
        {value: 3 / 4, id: '3x4', label: '3:4'},
        {value: 0, id: 'free', labelKey: 'uploads.aspectFree'},
    ];

    // Internal state
    let imageSrc = $state<string | null>(null);
    // The instance, as `bind:this` gives it: raw, never proxied
    let cropper = $state.raw<ReturnType<typeof ImageCropper>>();
    let isUploading = $state(false);
    let error = $state<string | null>(null);
    /** C9-1: the space limit refused the upload: said here, in the dialog, with what to do. */
    let refusal = $state.raw<StorageLimitNumbers | null>(null);
    let currentPreset = $state<PresetName>(untrack(() => preset));
    let hasChanges = $state(false);
    let showCloseConfirm = $state(false);

    // File name editing
    let editedFileName = $state('');
    let outputFormat = $state<'png' | 'jpeg' | 'webp'>('png');
    let outputQuality = $state(90);

    // Output size (editable)
    let outputWidth = $state<number | null>(null);
    let outputHeight = $state<number | null>(null);

    // Selection dimensions (from cropper)
    let selectionWidth = $state(0);
    let selectionHeight = $state(0);

    // Image original dimensions (from cropper)
    let imageWidth = $state(0);
    let imageHeight = $state(0);

    // Preview ellipse
    let showEllipsePreview = $state(false);

    // Current aspect ratio for aspect buttons
    let currentAspect = $state(1);

    // Track first initialization to auto-resetAll
    let needsInit = true;

    /**
     * The cropper reports `data-cropper-ready` as soon as it can paint, but this modal keeps
     * discarding change events for ~500ms after that while it runs its own `resetAll` pass.
     * Edits made in that window are silently dropped (`hasChanges` stays false), so the state
     * has to be observable: `aria-busy` for assistive tech, `data-edit-ready` for anything
     * that needs to know when an edit will actually be recorded.
     */
    let editReady = $state(false);

    // Initialize when file changes
    $effect.pre(() => {
        if (!file || !open) return;
        const nameParts = file.name.split('.');
        if (nameParts.length > 1) nameParts.pop();
        editedFileName = nameParts.join('.');
        if (file.type === 'image/jpeg') outputFormat = 'jpeg';
        else if (file.type === 'image/webp') outputFormat = 'webp';
        else outputFormat = 'png';
    });

    // Reset state when modal opens
    $effect.pre(() => {
        if (!open) return;
        currentPreset = preset;
        hasChanges = false;
        showCloseConfirm = false;
        showEllipsePreview = preset === 'avatar' || preset === 'broker-icon';
        needsInit = true;
        editReady = false;
    });

    // Computed config from preset
    const config = $derived(customConfig ? {...IMAGE_PRESETS[currentPreset], ...customConfig} : IMAGE_PRESETS[currentPreset]);

    // Update output size when preset changes (the fields stay editable)
    $effect.pre(() => {
        const next = config;
        if (next.outputWidth && next.outputHeight) {
            outputWidth = next.outputWidth;
            outputHeight = next.outputHeight;
        } else {
            outputWidth = null;
            outputHeight = null;
        }
        outputQuality = Math.round(next.outputQuality * 100);
        currentAspect = next.aspectRatio;
    });

    // Computed scale factor — always show when output differs from selection
    const scaleFactor = $derived.by(() => {
        const ow = outputWidth || selectionWidth;
        const sw = selectionWidth;
        if (!sw || sw === 0) return 1;
        return ow / sw;
    });

    // Effective output (what will actually be produced)
    const effectiveOutputWidth = $derived(outputWidth || selectionWidth);
    const effectiveOutputHeight = $derived(outputHeight || selectionHeight);

    // Load image
    $effect.pre(() => {
        const next = file;
        if (next && open) untrack(() => loadImage(next));
    });
    $effect.pre(() => {
        if (!open && imageSrc) untrack(cleanup);
    });

    function loadImage(f: File) {
        if (imageSrc) URL.revokeObjectURL(imageSrc);
        imageSrc = URL.createObjectURL(f);
        error = null;
        refusal = null;
    }

    function cleanup() {
        if (imageSrc) {
            URL.revokeObjectURL(imageSrc);
            imageSrc = null;
        }
        error = null;
        refusal = null;
        isUploading = false;
    }

    function handleCancel() {
        cleanup();
        oncancel?.();
    }

    function requestClose() {
        if (hasChanges) {
            showCloseConfirm = true;
        } else {
            handleCancel();
        }
    }

    function confirmClose() {
        showCloseConfirm = false;
        handleCancel();
    }

    function cancelClose() {
        showCloseConfirm = false;
    }

    let suppressChanges = false;

    function handleCropperChange(detail: {selection: {width: number; height: number}}) {
        if (detail?.selection) {
            selectionWidth = Math.round(detail.selection.width);
            selectionHeight = Math.round(detail.selection.height);
        }
        // Sync image dimensions from cropper
        const dims = cropper?.getImageDimensions?.();
        if (dims) {
            imageWidth = dims.width;
            imageHeight = dims.height;
        }

        // Auto-resetAll on first init to align selection properly
        if (needsInit && cropper?.resetAll) {
            needsInit = false;
            suppressChanges = true;
            // Small delay to let cropper finish its initial setup
            setTimeout(() => {
                cropper?.resetAll?.();
                hasChanges = false; // Reset the changes flag after init
                // Keep suppressing for a bit longer to catch post-resetAll events
                setTimeout(() => {
                    suppressChanges = false;
                    editReady = true;
                }, 300);
            }, 200);
            return;
        }

        if (!suppressChanges) {
            hasChanges = true;
        }
    }

    function handleOutputWidthInput(e: Event) {
        const val = parseInt((e.target as HTMLInputElement).value);
        if (isNaN(val) || val <= 0) return;
        const w = Math.min(val, selectionWidth || val);
        outputWidth = w;
        if (selectionWidth > 0 && selectionHeight > 0) {
            const ratio = selectionWidth / selectionHeight;
            outputHeight = Math.round(w / ratio);
        }
        hasChanges = true;
    }

    function handleOutputHeightInput(e: Event) {
        const val = parseInt((e.target as HTMLInputElement).value);
        if (isNaN(val) || val <= 0) return;
        const h = Math.min(val, selectionHeight || val);
        outputHeight = h;
        if (selectionWidth > 0 && selectionHeight > 0) {
            const ratio = selectionWidth / selectionHeight;
            outputWidth = Math.round(h * ratio);
        }
        hasChanges = true;
    }

    function handleScaleInput(e: Event) {
        const val = parseFloat((e.target as HTMLInputElement).value);
        if (isNaN(val) || val <= 0 || val > 1) return;
        outputWidth = Math.round(selectionWidth * val);
        outputHeight = Math.round(selectionHeight * val);
        hasChanges = true;
    }

    function incrementQuality() {
        outputQuality = Math.min(100, outputQuality + 10);
        hasChanges = true;
    }

    function decrementQuality() {
        outputQuality = Math.max(10, outputQuality - 10);
        hasChanges = true;
    }

    function selectPreset(p: PresetName) {
        currentPreset = p;
        showEllipsePreview = p === 'avatar' || p === 'broker-icon';
        // Apply aspect ratio to cropper
        const presetConfig = IMAGE_PRESETS[p];
        if (cropper?.selectAspect) {
            cropper.selectAspect(presetConfig.aspectRatio);
        }
        currentAspect = presetConfig.aspectRatio;
        hasChanges = true;
    }

    function selectAspectRatio(value: number) {
        currentAspect = value;
        if (cropper?.selectAspect) {
            cropper.selectAspect(value);
        }
        hasChanges = true;
    }

    async function handleUpload() {
        if (!imageSrc || !file) return;
        const cropperInstance = cropper?.getCropper?.();
        if (!cropperInstance) {
            error = $_('uploads.editorNotReady');
            return;
        }

        isUploading = true;
        error = null;
        refusal = null;

        try {
            const blob = await getCroppedImageFromCropper(cropperInstance, outputWidth, outputHeight, outputFormat, outputQuality / 100);
            const finalFileName = `${editedFileName || 'image'}.${outputFormat === 'jpeg' ? 'jpg' : outputFormat}`;
            const croppedFile = blobToFile(blob, finalFileName);

            if (!uploadOnComplete) {
                cleanup();
                oncomplete?.({url: null, file: croppedFile});
                return;
            }

            const uploadedUrl = await uploadFile(croppedFile, `Cropped image (${currentPreset})`, scope);
            cleanup();
            oncomplete?.({url: uploadedUrl, file: croppedFile});
        } catch (err) {
            console.error('Upload failed:', err);
            error = err instanceof Error ? err.message : $_('uploads.uploadFailed');
            refusal = storageLimitNumbersOfError(err);
            onerror?.({message: error});
        } finally {
            isUploading = false;
        }
    }

    const modalTitle = $derived($_(config.titleKey));
    /** Why the controls are off while the editor gets ready (D5): said at the first tap, click or keyboard focus. */
    const notReadyReason = $derived(editReady ? undefined : $_('uploads.editorNotReady'));
</script>

<ModalBase maxWidth="800px" noTransition={false} onRequestClose={requestClose} open={open && !!imageSrc} {zIndex}>
    <div aria-labelledby="modal-title" aria-modal="true" aria-busy={!editReady} class="modal-content-inner" data-edit-ready={editReady || undefined} data-testid="image-edit-modal" role="dialog">
        <!-- Header -->
        <div class="modal-header">
            <h2 class="modal-title" id="modal-title">{modalTitle}</h2>
            <div class="header-actions">
                {#if hasChanges}
                    <Button label={$_('common.resetAllChanges')} icon={RefreshCw} display="icon" variant="ghost" tone="warning" reason={notReadyReason} reasonCode="edit-not-ready" onclick={() => cropper?.resetAll?.()} data-testid="image-edit-reset" />
                {/if}
                <CloseButton onclick={requestClose} data-testid="image-edit-close" />
            </div>
        </div>

        <!-- Body -->
        <div class="modal-body">
            <!-- Row 1: File name + quality (if JPEG/WebP) -->
            <div class="filename-row">
                <div class="filename-editor">
                    <input bind:value={editedFileName} class="filename-input" data-testid="image-edit-filename" disabled={!editReady} oninput={() => (hasChanges = true)} placeholder="image" type="text" />
                    <select bind:value={outputFormat} class="format-select" data-testid="image-edit-format" disabled={!editReady} onchange={() => (hasChanges = true)}>
                        <option value="png">.png</option>
                        <option value="jpeg">.jpg</option>
                        <option value="webp">.webp</option>
                    </select>
                </div>
                {#if outputFormat !== 'png'}
                    <ButtonGroup label={$_('uploads.quality')} class="shrink-0 items-center" data-testid="image-edit-quality">
                        <Button label={$_('uploads.qualityDown')} icon={Minus} display="icon" size="sm" reason={notReadyReason} reasonCode="edit-not-ready" onclick={decrementQuality} data-testid="image-edit-quality-down" />
                        <span class="quality-value">{outputQuality}%</span>
                        <Button label={$_('uploads.qualityUp')} icon={Plus} display="icon" size="sm" reason={notReadyReason} reasonCode="edit-not-ready" onclick={incrementQuality} data-testid="image-edit-quality-up" />
                    </ButtonGroup>
                {/if}
            </div>

            <!-- Cropper with ellipse preview toggle on left -->
            <div class="cropper-section">
                <!-- Ellipse toggle - LEFT side -->
                <div class="ellipse-toggle-slot">
                    <Button
                        label={$_('uploads.ellipsePreview')}
                        icon={showEllipsePreview ? Eye : EyeOff}
                        display="icon"
                        variant="secondary"
                        pressed={showEllipsePreview}
                        reason={notReadyReason}
                        reasonCode="edit-not-ready"
                        tipPosition="right"
                        onclick={() => (showEllipsePreview = !showEllipsePreview)}
                        data-testid="image-edit-ellipse-toggle"
                    />
                </div>

                <ImageCropper aspectRatio={config.aspectRatio} bind:this={cropper} imageSrc={imageSrc || ''} onchange={handleCropperChange} showPreviewEllipse={showEllipsePreview} showRotateControls={true} showZoomSlider={true} />

                <!--
                    Init guard. handleCropperChange() calls resetAll() ~200 ms after the
                    cropper first reports, so a crop/rotate/zoom made in that window is
                    thrown away without a word. The cropper is not a form control, so
                    `disabled` cannot reach it — an overlay is the only way to say "not
                    yet". It disappears with editReady (~500 ms).
                -->
                {#if !editReady}
                    <div aria-hidden="true" class="cropper-guard" data-testid="image-edit-init-guard">
                        <Loader2 class="animate-spin" size={24} />
                    </div>
                {/if}
            </div>

            <!-- === BOTTOM PANEL (2 columns) === -->
            <div class="bottom-panel" data-testid="image-edit-controls-panel">
                <!-- Left column: Info (Input/Selection) + Output/Scale -->
                <div class="panel-col">
                    <div class="panel-row info-row">
                        <span class="panel-label">{$_('uploads.inputSize')}:</span>
                        <span class="info-value">{imageWidth} × {imageHeight} px</span>
                    </div>
                    <div class="panel-row info-row">
                        <span class="panel-label">{$_('uploads.selectionSize')}:</span>
                        <span class="info-value">{selectionWidth} × {selectionHeight} px</span>
                    </div>

                    <div class="panel-row">
                        <span class="panel-label">{$_('uploads.outputSize')}:</span>
                        <div class="dimensions-group">
                            <input class="dim-input" disabled={!editReady} max={selectionWidth || 9999} min="1" oninput={handleOutputWidthInput} type="number" use:numericArrows value={effectiveOutputWidth} />
                            <span class="dim-sep">×</span>
                            <input class="dim-input" disabled={!editReady} max={selectionHeight || 9999} min="1" oninput={handleOutputHeightInput} type="number" use:numericArrows value={effectiveOutputHeight} />
                            <span class="dim-unit">px</span>
                            <Lock class="lock-icon" size={12} />
                        </div>
                    </div>

                    <div class="panel-row">
                        <span class="panel-label">{$_('uploads.scale')}:</span>
                        <div class="scale-group">
                            <!-- Spacer to align with the Y (second) dim-input -->
                            <span class="scale-spacer"></span>
                            <span class="scale-x">×</span>
                            <input class="scale-input" disabled={!editReady} max="1" min="0.01" oninput={handleScaleInput} step="0.01" type="number" use:numericArrows={{step: 0.01}} value={scaleFactor.toFixed(2)} />
                        </div>
                    </div>
                </div>

                <!-- Right column: Preset + Aspect ratio -->
                <div class="panel-col">
                    {#if allowPresetChange}
                        <div class="panel-row">
                            <span class="panel-label">{$_('uploads.outputPreset')}:</span>
                            <div class="preset-buttons" data-testid="image-edit-preset-row">
                                {#each presetOptions as opt}
                                    <Button label={$_(opt.labelKey)} size="xs" dense pressed={currentPreset === opt.value} reason={notReadyReason} reasonCode="edit-not-ready" onclick={() => selectPreset(opt.value)} data-testid="image-edit-preset-{opt.value}" />
                                {/each}
                            </div>
                        </div>
                    {/if}

                    {#if currentPreset === 'custom'}
                        <div class="panel-row">
                            <span class="panel-label">{$_('uploads.aspectRatio')}:</span>
                            <div class="aspect-buttons" data-testid="image-edit-aspect-row">
                                {#each aspectOptions as opt}
                                    <Button label={opt.labelKey ? $_(opt.labelKey) : (opt.label ?? '')} size="xs" dense pressed={currentAspect === opt.value} reason={notReadyReason} reasonCode="edit-not-ready" onclick={() => selectAspectRatio(opt.value)} data-testid="image-edit-aspect-{opt.id}" />
                                {/each}
                            </div>
                        </div>
                    {/if}
                </div>
            </div>

            {#if refusal}
                <StorageLimitRefusal numbers={refusal} />
            {:else if error}
                <div class="error-message">{error}</div>
            {/if}
        </div>

        <!-- Footer -->
        <div class="modal-footer">
            <Button label={$_('common.cancel')} variant="secondary" disabled={isUploading} onclick={requestClose} data-testid="image-edit-cancel" />
            <Button label={$_(uploadOnComplete ? 'uploads.cropAndUpload' : 'uploads.crop')} icon={Upload} variant="primary" disabled={!editReady} busy={isUploading} busyLabel={$_('common.uploading')} onclick={handleUpload} data-testid="image-edit-confirm" />
        </div>
    </div>
</ModalBase>

<!-- Confirmation dialog for closing with unsaved changes -->
<ModalBase maxWidth="sm" onRequestClose={cancelClose} open={showCloseConfirm} zIndex={zIndex + 10}>
    <div class="confirm-dialog" data-testid="image-edit-confirm-dialog">
        <div class="confirm-header">
            <span class="confirm-icon">⚠️</span>
            <h3>{$_('common.discardChanges')}</h3>
        </div>
        <p class="confirm-message">
            {$_('common.discardChangesMessage')}
        </p>
        <div class="confirm-actions">
            <Button label={$_('common.cancel')} variant="secondary" onclick={cancelClose} data-testid="image-edit-discard-cancel" />
            <Button label={$_('common.discardAndClose')} variant="warning" onclick={confirmClose} data-testid="image-edit-discard-confirm" />
        </div>
    </div>
</ModalBase>

<style>
    /* Backdrop and outer modal-content handled by ModalBase */
    .modal-content-inner {
        display: flex;
        flex-direction: column;
        overflow: hidden;
        max-height: 90vh;
    }

    /* Header */
    .modal-header {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.625rem 1rem;
        border-bottom: 1px solid var(--lf-border-subtle);
        flex-shrink: 0;
    }

    .modal-title {
        font-size: 1rem;
        font-weight: 600;
        color: var(--lf-text-primary);
        margin: 0;
    }

    .header-actions {
        display: flex;
        align-items: center;
        gap: 0.25rem;
    }

    /* Body */
    .modal-body {
        flex: 1;
        overflow-y: auto;
        padding: 0.75rem 1rem;
        min-height: 0;
        display: flex;
        flex-direction: column;
        gap: 0.5rem;
    }

    /* Filename row: [input.ext] [quality?] */
    .filename-row {
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }

    .filename-editor {
        display: flex;
        flex: 1;
        min-width: 0;
    }

    .filename-input {
        flex: 1;
        padding: 0.375rem 0.5rem;
        font-size: 0.8125rem;
        border: 1px solid var(--lf-border-input);
        border-right: none;
        border-radius: 0.375rem 0 0 0.375rem;
        background: var(--lf-surface-field);
        color: var(--lf-text-primary);
        outline: none;
    }

    .filename-input::placeholder {
        color: var(--lf-text-placeholder);
    }

    .filename-input:focus {
        border-color: var(--lf-focus);
    }

    .format-select {
        padding: 0.375rem 0.5rem;
        font-size: 0.8125rem;
        border: 1px solid var(--lf-border-input);
        border-radius: 0 0.375rem 0.375rem 0;
        background: var(--lf-surface-panel);
        color: var(--lf-text-primary);
        cursor: pointer;
        outline: none;
    }

    .format-select:focus {
        border-color: var(--lf-focus);
    }

    /* Quality stepper (inline with filename): a ButtonGroup, the value between its two segments */
    .quality-value {
        padding: 0 0.375rem;
        font-size: 0.6875rem;
        font-family: monospace;
        color: var(--lf-text-primary);
        min-width: 32px;
        text-align: center;
    }

    /* Cropper section with eye toggle on LEFT */
    .cropper-section {
        position: relative;
    }

    .cropper-guard {
        position: absolute;
        inset: 0;
        z-index: 10;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: 0.5rem;
        background: color-mix(in oklab, var(--lf-surface-card) 55%, transparent);
        color: var(--lf-link);
        cursor: progress;
    }

    .filename-input:disabled,
    .format-select:disabled,
    .dim-input:disabled,
    .scale-input:disabled {
        cursor: not-allowed;
        opacity: 0.5;
    }

    /* The round-preview toggle, placed over the cropper's top-left corner (the position is the wrapper's, never the button's) */
    .ellipse-toggle-slot {
        position: absolute;
        top: 0.5rem;
        left: 0.5rem;
        z-index: 10;
    }

    /* ========= BOTTOM PANEL (2 columns) ========= */
    .bottom-panel {
        display: grid;
        grid-template-columns: 1fr 1fr;
        gap: 0.5rem 1rem;
        padding: 0.625rem 0.75rem;
        background: var(--lf-surface-panel);
        border-radius: 0.5rem;
    }

    .panel-col {
        display: flex;
        flex-direction: column;
        gap: 0.375rem;
    }

    .panel-row {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        flex-wrap: wrap;
    }

    .panel-label {
        font-size: 0.6875rem;
        font-weight: 500;
        color: var(--lf-text-muted);
        min-width: 48px;
    }

    /* Preset buttons */
    .preset-buttons,
    .aspect-buttons {
        display: flex;
        gap: 0.25rem;
        flex-wrap: wrap;
    }

    /* Dimensions */
    .dimensions-group {
        display: flex;
        align-items: center;
        gap: 0.25rem;
    }

    .dim-input {
        width: 52px;
        padding: 0.1875rem 0.25rem;
        font-size: 0.6875rem;
        font-family: monospace;
        border: 1px solid var(--lf-border-input);
        border-radius: 0.25rem;
        background: var(--lf-surface-field);
        color: var(--lf-text-primary);
        text-align: center;
        outline: none;
    }

    .dim-input:focus {
        border-color: var(--lf-focus);
    }

    .dim-sep {
        color: var(--lf-text-muted);
        font-size: 0.6875rem;
    }

    .dim-unit {
        font-size: 0.625rem;
        color: var(--lf-text-muted);
    }

    :global(.lock-icon) {
        color: var(--lf-text-muted);
        margin-left: 0.125rem;
    }

    /* Scale */
    .scale-group {
        display: flex;
        align-items: center;
        gap: 0.25rem;
    }

    .scale-spacer {
        width: 52px; /* matches dim-input width */
        display: inline-block;
    }

    .scale-x {
        font-size: 0.625rem;
        color: var(--lf-text-muted);
    }

    .scale-input {
        width: 56px;
        padding: 0.1875rem 0.25rem;
        font-size: 0.6875rem;
        font-family: monospace;
        border: 1px solid var(--lf-border-input);
        border-radius: 0.25rem;
        background: var(--lf-surface-field);
        color: var(--lf-text-primary);
        text-align: center;
        outline: none;
    }

    .scale-input:focus {
        border-color: var(--lf-focus);
    }

    /* Info values (right column) */
    .info-row {
        gap: 0.375rem;
    }

    .info-value {
        font-size: 0.6875rem;
        font-family: monospace;
        color: var(--lf-text-secondary);
    }

    /* Error */
    .error-message {
        padding: 0.5rem 0.75rem;
        background-color: var(--lf-danger-soft);
        border: 1px solid var(--lf-danger-line);
        border-radius: 0.375rem;
        color: var(--lf-danger-on-soft);
        font-size: 0.8125rem;
    }

    /* Footer */
    .modal-footer {
        display: flex;
        justify-content: flex-end;
        gap: 0.5rem;
        padding: 0.625rem 1rem;
        border-top: 1px solid var(--lf-border-subtle);
        background: var(--lf-surface-panel);
        flex-shrink: 0;
    }

    :global(.animate-spin) {
        animation: spin 1s linear infinite;
    }

    @keyframes spin {
        from {
            transform: rotate(0deg);
        }
        to {
            transform: rotate(360deg);
        }
    }

    /* Confirmation Dialog — backdrop handled by ModalBase */
    .confirm-dialog {
        background: var(--lf-surface-card);
        border-radius: 0.75rem;
        padding: 1.5rem;
        width: 100%;
    }

    .confirm-header {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        margin-bottom: 0.75rem;
    }

    .confirm-icon {
        font-size: 1.5rem;
    }

    .confirm-header h3 {
        margin: 0;
        font-size: 1rem;
        font-weight: 600;
        color: var(--lf-warning);
    }

    .confirm-message {
        color: var(--lf-text-muted);
        margin-bottom: 1.5rem;
        line-height: 1.5;
    }

    .confirm-actions {
        display: flex;
        justify-content: flex-end;
        gap: 0.75rem;
    }

    /* Mobile: single column */
    @media (max-width: 520px) {
        .bottom-panel {
            grid-template-columns: 1fr;
        }
    }
</style>
