/**
 * `use:pressable` — the behaviour of the standard button (project 85, BTN-0): tap, long press, mouse, keyboard, the
 * name, the disabled reason. It goes on any clickable element: `Button.svelte` uses it, and so can a menu item, a tab
 * or an option that must show why it is off.
 *
 * | Who | Gesture | Effect |
 * |---|---|---|
 * | finger, pen | tap (released before 500 ms) | the action, on release (the browser's `click`) |
 * | | long press (500 ms within 10 px) | the name (and the help), **no action**: the click that follows is dropped. The name opens above the finger, below only when there is no room above |
 * | | moves over 10 px | nothing: a scroll |
 * | | a tap elsewhere | closes the name, and does its own work |
 * | mouse | rest 500 ms | the name |
 * | | click | the action; closes the name and cancels a pending one until the pointer leaves and comes back |
 * | keyboard | focus brought by Tab | the name, at once (a focus given back by a closing dialog shows nothing) |
 * | | Enter, Space | the action |
 * | | Esc | closes the name |
 *
 * - **Touch is told by `pointerType`**, not by a media query: Playwright's `click()` stays a mouse click in the
 *   `mobile` project, and a tablet with a mouse behaves as a computer.
 * - **A plain `click` with no pointer sequence acts** (a test's `fireEvent.click`, a screen reader, `element.click()`).
 * - **Disabled with a reason** (`reason`): the element keeps `aria-disabled`, the focus and the events; a tap, a
 *   click or a keyboard focus show the reason, and the click is stopped (`preventDefault`: a `submit` does not send).
 * - **Disabled without a reason but reachable** (`off`, an icon-only button): the same, with the name alone.
 * - **Busy**: clicks are stopped (`preventDefault`, a `submit` included), nothing starts twice.
 * - **When the name shows** (77 SEL-D2; 85, R2): only when the word is out of view, in bold on the first line, with the
 *   help or the reason from the second. With the word in view the bubble is the help or the reason alone, on a long press
 *   too; with neither there is no bubble (the long press still does not act).
 * - **A help is the element's description** to a screen reader (`aria-describedby`); the name stays the name.
 * - **A row whose parts carry their own hover tips** (`partTips`: a `Tooltip insideControl` on a badge or a ⚠ inside it):
 *   the parts answer the mouse; this behaviour gives their texts, as the row's `help`, to the finger (long press) and to
 *   the keyboard, and to a screen reader as every help. A row with no help is an ordinary one: a long press on it drops
 *   no click.
 *
 * The click listener runs in the capture phase, so it is ahead of every handler of the element itself (Svelte
 * delegates `onclick` to the root, a legacy `on:click` sits on the element): a dropped click never reaches them.
 * The tooltip is `Tooltip.svelte` in its external-target mode, mounted in the `body` on its first use.
 *
 * The element carries `data-lf-press` while the action lives (`button.css`): no text selection and no callout under a
 * long press, as on `.lf-btn`, for the controls written by hand that use this behaviour without the recipe (a tab, an
 * option, a row of a picker — testlist 02/12, 2.6). An attribute, not a class: Svelte rewrites a dynamic `class` whole.
 */
import {mount, unmount} from 'svelte';
import type {Action} from 'svelte/action';
import Tooltip from '$lib/components/ui/feedback/Tooltip.svelte';
import {attachDescription, descriptionText} from '$lib/components/ui/feedback/describedBy';
import {escapeHtml, hasFormula, renderInlineMath} from '$lib/utils/inlineMath';
import {whenKatexReady} from '$lib/utils/katexLoader.svelte';
import './button.css';

/** A long press lasts this long, the same everywhere in the app. */
export const LONG_PRESS_MS = 500;
/** A finger that moves more than this is scrolling, not pressing. */
export const MOVE_TOLERANCE_PX = 10;
/** The mouse rests this long before the name shows (P-32, the delay of every tooltip in the app). */
export const HOVER_DELAY_MS = 500;
/** After a long press, the click the browser may still send within this window is dropped. */
export const LONG_PRESS_CLICK_WINDOW_MS = 400;
/** The pointer may cross the gap from the element to the tooltip body within this delay. */
const HOVER_LEAVE_BRIDGE_MS = 150;

export type TipPosition = 'top' | 'bottom' | 'left' | 'right';

export interface PressableOptions {
    /** The name: the tooltip's bold line, and what a long press shows. */
    label: string;
    /** An explanation shown under the name (plain text), and the element's description to a screen reader. */
    help?: string;
    /** The help holds `$…$` inline maths (KaTeX), as `Tooltip`. */
    math?: boolean;
    /** Disabled with a reason: the reason shown at the first tap, click or keyboard focus; the click is stopped. */
    reason?: string;
    /** Disabled and still reachable, without a reason (an icon-only button): the name shown at the first tap, click or
     *  keyboard focus, the click stopped. An icon's name must reach the finger even while it is off. */
    off?: boolean;
    /** Busy: clicks are stopped. */
    busy?: boolean;
    /** Whether the word is in view now. Absent: the word is never in view (an icon-only element). */
    wordVisible?: (element: HTMLElement) => boolean;
    /** Mouse and keyboard side of the tooltip; a finger always opens above (below only without room). */
    tipPosition?: TipPosition;
    /** A row whose parts carry their own hover tips (`Tooltip insideControl`): no tip from here on a mouse rest, and
     *  without a help a long press is an ordinary press (85 BTN-0c, D16). */
    partTips?: boolean;
    /** The action, run on a click the behaviour lets through. */
    onpress?: (event: MouseEvent) => void;
    /** A text that only explains (R1, 85 BTN-9): a click, a tap at its release, Enter or Space open the tooltip and
     *  close it again; there is no action. A mouse resting on it still opens it. */
    explainOnly?: boolean;
    /** The long press runs this instead of showing the tooltip: the secondary action of an explaining text (R1). */
    onlongpress?: () => void;
    /** A guide page for the help (C22): the tooltip ends with a «label ↗» link to it, and Shift+Enter on the element
     *  opens it. The link is not in the Tab order: the keyboard has the shortcut. */
    guide?: {href: string; label: string};
}

/** `pinned`: opened by a mouse click on an explaining text, closed by another click, a click elsewhere or Escape. */
type TipSource = 'touch' | 'mouse' | 'keyboard' | 'reason' | 'pinned';

interface Press {
    x: number;
    y: number;
    timer: ReturnType<typeof setTimeout> | null;
    fired: boolean;
}

/** The tooltip's props, reactive: the mounted Tooltip follows them. */
interface TipProps {
    trigger: HTMLElement | null;
    open: boolean;
    html: string;
    math: boolean;
    position: TipPosition;
    /** `group` when the body holds a link: a tooltip holds no active element (C22). */
    bodyRole: 'tooltip' | 'group';
    bodyLabel: string;
    onbodypointer: (inside: boolean) => void;
}

/** Only one name is open in the whole app at a time. */
let closeOpenTip: (() => void) | null = null;

/** The focus arriving now comes from Tab (a keyboard user moving), not from a click or a dialog giving it back. */
let tabbing = false;
let tabListenerInstalled = false;

function installTabListener(): void {
    if (tabListenerInstalled || typeof document === 'undefined') return;
    tabListenerInstalled = true;
    document.addEventListener(
        'keydown',
        (event) => {
            if (event.key !== 'Tab') return;
            tabbing = true;
            setTimeout(() => (tabbing = false), 0);
        },
        true,
    );
}

/** The tooltip's HTML for these options, or '' when there is nothing worth showing. The name is the first line, in bold,
 *  only when the word is out of view: above a word in view there is no title, the text alone. Exported for its tests. */
export function tipHtml(options: PressableOptions, wordInView: boolean): string {
    const name = wordInView ? '' : `<strong>${escapeHtml(options.label)}</strong>`;
    const text = escapeHtml(options.reason || (options.off ? '' : options.help) || '');
    const guide = options.guide && !options.reason && !options.off ? `<a href="${escapeHtml(options.guide.href)}" class="lf-tip-guide" data-lf-tip-guide data-testid="tip-guide-link">${escapeHtml(options.guide.label)} ↗</a>` : '';
    if (!name && !text) return '';
    return [name, text, guide].filter(Boolean).join('\n');
}

export const pressable: Action<HTMLElement, PressableOptions> = (element, initial) => {
    let options = initial;
    let press: Press | null = null;
    let hoverTimer: ReturnType<typeof setTimeout> | null = null;
    let leaveTimer: ReturnType<typeof setTimeout> | null = null;
    /** Clicked by the mouse: no name from resting until the pointer leaves. */
    let quiet = false;
    /** The mouse went down on the element: the click that follows is the mouse's. */
    let mouseDown = false;
    let tipSource: TipSource | null = null;
    /** The pointer is over the tooltip body (mouse): a leave of the element does not close it. */
    let overTip = false;
    let tipProps: TipProps | null = null;
    let tipInstance: ReturnType<typeof mount> | null = null;
    /** The help as the hidden text the element's `aria-describedby` points at (`describedBy.ts`). */
    const description = attachDescription(element);
    /** Set while the description waits for KaTeX: calling it gives up the wait. */
    let stopWaiting: (() => void) | null = null;
    element.setAttribute('data-lf-press', '');
    /** The open tip was asked for (see `showTip`): Escape stops at it. */
    let tipChosen = false;
    /** An explaining text's open tooltip was closed by the finger's press: the click of its release must not reopen it. */
    let closedByTap = false;
    /** `aria-keyshortcuts` was set here (a guide), so it is removed here. */
    let ownShortcut = false;

    installTabListener();
    describe();

    /** The help is the element's description. The text stays out of the element, so out of its name. */
    function describe() {
        if (options.guide && !element.hasAttribute('aria-keyshortcuts')) {
            element.setAttribute('aria-keyshortcuts', 'Shift+Enter');
            ownShortcut = true;
        } else if (!options.guide && ownShortcut) {
            element.removeAttribute('aria-keyshortcuts');
            ownShortcut = false;
        }
        // A formula is read as words (its MathML), never as its TeX source, as the plain `Tooltip` does.
        description.set(options.help && options.math ? descriptionText(renderInlineMath(escapeHtml(options.help))) : (options.help ?? ''));
        // Written by hand, so nothing draws it again: with KaTeX still on its way, it is written again on arrival.
        stopWaiting?.();
        stopWaiting = options.help && options.math && hasFormula(options.help) ? whenKatexReady(describe) : null;
    }

    /** `partTips` with nothing to say: the long press has no tip to show, so it must not drop the click either. */
    const isPlainRow = () => !!options.partTips && !isOff() && !tipHtml(options, wordInView());

    const wordInView = () => options.wordVisible?.(element) ?? false;
    /** Off and reachable: a reason, or an icon's name. */
    const isOff = () => !!options.reason || !!options.off;

    function clearHover() {
        if (hoverTimer) clearTimeout(hoverTimer);
        hoverTimer = null;
    }

    function clearLeave() {
        if (leaveTimer) clearTimeout(leaveTimer);
        leaveTimer = null;
    }

    function ensureTip(): TipProps {
        if (tipProps) return tipProps;
        const props: TipProps = $state({
            trigger: element,
            open: false,
            html: '',
            math: false,
            position: 'top',
            bodyRole: 'tooltip',
            bodyLabel: '',
            onbodypointer: (inside: boolean) => {
                overTip = inside;
                if (inside) clearLeave();
                else if (tipSource === 'mouse') scheduleLeave();
            },
        });
        tipProps = props;
        tipInstance = mount(Tooltip, {target: document.body, props});
        return props;
    }

    /** Opens the name; `false` when there is nothing worth showing. `chosen`: the user asked for it (a press, a tap,
     *  a click, Enter), so it is a layer of its own for Escape; a rest or a Tab focus opens it by itself. */
    function showTip(source: TipSource, chosen = false): boolean {
        const html = tipHtml(options, wordInView());
        if (!html) return false;
        if (closeOpenTip && closeOpenTip !== hideTip) closeOpenTip();
        const tip = ensureTip();
        tip.html = html;
        tip.math = !!options.math;
        tip.position = source === 'touch' ? 'top' : (options.tipPosition ?? 'top');
        tip.bodyRole = html.includes('data-lf-tip-guide') ? 'group' : 'tooltip';
        tip.bodyLabel = options.label;
        tip.open = true;
        tipSource = source;
        tipChosen = chosen;
        closeOpenTip = hideTip;
        document.addEventListener('pointerdown', handleOutsidePointer, true);
        document.addEventListener('keydown', handleEscape, true);
        document.addEventListener('click', handleGuideClick, true);
        return true;
    }

    function hideTip() {
        clearLeave();
        overTip = false;
        tipSource = null;
        if (tipProps) tipProps.open = false;
        if (closeOpenTip === hideTip) closeOpenTip = null;
        document.removeEventListener('pointerdown', handleOutsidePointer, true);
        document.removeEventListener('keydown', handleEscape, true);
        document.removeEventListener('click', handleGuideClick, true);
    }

    /** The guide opens in a new tab: the sanitiser keeps no `target`, so the link is followed from here. */
    function openGuide() {
        if (options.guide) window.open(options.guide.href, '_blank', 'noopener,noreferrer');
    }

    /** The «Guide ↗» link of the open tooltip (only one tooltip is open in the app at a time). */
    function handleGuideClick(event: MouseEvent) {
        const link = event.target instanceof Element ? event.target.closest('[data-lf-tip-guide]') : null;
        if (!link || !options.guide) return;
        event.preventDefault();
        event.stopPropagation();
        hideTip();
        openGuide();
    }

    function onKeyDown(event: KeyboardEvent) {
        if (!options.guide || event.key !== 'Enter' || !event.shiftKey) return;
        event.preventDefault();
        event.stopPropagation();
        openGuide();
    }

    function scheduleLeave() {
        clearLeave();
        leaveTimer = setTimeout(() => {
            leaveTimer = null;
            if (!overTip) hideTip();
        }, HOVER_LEAVE_BRIDGE_MS);
    }

    /** A tap or a click elsewhere closes the name, and goes on doing its own work. */
    function handleOutsidePointer(event: PointerEvent) {
        const target = event.target instanceof Node ? event.target : null;
        if (target && element.contains(target)) return;
        if (target && target instanceof Element && target.closest('[data-testid="tooltip-content"]')) return;
        hideTip();
    }

    /** One Escape, one layer (`ModalBase.escapeLayers.test.ts`): a help the user opened is the top layer, so the key
     *  stops here and the dialog around it stays open. A help that opened by itself (a rest, a Tab focus) is no layer:
     *  the key closes it and goes on, so one Escape still closes the dialog. The listener lives only while a tip is open. */
    function handleEscape(event: KeyboardEvent) {
        if (event.key !== 'Escape') return;
        if (tipChosen || tipSource === 'pinned') event.stopPropagation();
        hideTip();
    }

    function endPress() {
        if (press?.timer) clearTimeout(press.timer);
        if (press) press.timer = null;
        element.classList.remove('lf-pressing');
    }

    function onPointerDown(event: PointerEvent) {
        if (event.pointerType === 'mouse') {
            // A mouse press: the click acts; a stale press mark never lingers.
            endPress();
            press = null;
            clearHover();
            mouseDown = true;
            closedByTap = false;
            return;
        }
        endPress();
        closedByTap = !!options.explainOnly && !!tipSource && tipSource !== 'reason';
        if (tipSource && tipSource !== 'reason') hideTip();
        press = null;
        if (isPlainRow()) return;
        const current: Press = {x: event.clientX, y: event.clientY, timer: null, fired: false};
        press = current;
        if (options.busy) return;
        element.classList.add('lf-pressing');
        current.timer = setTimeout(() => {
            current.timer = null;
            current.fired = true;
            element.classList.remove('lf-pressing');
            if (!isOff() && options.onlongpress) {
                options.onlongpress();
                return;
            }
            showTip(isOff() ? 'reason' : 'touch', true);
        }, LONG_PRESS_MS);
    }

    function onPointerMove(event: PointerEvent) {
        if (!press || press.fired || event.pointerType === 'mouse') return;
        if (Math.hypot(event.clientX - press.x, event.clientY - press.y) > MOVE_TOLERANCE_PX) {
            endPress();
            press = null;
        }
    }

    /** The finger left (released, or the browser took the gesture over: a scroll, its own long-press handling). */
    function onPointerEnd(event: PointerEvent) {
        if (event.pointerType === 'mouse') return;
        endPress();
        const released = press;
        if (released?.fired) {
            // Kept only for the click the browser may send right after the release. A cancel after the long press
            // fired (a browser that ends the gesture itself) keeps the window too: a late click must not act.
            setTimeout(() => {
                if (press === released) press = null;
            }, LONG_PRESS_CLICK_WINDOW_MS);
        } else {
            press = null;
        }
    }

    /** The browser's menu of a long press (Android) never opens on the element, and the event does not reach the row
     *  around it (a table row's menu would open over the name). A mouse's right click goes up as always. */
    function onContextMenu(event: MouseEvent) {
        if (!press) return;
        event.preventDefault();
        event.stopPropagation();
    }

    function onClick(event: MouseEvent) {
        if (press?.fired) {
            press = null;
            event.preventDefault();
            event.stopImmediatePropagation();
            return;
        }
        press = null;
        if (isOff()) {
            event.preventDefault();
            event.stopImmediatePropagation();
            showTip('reason', true);
            return;
        }
        if (options.busy) {
            event.preventDefault();
            event.stopImmediatePropagation();
            return;
        }
        clearHover();
        if (options.explainOnly) {
            toggleExplanation(event);
            return;
        }
        hideTip();
        quiet = mouseDown;
        mouseDown = false;
        options.onpress?.(event);
    }

    /** The click of an explaining text: it opens the tooltip, or closes it. A tooltip a resting mouse opened stays,
     *  pinned. Enter and Space click with `detail` 0. */
    function toggleExplanation(event: MouseEvent) {
        const byMouse = mouseDown;
        mouseDown = false;
        if (closedByTap) {
            closedByTap = false;
            return;
        }
        if (tipSource === 'mouse') {
            tipSource = 'pinned';
            return;
        }
        if (tipSource) {
            hideTip();
            quiet = byMouse;
            return;
        }
        showTip(event.detail === 0 ? 'keyboard' : byMouse ? 'pinned' : 'touch', true);
    }

    function onPointerEnter(event: PointerEvent) {
        if (event.pointerType !== 'mouse') return;
        clearLeave();
        if (options.partTips || quiet || tipSource) return;
        clearHover();
        hoverTimer = setTimeout(() => {
            hoverTimer = null;
            showTip('mouse');
        }, HOVER_DELAY_MS);
    }

    function onPointerLeave(event: PointerEvent) {
        if (event.pointerType !== 'mouse') return;
        clearHover();
        quiet = false;
        if (tipSource === 'mouse' || tipSource === 'keyboard') scheduleLeave();
    }

    function onFocus() {
        if (tabbing) showTip(isOff() ? 'reason' : 'keyboard');
    }

    function onBlur() {
        if (tipSource) hideTip();
    }

    const listeners: [string, EventListener, boolean][] = [
        ['pointerdown', onPointerDown as EventListener, false],
        ['pointermove', onPointerMove as EventListener, false],
        ['pointerup', onPointerEnd as EventListener, false],
        ['pointercancel', onPointerEnd as EventListener, false],
        ['pointerenter', onPointerEnter as EventListener, false],
        ['pointerleave', onPointerLeave as EventListener, false],
        ['contextmenu', onContextMenu as EventListener, false],
        ['click', onClick as EventListener, true],
        ['keydown', onKeyDown as EventListener, false],
        ['focus', onFocus as EventListener, false],
        ['blur', onBlur as EventListener, false],
    ];
    for (const [type, listener, capture] of listeners) element.addEventListener(type, listener, capture);

    return {
        update(next: PressableOptions) {
            options = next;
            describe();
            if (!tipSource || !tipProps) return;
            // A reason that went away, or a name that has nothing left to say, closes; otherwise the text follows.
            if (tipSource === 'reason' && !isOff()) {
                hideTip();
                return;
            }
            const html = tipHtml(options, wordInView());
            if (html) tipProps.html = html;
            else hideTip();
        },
        destroy() {
            for (const [type, listener, capture] of listeners) element.removeEventListener(type, listener, capture);
            endPress();
            clearHover();
            hideTip();
            if (tipInstance) void unmount(tipInstance);
            tipInstance = null;
            tipProps = null;
            stopWaiting?.();
            description.drop();
            if (ownShortcut) element.removeAttribute('aria-keyshortcuts');
            element.removeAttribute('data-lf-press');
        },
    };
};
