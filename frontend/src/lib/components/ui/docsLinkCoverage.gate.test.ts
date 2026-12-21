/**
 * The docs icon on every panel (RN-13, B1: «DocsLink su tutti i pannelli»).
 *
 * The form the developer fixed on 24/09/2026: the book icon alone, on the right edge of the panel's header; its
 * tooltip explains THAT panel in a few sentences (its own key, even when two panels share a page); the click opens
 * the page, without anchor. One row per panel: the source that draws its header, the user or admin page it opens and
 * the key of its tooltip. Read in the source, as `scripts/docs_links.py` reads it — the same literal `path="…"` the link gate
 * checks against the built site (`dev.py mkdocs check-links`), so a row here is a link that exists there. A row is
 * added with its panel, group by group (inventory in the lane's notes, 16/11/2026); a panel that loses its icon fails
 * here by name.
 *
 * Out on purpose (coordinator, 16/11/2026): modals and the AI Export popover (a dialog is not a page panel), the
 * `/welcome` page. The old Asset Detail risk tab is gone (RN-17); the levels panel on the asset has its row.
 */
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {describe, expect, it} from 'vitest';

const SRC = resolve(__dirname, '../../..');

/** [source under `frontend/src`, docs path the icon opens, i18n key of its tooltip — the panel's own help] */
const PANELS: ReadonlyArray<readonly [string, string, string]> = [
    // Group 3 — the risk header of Dashboard and Broker (a prop: Asset Detail passes its own with RN-17).
    ['lib/features/risk/levels/RiskPanelHeader.svelte', 'user/dashboard/risk/', 'risk.docsHelp.header'],
    // The same header on one asset, the Asset Detail's «Risk & Scenarios» tab (RN-17 c).
    ['lib/features/risk/levels/RiskPanelHeader.svelte', 'user/assets/detail/', 'risk.docsHelp.headerAsset'],
    // Group 5 — brokers.
    ['routes/(app)/brokers/+page.svelte', 'user/brokers/', 'brokers.docsHelp.list'],
    ['routes/(app)/brokers/[id]/+page.svelte', 'user/brokers/info/', 'brokers.docsHelp.info'],
    ['routes/(app)/brokers/[id]/+page.svelte', 'user/brokers/sharing/', 'brokers.docsHelp.sharing'],
    // Group 8 — FX.
    ['routes/(app)/fx/+page.svelte', 'user/fx/', 'fx.docsHelp.list'],
    ['routes/(app)/fx/[pair]/+page.svelte', 'user/fx/detail/', 'fx.docsHelp.detail'],
    // Group 9 — files and backups.
    ['routes/(app)/files/+page.svelte', 'user/files/', 'uploads.docsHelp'],
    ['lib/features/backup/BackupsSection.svelte', 'admin/backup_restore/', 'backup.docsHelp'],
    // Group 11 — settings.
    ['lib/features/settings/tabs/ProfileTab.svelte', 'user/settings/profile/', 'settings.docsHelp.profile'],
    ['lib/features/settings/tabs/GlobalSettingsTab.svelte', 'admin/settings/', 'settings.docsHelp.global'],
    ['lib/features/settings/tabs/AboutTab.svelte', 'user/settings/about/', 'settings.docsHelp.about'],
    ['lib/features/settings/tabs/UsersTab.svelte', 'admin/users/', 'settings.docsHelp.users'],
    ['lib/features/settings/security/SecurityTab.svelte', 'admin/configuration_security/', 'settings.docsHelp.security'],
    // Group 1 — Overview tab of Dashboard and Broker (the KPIs carry theirs since before RN-13).
    ['lib/features/dashboard/GrowthChart.svelte', 'user/dashboard/charts/growth/', 'dashboard.docsHelp.growth'],
    ['lib/features/dashboard/AllocationPanel.svelte', 'user/dashboard/charts/allocation-panel/', 'dashboard.docsHelp.allocation'],
    // Group 2 — Positions tab: the panel (its return chart and «other period effects» are parts of it, same page) and the lots analysis.
    ['lib/features/dashboard/PositionsPanel.svelte', 'user/dashboard/positions/', 'dashboard.docsHelp.positions'],
    ['lib/features/brokers/lots/LotsAnalysisPanel.svelte', 'user/dashboard/positions/', 'brokers.docsHelp.lots'],
    // Group 6 — the assets list and the lab's selection card (the lab's sections carry their RiskLevelSection icons).
    ['routes/(app)/assets/+page.svelte', 'user/assets/', 'assets.docsHelp.list'],
    ['lib/features/risk/AssetSetRiskPanel.svelte', 'user/assets/correlation/', 'risk.docsHelp.assetSet'],
    // Group 7 — Asset Detail, in its components only (the page itself is lane 68's and RN-17's).
    ['lib/features/assets/detail/AssetDetailHeader.svelte', 'user/assets/detail/', 'assetDetail.docsHelp.header'],
    // The measures header both detail pages share (FS-D5): one icon per page, each opening its own guide page.
    ['lib/features/detail-chart/DetailMeasuresSection.svelte', 'user/assets/detail/measures/', 'assetDetail.docsHelp.measures'],
    ['lib/features/detail-chart/DetailMeasuresSection.svelte', 'user/fx/detail/measures/', 'fx.docsHelp.measures'],
    // The «Profilo» tab (plan 68, E3E4b) took the place of the metadata panel: its icon sits in the classification header
    // and opens the page of the whole tab (F1b), as its label says.
    ['lib/features/assets/profile/ProfileClassification.svelte', 'user/assets/detail/profile/', 'assetDetail.docsHelp.profile'],
    // The data editor: one icon at the right of its Prices | Events tab row (the page covers both; its title is the page's).
    ['lib/features/assets/AssetDataEditorSection.svelte', 'user/assets/detail/data-editor/', 'assetDetail.docsHelp.dataEditor'],
    // Group 10 — the transactions page (its form and import wizard are modals, out as above).
    ['routes/(app)/transactions/+page.svelte', 'user/transactions/', 'transactions.docsHelp.list'],
];

function escapeRegExp(text: string): string {
    return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

describe('every panel carries its docs icon (RN-13, B1)', () => {
    it.each(PANELS)('%s opens %s, its tooltip %s', (file, docsPath, helpKey) => {
        const source = readFileSync(resolve(SRC, file), 'utf-8');
        const link = new RegExp(`<DocsLink\\b[^>]*\\bpath=["']${escapeRegExp(docsPath)}["']`);
        const prop = new RegExp(`docsPath\\s*=\\s*["']${escapeRegExp(docsPath)}["']`);
        expect(link.test(source) || (source.includes('<DocsLink') && prop.test(source)), `${file} draws no docs icon opening ${docsPath}`).toBe(true);
        const help = new RegExp(`<DocsLink\\b[^>]*\\blabel=\\{\\$[_t]\\(['"]${escapeRegExp(helpKey)}['"]\\)\\}`);
        expect(help.test(source), `${file}: the icon's tooltip is not the panel's own help ${helpKey}`).toBe(true);
    });
});
