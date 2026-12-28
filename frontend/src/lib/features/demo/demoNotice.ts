/**
 * What the demo has to tell the visitor: the contract between the stand-in backend, which knows it, and the bar, which
 * says it.
 *
 * The backend gives a recorded answer to a question that differs from the recorded one (another period, a hand-typed
 * number), and the page cannot see it. The notice belongs to a family of questions: an exact answer of the same family
 * takes it away, and one of another family does not.
 *
 * The backend runs in the demo's first script, the bar in the app: two bundles, each with its own copy of this module. The
 * bar therefore reads `globalThis.__lfDemo` and listens for `DEMO_NOTICE_EVENT` on the window.
 *
 * @module features/demo/demoNotice
 */

export type DemoNotice =
    /** The answer is the one of this recorded period, both days included: the closest to the one asked. */
    | {kind: 'period'; start: string; end: string}
    /** The line of prices or rates has the days asked, and what is worked out over them does not: a change is empty, an indicator is the closest period's. */
    | {kind: 'series'}
    /** The question is in a currency the demo was not recorded in: it was refused. `currencies` are those it has. */
    | {kind: 'currency'; currencies: readonly string[]}
    /** A curve against an asset it was not recorded with: the figures beside it are there. `indexes` are the names of those it has. */
    | {kind: 'curve'; indexes: readonly string[]}
    /** A rolling figure over a window written by hand: it was refused, and what is beside it is there. The bar names the ready windows `of` its own buttons: the rolling return's, or the risk's. */
    | {kind: 'window'; of: 'return' | 'risk'}
    /** Nobody recorded an answer, nor one close enough: it was refused, and the page shows its own error. A hole in the recording, or a choice of `LEFT_OUT` with no notice of its own. */
    | {kind: 'missing'}
    /** `filter`: what the visitor left out is still counted. `example`: the answer does not follow the numbers typed. `read_only`: a save of the administration, which is there to be looked at. */
    | {kind: 'filter' | 'example' | 'download' | 'signed_in' | 'read_only'};

/** Fired on the window when the notice to show changes; its `detail` is `__lfDemo.notice`. */
export const DEMO_NOTICE_EVENT = 'lf-demo-notice';

/** `globalThis.__lfDemo`, as the bar reads it. */
export interface DemoNotices {
    /** The one to show: the most recent still true, or null. A `period` still true passes before a `series`: there are figures of other days on the page. */
    readonly notice: DemoNotice | null;
    /** Takes them all away. The bar calls it when the visitor leaves a page, before the next one asks anything. */
    clearNotices(): void;
}

export interface NoticeBoard extends DemoNotices {
    /** Numbers a question as it is asked: a late answer to an old one does not speak over a newer one. */
    ask(): number;
    /** The answer to question `asked`: for each family it speaks for, what must be told, or null when it is exact. */
    answered(asked: number, families: Iterable<readonly [string, DemoNotice | null]>): void;
    /** Something the visitor did that the demo does not do. */
    tell(notice: DemoNotice): void;
}

const same = (a: DemoNotice | null, b: DemoNotice | null) => JSON.stringify(a) === JSON.stringify(b);

export function createNoticeBoard(changed: (notice: DemoNotice | null) => void): NoticeBoard {
    /** The notices still true, the most recent last. */
    const standing = new Map<string, DemoNotice>();
    const lastAsked = new Map<string, number>();
    let questions = 0;
    let shown: DemoNotice | null = null;

    function show(): void {
        const all = [...standing.values()];
        const last = all.at(-1) ?? null;
        const latest = (last?.kind === 'series' && all.filter(({kind}) => kind === 'period').at(-1)) || last;
        if (same(latest, shown)) return;
        shown = latest;
        changed(shown);
    }
    function put(family: string, notice: DemoNotice | null): void {
        // Said again, it is still where it was: only something new comes first.
        if (notice && same(standing.get(family) ?? null, notice)) return;
        standing.delete(family);
        if (notice) standing.set(family, notice);
    }

    return {
        get notice() {
            return shown;
        },
        clearNotices() {
            standing.clear();
            show();
        },
        ask: () => ++questions,
        answered(asked, families) {
            for (const [family, notice] of families) {
                if (asked < (lastAsked.get(family) ?? 0)) continue;
                lastAsked.set(family, asked);
                put(family, notice);
            }
            show();
        },
        tell(notice) {
            // What the visitor just did comes first, even done twice.
            standing.delete(notice.kind);
            standing.set(notice.kind, notice);
            show();
        },
    };
}
