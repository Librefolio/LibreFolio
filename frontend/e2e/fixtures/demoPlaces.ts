/**
 * What a visitor reaches with one press, page by page. The recording presses what asks a question of its own (`asks`) and the
 * visit of the site presses everything a page shows: a press without an answer is red there, with the name of the control and
 * of the page. So a control written tomorrow is covered as it is; to have its answer, write it here among the `asks`.
 */

/** How the page goes back after a press: the same control again, the dialog closed, or the page opened again. */
type Undo = 'again' | 'close' | 'reopen';

/** A page, or one of its tabs, as it opens. */
export interface Place {
    route: string;
    search?: string;
    ready: string;
    tab?: string;
    /** The folds, or the view, that hold some of the `asks`, pressed first. */
    opens?: readonly string[];
    /** The controls whose question no page asks as it opens. */
    asks?: Readonly<Record<string, Undo>>;
    /** The answers have amounts, in the currency the visitor chose. */
    valued?: true;
}

/** Stands for any text in the name of a control. */
const ANY = '*';

/** What the allocation leaves out, in the tab of the Dashboard and in a broker's: every switch alone, and a class of the matrix. */
const allocation = (tab: string): Partial<Place> => ({
    valued: true,
    opens: [`${tab}-filters-assets-toggle`, `${tab}-filters-class-${ANY}-toggle`],
    asks: {[`${tab}-filters-${ANY}-switch`]: 'again', [`${tab}-filters-${ANY}-all`]: 'again', [`${tab}-results-matrix-class-${ANY}`]: 'again'},
});

const tabsOf = (route: string, ready: string, tabs: Record<string, Partial<Place>>): Place[] => Object.entries(tabs).map(([tab, more]) => ({route, ready, tab, ...more}));

/** The pages and their tabs, by the category of `parts.mjs` that records what they ask. */
export const PLACES: Readonly<Record<string, readonly Place[]>> = {
    dashboard: tabsOf('/dashboard', 'dashboard-page', {
        'dashboard-tab-panoramica': {},
        'dashboard-tab-posizioni': {},
        'dashboard-tab-allocazione': allocation('dashboard-allocation-tab'),
        'dashboard-tab-risk': {},
        'dashboard-tab-transazioni': {asks: {'dashboard-show-import-history': 'close'}},
    }),
    brokers: [
        ...tabsOf('/brokers/[id]', 'broker-detail-page', {
            'broker-tab-panoramica': {},
            'broker-tab-posizioni': {},
            'broker-tab-allocazione': allocation('broker-allocation-tab'),
            'broker-tab-risk': {},
            'broker-tab-transazioni': {asks: {'broker-show-import-history': 'close'}},
            'broker-tab-info': {},
        }),
    ],
    assets: [
        {route: '/assets', ready: 'assets-page'},
        // The sets one press makes: the others are cut from the widest (`demoParts.cutSet`).
        {route: '/assets', search: '?tab=correlation', ready: 'assets-page', asks: {'risk-bulk-all': 'reopen', 'risk-bulk-invert': 'reopen'}},
        ...tabsOf('/assets/[id]', 'asset-detail-page', {
            'asset-detail-tab-overview': {asks: {'asset-detail-edit-btn': 'reopen'}},
            'asset-detail-tab-profile': {asks: {[`${ANY}-history`]: 'close', 'profile-changes-toggle': 'again'}},
            'asset-detail-tab-risk': {},
        }),
    ],
    lists: [
        {route: '/brokers', ready: 'brokers-page'},
        {route: '/transactions', ready: 'transactions-page', asks: {'tx-reconcile-events-button': 'close'}},
        {route: '/fx', ready: 'fx-page'},
        // It opens as a list, where a preview is in the menu of a row: the cards show it beside each file.
        {route: '/files', ready: 'files-page', opens: ['view-mode-grid'], asks: {'file-grid-preview-*': 'close'}},
        {route: '/settings/[...path]', search: 'profile', ready: 'settings-page', asks: {'delete-account-button': 'close'}},
    ],
    rates: [{route: '/fx/[pair]', ready: 'fx-detail-page'}],
    tools: [{route: '/tools', ready: 'tools-catalog-cards'}],
};

/** The pages whose controls have a visit of their own. */
export const VISITED_APART: Readonly<Record<string, string>> = {'/tools/[tool_code]': 'a plan is filled as a visitor would, up to its result'};

/** The controls a page shows and its visit does not press, by reason. */
export const NOT_PRESSED: Readonly<Record<string, readonly string[]>> = {
    "it is the frame's, the same on every page": ['demo-bar*', 'nav-*', 'sidebar*', 'logout*', 'connection-security*', 'header-donate*', 'help-menu*', 'language-selector*', 'theme-toggle*', 'privacy-toggle*'],
    'it opens the guide in another tab': ['*-docs', '*-docs-*'],
    'it chooses the period: every ready one has a visit': ['date-preset-*', 'date-range-*'],
    'it goes back to another page, which has a visit': ['*-back-btn', '*-back-button'],
};
/** What the bar says after a press that the demo answers by choice in another way. Any other notice after one press is a hole. */
const TOLD: Readonly<Record<string, string>> = {
    'personal-data-export-button': 'download',
    // Of the matrix's columns the recording leaves out only this one: it is there by country alone, a press away from the sectors.
    '*-results-matrix-col-Unknown': 'filter',
    // The other sets are cut from a recorded one: a figure may differ a little, since the days counted are those all its assets have.
    'risk-remove-asset-*': 'example',
};

/** The state of the bar after a press on `name`. What `opener` unfolded, a message above all, leaves what the bar said of the opener. */
export const toldAfter = (name: string, opener?: string): string => {
    const told = [name, opener].map((one) => one !== undefined && Object.entries(TOLD).find(([pattern]) => isNamed(pattern, one))?.[1]);
    return told.find(Boolean) || 'normal';
};

/** The questions the demo refuses by choice, and what the visitor sees instead. The console says so at the level of the recorded instance. */
export const REFUSED: Readonly<Record<string, string>> = {
    '/api/v1/assets/prices/stored-count': 'how many prices a synchronisation would replace: its window opens without the number, and synchronises nothing',
    '/api/v1/transactions/promote-suggest': 'the pairs hidden among the rows that are edited: the window opens without a suggestion, and saves nothing',
};

/** Controls that do the same on other rows, cells or columns: one of them is pressed. */
const ALIKE = ['*-matrix-cell-*', '*-correlation-pair-*', 'dt-sort-*', 'col-filter-trigger-*', 'signal-tree-group-*', 'signal-tree-option-*', 'column-visibility-item-*'];

/** Controls that undo themselves: pressed again, the page is as it was. */
const AGAIN = ['*-switch', '*-toggle', '*-matrix-cell-*', '*-matrix-col-*'];
export const undoesItself = (name: string, {asks = {}}: Place): boolean => AGAIN.some((pattern) => isNamed(pattern, name)) || Object.entries(asks).some(([pattern, undo]) => undo === 'again' && isNamed(pattern, name));

/** The window of the charts' settings shows the view chosen in the page, and the preview of a rolling return is left out by choice: it has a visit of its own. */
const AS_OPENED = ['*-chart-settings-button'];
/** Whether a control is pressed on the page as it opens, whatever was chosen before it. */
export const wantsAsOpened = (name: string): boolean => AS_OPENED.some((pattern) => isNamed(pattern, name));

/** An entry of a list to choose from: of each list one is chosen, which is not the one chosen already. */
const CHOICES = ['*-select-option-*', 'pagination-size-option-*', 'risk-broker-option-*'];

export const isNamed = (pattern: string, name: string): boolean =>
    new RegExp(
        `^${pattern
            .split(ANY)
            .map((text) => text.replaceAll(/[.*+?^${}()|[\]\\]/g, '\\$&'))
            .join('.*')}$`,
    ).test(name);

export const isChoice = (name: string): boolean => CHOICES.some((pattern) => isNamed(pattern, name));

/** The name a control is counted by: the same for those that do the same thing on another row, or on the list that `opener` opens. */
export function familyOf(name: string, opener?: string): string {
    const choice = CHOICES.find((pattern) => isNamed(pattern, name));
    if (choice) return `${opener ?? ''} ${choice}`.trim();
    const alike = ALIKE.find((pattern) => isNamed(pattern, name));
    if (alike) return alike;
    return name
        .replaceAll(/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f-]{22}/g, ANY)
        .replaceAll(/\b[A-Z]{3}-[A-Z]{3}\b/g, ANY)
        .replaceAll(/(?<=-)(?<!level-)\d+(?=-|$)/g, ANY);
}

/** Why the visit of a place does not press a control, or null when it does. */
export function notPressed(name: string, {route}: Place): string | null {
    if (
        Object.values(PLACES)
            .flat()
            .some((place) => place.route === route && place.tab === name)
    )
        return 'it is a tab, which has a visit';
    return Object.entries(NOT_PRESSED).find(([, patterns]) => patterns.some((pattern) => isNamed(pattern, name)))?.[0] ?? null;
}

/** What a place is called in a report: its page and its tab. */
export const placeName = ({route, search = '', tab}: Place): string => `${route}${search && !search.startsWith('?') ? ` ${search}` : search}${tab ? `, ${tab}` : ''}`;

/** The address of a place, for one broker, asset or pair. */
export const addressOf = ({route, search = ''}: Place, id: string | number = ''): string => (route.includes('[...') ? route.replace(/\[\.\.\..+\]/, search) : route.replace(/\[.+\]/, String(id)) + search);
