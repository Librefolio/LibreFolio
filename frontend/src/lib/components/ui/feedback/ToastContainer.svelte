<!--
  ToastContainer — renders active toast notifications at top-center.
  Place once in the app layout. Toasts auto-dismiss with visual countdown bar.

  Screen readers (H-18): each toast's icon and message sit in one live element, an error in
  role="alert" (assertive: it interrupts), every other variant in role="status" (polite: read when
  the reader is idle); the dismiss button stays outside it, so its label is not read as part of the
  message; it is the standard CloseButton on the toast's tint (85 BTN-2d), named common.close. The stack is always in the DOM, even empty, so the toasts arrive in a parent that exists.

  Usage (from any component):
    import { toasts } from '$lib/stores/app/toastStore.svelte';
    toasts.success('Done!');
    toasts.error('Failed', 10000);
-->
<script lang="ts">
    import {fly} from 'svelte/transition';
    import {toasts, type ToastVariant} from '$lib/stores/app/toastStore.svelte';
    import {sanitizeHtml} from '$lib/utils/core/sanitizeHtml';
    import {AlertCircle, AlertTriangle, CheckCircle, Info} from 'lucide-svelte';
    import CloseButton from '$lib/components/ui/button/CloseButton.svelte';
    import type {ButtonTone} from '$lib/components/ui/button/buttonClasses';
    import {STATUS_TONES} from '$lib/theme/toneClasses';

    const variantStyles: Record<ToastVariant, (typeof STATUS_TONES.toast)[ToastVariant]> = STATUS_TONES.toast;

    const variantIcons: Record<ToastVariant, typeof AlertTriangle> = {
        success: CheckCircle,
        error: AlertCircle,
        warning: AlertTriangle,
        info: Info,
    };

    /** The state a toast's ✕ stands on: an error toast is the danger tint. */
    const variantTints: Record<ToastVariant, ButtonTone> = {
        success: 'success',
        error: 'danger',
        warning: 'warning',
        info: 'info',
    };

    /**
     * Swipe-to-dismiss.
     *
     * The ✕ is a 12px target in a corner — fine with a mouse, poor with a thumb. Dragging
     * the toast away is the gesture people already expect from a notification, so the
     * pointer handlers below add it for right, left and up. The ✕ stays exactly as it is:
     * it is the keyboard- and screen-reader-reachable path, and a gesture can never be that.
     *
     * Pointer events (not touch events) so the same code covers finger, pen and mouse.
     */
    const SWIPE_THRESHOLD_PX = 60;

    let drag = $state<{id: string; startX: number; startY: number; dx: number; dy: number} | null>(null);

    function onPointerDown(event: PointerEvent, id: string) {
        // Native links must retain their click instead of becoming swipe gestures.
        if (event.button !== 0) return;
        if ((event.target as HTMLElement | null)?.closest('button, a')) return;
        drag = {id, startX: event.clientX, startY: event.clientY, dx: 0, dy: 0};
        (event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
    }

    function onPointerMove(event: PointerEvent, id: string) {
        if (!drag || drag.id !== id) return;
        drag = {...drag, dx: event.clientX - drag.startX, dy: event.clientY - drag.startY};
    }

    function onPointerUp(event: PointerEvent, id: string) {
        if (!drag || drag.id !== id) return;
        const {dx, dy} = drag;
        drag = null;
        (event.currentTarget as HTMLElement).releasePointerCapture?.(event.pointerId);
        // Up counts only when it dominates: a mostly-horizontal drag should not be read
        // as "up" just because it drifted.
        const dismissed = Math.abs(dx) >= SWIPE_THRESHOLD_PX || (-dy >= SWIPE_THRESHOLD_PX && -dy > Math.abs(dx));
        if (dismissed) toasts.dismiss(id);
    }

    function dragStyle(id: string): string {
        if (!drag || drag.id !== id) return '';
        const {dx, dy} = drag;
        // Follow the finger horizontally, but only upwards vertically — dragging a toast
        // down over the page it belongs to is not a dismissal.
        const ty = Math.min(0, dy);
        const travel = Math.max(Math.abs(dx), -ty);
        const opacity = Math.max(0.35, 1 - travel / (SWIPE_THRESHOLD_PX * 2.5));
        return `transform: translate(${dx}px, ${ty}px); opacity: ${opacity}; transition: none;`;
    }
</script>

<div class="fixed top-4 left-1/2 -translate-x-1/2 z-[9999] flex flex-col gap-2 max-w-sm pointer-events-none" data-testid="toast-region">
    {#each toasts.items as toast (toast.id)}
        {@const Icon = variantIcons[toast.variant]}
        {@const styles = variantStyles[toast.variant]}
        <!-- A group, not a control: the swipe is a shortcut for the pointer, the ✕ is the way for every user. -->
        <div
            role="group"
            class="pointer-events-auto relative rounded-lg shadow-lg overflow-hidden touch-pan-y select-none border {styles.container}"
            data-testid="toast-{toast.variant}"
            onpointercancel={(e) => onPointerUp(e, toast.id)}
            onpointerdown={(e) => onPointerDown(e, toast.id)}
            onpointermove={(e) => onPointerMove(e, toast.id)}
            onpointerup={(e) => onPointerUp(e, toast.id)}
            style={dragStyle(toast.id)}
            transition:fly={{y: -30, duration: 250}}
        >
            <div class="flex flex-col items-center gap-1 px-4 py-3 text-sm leading-snug text-center">
                <div class="flex items-start gap-1.5" role={toast.variant === 'error' ? 'alert' : 'status'} aria-live={toast.variant === 'error' ? 'assertive' : 'polite'} aria-atomic="true">
                    <Icon size={15} class="shrink-0 mt-0.5 {styles.icon}" aria-hidden="true" />
                    <span class="flex-1 whitespace-pre-line text-left">{@html sanitizeHtml(toast.message)}</span>
                </div>
                <div class="absolute top-1.5 right-1.5">
                    <CloseButton size="xs" tint={variantTints[toast.variant]} onclick={() => toasts.dismiss(toast.id)} data-testid="toast-dismiss" />
                </div>
            </div>
            {#if toast.duration > 0}
                <div class="h-0.5 w-full {styles.track}">
                    <div class="h-full toast-countdown-bar {styles.bar}" style="animation-duration: {toast.duration}ms"></div>
                </div>
            {/if}
        </div>
    {/each}
</div>

<style>
    .toast-countdown-bar {
        width: 100%;
        animation-name: shrink;
        animation-timing-function: linear;
        animation-fill-mode: forwards;
    }

    @keyframes shrink {
        from {
            width: 100%;
        }
        to {
            width: 0%;
        }
    }
</style>
