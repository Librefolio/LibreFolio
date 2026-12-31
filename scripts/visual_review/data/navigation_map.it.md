# Mappa degli screenshot della gallery LibreFolio (`frontend/e2e/gallery.spec.ts`)

> **Provenance.** Generated on 2026-10-14 by reading `frontend/e2e/gallery.spec.ts` (+ fixtures) at commit
> `41a14959b`: one table per gallery category, first column = shot ids (`category/name`; a row may list several,
> abbreviating the next ones as `, -suffix`). Consumed by `scripts/visual_review/navmap.py`. Shots added to the
> gallery later are still published, with «?» as navigation, until this file is updated (by hand, or by asking an
> agent to re-derive it from the spec). Rows added and names refreshed on 2026-12-29 (spec at `53c8dfaecf`). Every category heading is the gallery folder name alone: `## <category>`.

## Fatti generali

- **Totale:** 257 shot `category/name` distinti; il conteggio per categoria è in fondo. Ogni shot è salvato come `<viewport>/<lang>/<theme>/<category>/<name>.png` sotto `mkdocs_src/docs/gallery/`.
- **Viewport** (`frontend/playwright.config.ts` 123-142):
  - `desktop`: Desktop Chrome, 1280×720.
  - `mobile`: iPhone 14 Pro Max (430×932, con touch, motore Chromium).
  - **Attenzione, "tall shots":** su desktop molti shot allungano temporaneamente l'altezza della finestra per far entrare tutto il blocco (`extendScreenToBlock`, `fitScreenToDialog`, `fitViewportToBlock`, `fitScreenToPacProof`, `fitScreenToCompareDialog` in `fixtures/galleryTallShots.ts` e simili). Il PNG desktop può quindi essere più alto di 720 px. Dal vivo bisogna scorrere.
- **Lingue e temi:** ogni test gira su en, it, fr, es × light, dark. Fa eccezione `dashboard/menu-open`, che esiste solo su mobile (`test.skip` alla riga 1260). Le guardie sul viewport cambiano solo l'inquadratura, non saltano nessuno shot.
- **Come si cambia il tema:** pulsante sole/luna nell'header (`theme-toggle`, `lib/components/ui/ThemeToggle.svelte`), con `setTheme` (spec ~214). Alcuni test invece scrivono `librefolio-theme` in localStorage e ricaricano: auth/update-available-modal, support/donation-popup e gli shot onboarding.
- **Come si cambia la lingua:** selettore lingua nell'header (`language-selector-button`, `lib/components/layout/LanguageSelector.svelte`) → voce di menu «English / Italiano / Français / Español» (`fixtures/auth-helpers.ts` 116-129). In più cambia la locale del browser (`setBrowserLocale`) per date e numeri.
- **CSS iniettato e altri ritocchi** (il live può differire leggermente):
  - `freezeAnimations` (spec ~200): `animation-play-state: paused; animation-delay: -0.1s; transition-duration: 0s` su tutti gli elementi. Lo sfondo animato resta fermo al 10%.
  - Context con `reducedMotion: 'reduce'`: niente marquee sui testi lunghi, niente anello pulsante del coachmark, spinner fermi, niente flash dei prezzi.
  - Puntatore "parcheggiato" (`parkPointer`), quindi nessun hover involontario.
  - Gallery offline in ogni test (`guardGalleryOffline`, `hideGalleryTempData`, `keepFaviconImagesLoading`):
    - il poll dei prezzi live e il catalogo provider rispondono da fixture;
    - sync e probe sono bloccati;
    - broker e file temporanei degli altri test sono nascosti;
    - le favicon sono riscritte con una query string.
- **Utenti:**
  - Se la riga non dice altro, l'utente è **e2e_test_admin** (`TEST_ADMIN`).
  - Usano **Demo** (`TEST_DEMO`, i dati di `demo_year.py`) quasi tutta la Dashboard, quasi tutti i Broker, `transactions/list`, `risk/whatif-simulation`, gli shot `ai-export/` e `assets/risk-questions`.
  - Usano **e2e_test_user** solo la scheda «Plugin» delle Impostazioni e il popup «Novità».
  - `dashboard/empty-state` usa **e2e_test_empty**.
  - Onboarding, Danske Bank, le spese collegate e «Ricollega eventi» usano **account usa-e-getta** registrati via API, poi cancellati.
  - **MOCK** = dati finti, non riproducibili tali e quali con il DB di test normale.
- **Prerequisito:** `./dev.py db populate --force`.
- **Nota sulle schede:** gli id `dashboard-tab-posizioni`, `dashboard-tab-transazioni` e `dashboard-tab-risk` corrispondono alle schede «Posizioni», «Transazioni» e «Rischio». Le etichette italiane del menu laterale non le ho verificate una per una; ho usato il nome della pagina.

---

## auth

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| auth/01-login | entrambi / 4 | `/` | Aprire l'app da disconnessi: pagina di login | nessuno | `routes/+page.svelte`, `lib/features/auth/LoginCard.svelte` |
| auth/02-register-empty | entrambi / 4 | `/` | Login → link «Registrati» → modale di registrazione vuota | nessuno | `lib/features/auth/RegisterCard.svelte` |
| auth/03-register-filled | entrambi / 4 | `/` | Come sopra, poi compilare utente `demo_user`, email `demo@example.com`, password `MyStr0ng!Pass`. Mostra il misuratore di robustezza | nessuno (solo input) | `lib/features/auth/RegisterCard.svelte` |
| auth/update-available-modal | entrambi / 4 | `/dashboard` (dopo il login) | Accedere da admin: si apre da solo il popup «Aggiornamento disponibile v99.9.0» | admin. **MOCK**: release finta in localStorage e `container-image-status` intercettato | `lib/features/update-check/UpdateAvailableModal.svelte` |
| auth/login-sso | entrambi / 4 | `/` | Login di un'istanza con un provider di accesso: sotto «Accedi» c'è «Accedi con Family ID» (non si preme) | nessuno. **MOCK** (provider servito da `gallerySignInProvider.ts`) | `lib/features/auth/LoginCard.svelte` |
| auth/login-verify-email | entrambi / 4 | `/` | Accedere con un account che aspetta la verifica dell'email: avviso «non ancora verificato» con «Rispedisci il link» | nessuno (nome utente digitato). **MOCK** (risposta 403 simulata) | `lib/features/auth/LoginCard.svelte`, `lib/features/email/VerificationNotice.svelte` |

## onboarding

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| onboarding/welcome-setup | entrambi / 4 | `/welcome` | Primo accesso con un account nuovo: pagina di benvenuto con lingua, valuta (precompilata) e avatar con le iniziali | account nuovo usa-e-getta | `features/onboarding/components/WelcomePage.svelte`, `routes/(app)/welcome/+page.svelte` |
| onboarding/core-tour-step | entrambi / 4 | `/dashboard` | Account nuovo → completare il benvenuto → avviare il tour («Inizia») → «Avanti» fino al passo che indica la voce FX. Su mobile il menu laterale è aperto | account nuovo | `OnboardingCoachmark.svelte`, `layout/Sidebar.svelte` |
| onboarding/contextual-guide | entrambi / 4 | `/fx` | Account nuovo con la guida FX attiva → Menu → FX → la guida contestuale appare → «Avanti» (passo «filtri») | account nuovo; le card FX usano dati offline/fixture | `OnboardingCoachmark.svelte`, `routes/(app)/fx/+page.svelte`, `fx/FxCard.svelte` |

## dashboard

Quasi tutti gli shot usano l'utente **Demo** con i suoi dati LIVE (preset 1A selezionato); fanno eccezione i lotti FIFO (admin) e la Dashboard vuota (e2e_test_empty).

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| dashboard/kpi-top | entrambi / 4 | `/dashboard` | Menu → Dashboard → periodo «1A» → in cima alla pagina | **Demo** (`signInAsDemo`), dati LIVE | `routes/(app)/dashboard/+page.svelte`, `dashboard/KpiSection.svelte` |
| dashboard/main | entrambi / 4 | `/dashboard` | Scorrere fino al grafico di crescita → selettore in valuta (€) | **Demo** (`signInAsDemo`), dati LIVE | `dashboard/GrowthChart.svelte` |
| dashboard/main-pct | entrambi / 4 | `/dashboard` | Grafico di crescita → selettore «%» | **Demo** (`signInAsDemo`), dati LIVE | `GrowthChart.svelte` |
| dashboard/growth-pnl-candles | entrambi / 4 | `/dashboard` | Grafico di crescita → modalità «P&L» → sotto-modo «Candele» (larghezza candela di default) | **Demo** (`signInAsDemo`), dati LIVE | `GrowthChart.svelte` |
| dashboard/growth-pnl-income | entrambi / 4 | `/dashboard` | P&L → sotto-modo «Proventi» | **Demo** (`signInAsDemo`), dati LIVE | `GrowthChart.svelte` |
| dashboard/growth-pnl-line | entrambi / 4 | `/dashboard` | P&L → sotto-modo «Linea» | **Demo** (`signInAsDemo`), dati LIVE | `GrowthChart.svelte` |
| dashboard/growth-operations | entrambi / 4 | `/dashboard` | P&L → «Linea» → passare su un segno di acquisto (tocco sul telefono) | **Demo** (`signInAsDemo`), dati LIVE | `GrowthChart.svelte` |
| dashboard/privacy-masked | entrambi / 4 | `/dashboard` | Icona occhio (privacy) nell'header → importi mostrati come «•••»; inquadrata la riga dei KPI | **Demo** (`signInAsDemo`), dati LIVE | `ui/PrivacyToggle.svelte`, `KpiSection.svelte`, `layout/Header.svelte` |
| dashboard/menu-open | **solo mobile** / 4 | `/dashboard` | Su telefono: icona ☰ in alto → menu laterale aperto | **Demo** (`signInAsDemo`), dati LIVE | `layout/Sidebar.svelte`, `layout/Header.svelte` |
| dashboard/allocation-type-now | entrambi / 4 | `/dashboard` | Scorrere al pannello Allocazione → scheda «Tipo» → vista «Ora» | **Demo** (`signInAsDemo`), dati LIVE | `dashboard/AllocationPanel.svelte` |
| dashboard/allocation-type-history | entrambi / 4 | `/dashboard` | Allocazione → «Tipo» → vista «Storico» | **Demo** (`signInAsDemo`), dati LIVE | `AllocationPanel.svelte` |
| dashboard/allocation-sector-now | entrambi / 4 | `/dashboard` | Allocazione → «Settore» → «Ora» | **Demo** (`signInAsDemo`), dati LIVE | `AllocationPanel.svelte` |
| dashboard/allocation-sector-history | entrambi / 4 | `/dashboard` | Allocazione → «Settore» → «Storico» | **Demo** (`signInAsDemo`), dati LIVE | `AllocationPanel.svelte` |
| dashboard/allocation-geo-now | entrambi / 4 | `/dashboard` | Allocazione → «Geografia» → «Ora» | **Demo** (`signInAsDemo`), dati LIVE | `AllocationPanel.svelte` |
| dashboard/allocation-geo-history | entrambi / 4 | `/dashboard` | Allocazione → «Geografia» → «Storico» | **Demo** (`signInAsDemo`), dati LIVE | `AllocationPanel.svelte` |
| dashboard/positions-holdings-table | entrambi / 4 | `/dashboard` | Scheda «Posizioni» → «Esposizione/Detenute» → vista «Tabella» (alto su desktop) | **Demo** (`signInAsDemo`), dati LIVE | `dashboard/PositionsPanel.svelte`, `ExposureTable.svelte` |
| dashboard/positions-holdings-map | entrambi / 4 | `/dashboard` | Posizioni → «Detenute» → vista «Mappa» (treemap) | **Demo** (`signInAsDemo`), dati LIVE | `PositionsPanel.svelte`, `ExposureTreemap.svelte` |
| dashboard/positions-performance-table | entrambi / 4 | `/dashboard` | Posizioni → «Performance» → «Tabella» | **Demo** (`signInAsDemo`), dati LIVE | `ContributionTable.svelte` |
| dashboard/positions-performance-map | entrambi / 4 | `/dashboard` | Posizioni → «Performance» → «Mappa» (grafico performance) | **Demo** (`signInAsDemo`), dati LIVE | `PerformanceChart.svelte` |
| dashboard/fifo-lots-panel | entrambi / 4 | `/dashboard` | Periodo «Max» (o 2A) → Posizioni → Detenute/Tabella → riga «Apple» → menu ⋮ → «Analizza lotti» → pannello in cima | admin, **dati LIVE** (niente replay) | `brokers/lots/LotsAnalysisPanel.svelte` |
| dashboard/fifo-lots-wac-chart | entrambi / 4 | `/dashboard` | Stesso pannello, scorrere al grafico prezzo medio (WAC) | admin, dati LIVE | `lots/LotWacPriceChart.svelte` |
| dashboard/fifo-lots-gantt-chart | entrambi / 4 | `/dashboard` | Scorrere al Gantt dei lotti | admin, dati LIVE | `lots/LotGanttChart.svelte` |
| dashboard/fifo-lots-table | entrambi / 4 | `/dashboard` | Scorrere alla tabella unificata dei lotti | admin, dati LIVE | `lots/UnifiedLotsTable.svelte` |
| dashboard/fifo-lots-comparison-chart | entrambi / 4 | `/dashboard` | Scorrere al grafico di confronto dei lotti | admin, dati LIVE | `lots/LotComparisonChart.svelte` |
| dashboard/fifo-lots-comparison-chart-return | entrambi / 4 | `/dashboard` | Nel grafico di confronto → modalità «Rendimento» | admin, dati LIVE | `LotComparisonChart.svelte` |
| dashboard/fifo-lots-custody-modal | entrambi / 4 | `/dashboard` | Tabella lotti → prima riga ⋮ → «Vedi dettagli» → modale custodia | admin, dati LIVE | `lots/LotCustodyModal.svelte` |
| dashboard/transactions-tab | entrambi / 4 | `/dashboard` | Scheda «Transazioni» della dashboard | **Demo** (`signInAsDemo`), dati LIVE | `dashboard/+page.svelte`, `transactions/TransactionsTable.svelte` |
| dashboard/empty-state | entrambi / 4 | `/dashboard` | Accedere con un account senza dati → Dashboard vuota | **e2e_test_empty** | `dashboard/+page.svelte` |
| dashboard/data-quality-banner | entrambi / 4 | `/dashboard` | Banner «Qualità dati» in alto → espanderlo: prezzi vecchi (Apple, Microsoft) e coppia FX USD-CHF mancante | **Demo** (`signInAsDemo`), dati LIVE. **MOCK**: gli avvisi, aggiunti al rapporto | `ui/feedback/DataQualityBanner.svelte` |
| dashboard/data-quality-sync-rates | entrambi / 4 | `/dashboard` | Banner espanso → problema «Tassi di cambio mancanti» (EUR-GBP, EUR-USD) con pulsante «Sincronizza tassi» | **Demo** (`signInAsDemo`), dati LIVE. **MOCK**: l'avviso, aggiunto al rapporto | `DataQualityBanner.svelte` |
| dashboard/risk-hurt | entrambi / 4 | `/dashboard` | Periodo 1A → scheda «Rischio» → «Perdite»: «Quanto può fare male?» (card, sott'acqua, istogramma) | **Demo** (`TEST_DEMO`), dati LIVE (benchmark azzerato in localStorage) | `risk/levels/RiskLevelsPanel.svelte` |
| dashboard/risk-diversification | entrambi / 4 | `/dashboard` | Rischio → «Diversificazione»: «Sono diversificato come credo?» | **Demo** (`TEST_DEMO`), dati LIVE (benchmark azzerato in localStorage) | `RiskLevelsPanel.svelte` |
| dashboard/risk-paid | entrambi / 4 | `/dashboard` | Rischio → «Rendimento»: «Sto venendo pagato per questo rischio?» con benchmark «MSCI World Index» | **Demo** (`TEST_DEMO`), dati LIVE (benchmark preimpostato in localStorage: sceglierlo a mano) | `RiskLevelsPanel.svelte` |
| dashboard/risk-whatif | entrambi / 4 | `/dashboard` | Rischio → «Scenari»: «Cosa succede se…?» → aprirlo → «+ Replay storico» → preset «Crisi finanziaria globale» → «Esegui» | **Demo** (`TEST_DEMO`). **MOCK** (finestra della crisi iniettata via route sulla query di rischio) | `risk/levels/l4/L4Replay.svelte`, `RiskLevelsPanel.svelte` |
| dashboard/coupons-months, -bonds | entrambi / 4 | `/dashboard` | Periodo 1A → card «Calendario delle cedole» → «Per mese» / «Per obbligazione» | **Demo** (`signInAsDemo`), dati LIVE | `lib/features/coupon-calendar/PortfolioCouponsCard.svelte`, `CouponCalendar.svelte` |
| dashboard/allocation-tab | entrambi / 4 | `/dashboard` | Periodo 1A → scheda «Allocazione»: riquadri della base, filtri, grafico e tabella («Dove sono esposto?») | **Demo** (`signInAsDemo`), dati LIVE | `lib/features/portfolio-view/PortfolioAllocationTab.svelte`, `lib/features/allocation/AllocationResults.svelte` |
| dashboard/allocation-filters | entrambi / 4 | `/dashboard` | Scheda «Allocazione» → colonna dei filtri (classi e asset compresi). Su telefono si apre dal pulsante «Filtri» | **Demo** (`signInAsDemo`), dati LIVE | `lib/features/allocation/AllocationFilterPanel.svelte` |
| dashboard/allocation-matrix | entrambi / 4 | `/dashboard` | Scheda «Allocazione» → in fondo, la griglia «Classe × Settore» | **Demo** (`signInAsDemo`), dati LIVE | `lib/features/allocation/AllocationMatrix.svelte` |
| dashboard/positions-yoc | entrambi / 4 | `/dashboard` | Scheda «Posizioni» → «Portafoglio» → «Tabella» → dal selettore delle colonne (occhio) lasciare Asset, YoC e, su desktop, Valore | **Demo** (`signInAsDemo`), dati LIVE | `lib/features/dashboard/ExposureTable.svelte` |
| dashboard/positions-return-chart | entrambi / 4 | `/dashboard` | Posizioni → «Portafoglio» → «Tabella» → spuntare Apple Inc. e Microsoft → grafico «Rendimento delle posizioni» sotto la tabella | **Demo** (`signInAsDemo`), dati LIVE | `lib/features/dashboard/PositionsReturnChart.svelte` |
| dashboard/positions-fx-on-cash | entrambi / 4 | `/dashboard` | Posizioni → «Periodo» → «Tabella» → tabella «Altri effetti del periodo», riga «Effetto cambio sulla liquidità» | **Demo** (`signInAsDemo`), dati LIVE | `lib/features/dashboard/OtherPeriodEffectsTable.svelte` |
| dashboard/risk-questions | entrambi / 4 | `/dashboard` | Periodo 1A → scheda «Rischio» → barra delle domande → «Diversificazione». Su telefono: toccare il nome della domanda, resta aperto il menu | **Demo** (`TEST_DEMO`), dati LIVE, senza benchmark | `lib/features/risk/levels/RiskLevelNav.svelte` |
| dashboard/risk-move | entrambi / 4 | `/dashboard` | Periodo 1A → scheda «Rischio» → «Movimenti»: il blocco «Come si muove?» | **Demo** (`TEST_DEMO`), dati LIVE, senza benchmark | `lib/features/risk/levels/RiskLevelsPanel.svelte` |
| dashboard/risk-paid-time | entrambi / 4 | `/dashboard` | Periodo 1A → scheda «Rischio» → «Rendimento» con benchmark «MSCI World Index» → grafico «Rischio e rendimento, nel tempo», con il cursore del tempo | **Demo** (`TEST_DEMO`), dati LIVE (benchmark preimpostato: sceglierlo a mano) | `lib/features/risk/levels/RiskLevelsPanel.svelte` |
| dashboard/risk-paid-bars | entrambi / 4 | `/dashboard` | Come sopra → «Rendimento per anno: il portafoglio e i benchmark» | come sopra | `lib/features/risk/levels/L3BenchmarkBars.svelte` |

## security

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| security/connection-indicator | entrambi / 4 | `http://lf-e2e.lan:<porta>/dashboard` | Aprire l'app da un nome di rete locale (non localhost) → periodo 1A → (mobile: ☰) → clic sull'indicatore di sicurezza della connessione → dettagli aperti, col puntatore sopra | **Demo** (`TEST_DEMO`), dati LIVE. Serve un hostname LAN (regola di risoluzione del browser) | `layout/ConnectionSecurityIndicator.svelte`, `layout/Header.svelte`, `layout/Sidebar.svelte` |
| security/connection-indicator-attention | entrambi / 4 | `http://lf-e2e.lan:<porta>/dashboard` | Come `connection-indicator`, ma l'istanza ha controlli di sicurezza da guardare: punto rosso sullo scudo e riga «avvisi di sicurezza» nei dettagli | **Demo** (`TEST_DEMO`), dati LIVE. **MOCK**: la pagina lo crede amministratore e legge i controlli da una fixture. Serve un hostname LAN | `layout/ConnectionSecurityIndicator.svelte` |

## settings

Entrambi i viewport e 4 lingue, di norma con l'utente admin su `/settings`; le eccezioni sono scritte nella riga.

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| settings/user-preferences | entrambi / 4 | `/settings` | Menu → Impostazioni → scheda «Preferenze» | admin | `routes/(app)/settings/+page.svelte`, `lib/features/settings/tabs/PreferencesTab.svelte` |
| settings/global-settings | entrambi / 4 | `/settings` | Impostazioni → scheda «Amministrazione/Globali» (alto su desktop) | admin | `lib/features/settings/tabs/GlobalSettingsTab.svelte` |
| settings/about | entrambi / 4 | `/settings` | Impostazioni → scheda «Informazioni» | admin | `lib/features/settings/tabs/AboutTab.svelte` |
| settings/password-modal | entrambi / 4 | `/settings` | Impostazioni → pulsante «Cambia password» | admin | `lib/features/settings/PasswordChangeModal.svelte`, aperta da `ProfileTab.svelte` |
| settings/profile | entrambi / 4 | `/settings` | Impostazioni → scheda «Profilo» (alto su desktop) | admin | `lib/features/settings/tabs/ProfileTab.svelte` |
| settings/scheduler-config | entrambi / 4 | `/settings` | Scheda Globali → se serve, sbloccare il lucchetto 🔒 → pulsante configurazione scheduler | admin | `lib/features/settings/SchedulerConfigModal.svelte`, `GlobalSettingsTab.svelte` |
| settings/scheduler-log | entrambi / 4 | `/settings` | Scheda Globali → clic sulla riga di stato dello scheduler → modale log | admin | `lib/features/settings/SchedulerLogModal.svelte` |
| settings/changelog-modal | entrambi / 4 | `/dashboard` | (mobile: ☰) → clic sul numero di versione in fondo al menu laterale | admin | `layout/ChangelogModal.svelte`, `layout/Sidebar.svelte` |
| settings/changelog-modal-search | entrambi / 4 | `/dashboard` | Nel changelog → cercare «Docker» → clic sul primo risultato | admin | `ChangelogModal.svelte` |
| settings/cache-panel | entrambi / 4 | `/settings` | Globali → sblocca 🔒 → categoria «Memoria» → pannello cache | admin | `lib/features/settings/CachePanel.svelte` |
| settings/about-plugin-diagnostics | entrambi / 4 | `/settings` | Informazioni → espandere «Diagnostica plugin» (alto su desktop) | admin | `AboutTab.svelte` |
| settings/about-tool-diagnostics | entrambi / 4 | `/settings` | Informazioni → «Diagnostica plugin» → sezione strumenti → espandere «Diagnostica strumenti», scorrere in fondo | admin | `AboutTab.svelte` (pannello tool) |
| settings/onboarding-replay | entrambi / 4 | `/settings?tab=preferences` | Preferenze → categoria «Onboarding» (mobile: menu a tendina delle categorie) | admin | `features/onboarding/components/OnboardingReplaySection.svelte` |
| settings/profile-email-pending | entrambi / 4 | `/settings` | Profilo con un cambio di email da confermare: riquadro «In attesa di conferma» con «Invia di nuovo» e «Annulla la richiesta» | admin. **MOCK** (cambio in sospeso) | `lib/features/settings/PendingEmailChangeBox.svelte` |
| settings/profile-sso | entrambi / 4 | `/settings` | Profilo → «Sicurezza» → riga «Account SSO» collegata, con «Scollega» | admin. **MOCK** (account collegato) | `lib/features/settings/SsoAccountRow.svelte` |
| settings/delete-account-modal | entrambi / 4 | `/settings` | Profilo → «Elimina Account»: finestra con i broker che spariscono e quelli che restano. Non si conferma | admin. **MOCK** (anteprima della cancellazione) | `lib/features/settings/AccountDeletionDialog.svelte` |
| settings/plugins | entrambi / 4 | `/settings?tab=plugins` | Impostazioni → scheda «Plugin» (alto su desktop) | **e2e_test_user** | `lib/features/plugin-settings/PluginSettingsTab.svelte` |
| settings/plugin-group-coingecko | entrambi / 4 | `/settings/plugins?family=group` | Plugin → impostazioni condivise → card «CoinGecko» ancora da configurare (la foto è la sola card) | admin | `lib/features/plugin-settings/PluginSettingsTab.svelte` |
| settings/plugin-configure-from-asset | entrambi / 4 | `/assets` | «Aggiungi Asset» → provider «Borsa Italiana» → «Configura»: la finestra delle impostazioni del plugin | admin | `lib/features/plugin-settings/PluginSettingsModal.svelte` |
| settings/password-login | entrambi / 4 | `/settings` | Impostazioni → «Amministrazione» → «Impostazioni Globali» → sbloccare → categoria «Sicurezza» → «Accesso con password», elenco aperto | admin. **MOCK** (istanza con provider di accesso) | `lib/features/settings/tabs/GlobalSettingsTab.svelte` |
| settings/email | entrambi / 4 | `/settings?tab=email` | Impostazioni → «Amministrazione» → «Email» | admin. **MOCK** (stato del server di posta) | `lib/features/email/EmailSettingsTab.svelte` |
| settings/security | entrambi / 4 | `/settings?tab=security` | Impostazioni → «Amministrazione» → «Sicurezza»: «Controlli di sicurezza» con gli avvisi e quelli superati | admin. **MOCK** (risultati dei controlli) | `lib/features/settings/security/SecurityTab.svelte` |
| settings/users | entrambi / 4 | `/settings?tab=users` | Impostazioni → «Amministrazione» → «Utenti» → aprire la riga di `marco`: account, azioni e link aperti (alto su desktop) | admin. **MOCK** (account e link da fixture) | `lib/features/settings/tabs/UsersTab.svelte` |
| settings/users-registration | entrambi / 4 | `/settings?tab=users` | Utenti → «Chi può iscriversi», elenco aperto | admin. **MOCK** (account e link da fixture) | `lib/features/settings/tabs/UsersTab.svelte` |
| settings/users-waiting | entrambi / 4 | `/settings?tab=users` | Utenti con un account in attesa di verifica dell'email e l'amministratore in attesa del setup | admin. **MOCK** (account e link da fixture) | `lib/features/settings/tabs/UsersTab.svelte` |
| settings/users-invite-link | entrambi / 4 | `/settings?tab=users` | Utenti → «Invita» → email `luca@example.com` → creare: finestra con il link da copiare | admin. **MOCK** (creazione dell'invito) | `lib/features/settings/users/InviteDialog.svelte` |
| settings/users-reset-link | entrambi / 4 | `/settings?tab=users` | Utenti → riga `marco` → «Link per reimpostare la password» → creare: finestra con il link | admin. **MOCK** (account e link da fixture) | `lib/features/settings/users/ResetLinkDialog.svelte` |
| settings/users-delete-dialog | entrambi / 4 | `/settings?tab=users` | Utenti → riga `marco` → «Elimina»: finestra con «Disattivare invece?». Non si conferma | admin. **MOCK** (account e link da fixture) | `lib/features/settings/AccountDeletionDialog.svelte` |
| settings/backup-create | entrambi / 4 | `/settings?tab=backup` | Impostazioni → «Amministrazione» → «Backup»: card «Backup dell'istanza» a riposo, con la scelta in chiaro / sicuro | admin. **MOCK** (lista dei backup) | `lib/features/backup/BackupDownloadCard.svelte` |
| settings/backup-ready | entrambi / 4 | `/settings?tab=backup` | Backup appena creato: «Backup pronto» con «Scarica» | admin. **MOCK** (job e lista dei backup) | `lib/features/backup/BackupDownloadCard.svelte` |
| settings/restore-card | entrambi / 4 | `/settings?tab=backup` | Backup → card «Ripristina un archivio» a riposo | admin. **MOCK** (ripristino e lista dei backup da fixture) | `lib/features/backup/RestoreCard.svelte` |
| settings/restore-report | entrambi / 4 | `/settings?tab=backup` | «Scegli un archivio…» → finestra «Cosa farebbe questo ripristino», con la parola da scrivere per confermare | admin. **MOCK** (ripristino e lista dei backup da fixture) | `lib/features/backup/RestoreReportModal.svelte` |
| settings/restore-allow | entrambi / 4 | `/settings?tab=backup` | Come sopra, quando per fare posto servono cancellazioni: riquadro dei backup che potrebbero essere eliminati | admin. **MOCK** (ripristino e lista dei backup da fixture) | `lib/features/backup/BackupsToRemoveBox.svelte` |
| settings/restore-owner | entrambi / 4 | `/settings?tab=backup` | Dalla stessa finestra, parola scritta e «Ripristina e riavvia»: «Chi è il titolare di questa istanza?», primo account scelto, password non scritta. Solo su un'istanza gestita | admin. **MOCK** (ripristino e lista dei backup da fixture) | `lib/features/backup/OwnerChoiceModal.svelte` |
| settings/restore-waiting | entrambi / 4 | `/settings?tab=backup` | Un ripristino confermato che attende il prossimo avvio, con la spunta per i backup da eliminare | admin. **MOCK** (ripristino e lista dei backup da fixture) | `lib/features/backup/RestoreCard.svelte`, `BackupsToRemoveBox.svelte` |
| settings/restore-rolled-back | entrambi / 4 | `/settings?tab=backup` | Dopo il riavvio, ripristino non riuscito: finestra «Il ripristino non è riuscito» con «Torna al backup» | admin. **MOCK** (ripristino e lista dei backup da fixture) | `lib/features/backup/RestartOverlay.svelte` |
| settings/restore-last-result | entrambi / 4 | `/settings?tab=backup` | «Torna al backup» → la card di ripristino dice che l'ultimo è stato annullato | admin. **MOCK** (ripristino e lista dei backup da fixture) | `lib/features/backup/RestoreCard.svelte` |
| settings/whats-new-modal | entrambi / 4 | `/dashboard` | Primo accesso dopo un aggiornamento: popup «Novità di LibreFolio» | **e2e_test_user**. **MOCK** (versione e capitolo serviti) | `lib/features/changelog/WhatsNewModal.svelte` |

## tools

Shot PAC: dati scenario, non scritti nel DB.
- Broker: «Interactive Brokers» e «DEGIRO».
- Asset: Apple Inc., Microsoft Corporation e un asset manuale «Global Bond ETF» a 52.4.
- Fonti: liquidità copiata da DEGIRO (2000 EUR), contributo «PAC» 500 EUR, conto esterno «Northwind Bank» USD 3000 (di cui 1200 usati).
- Commissione DEGIRO: 0.19%, min 1.5, max 18.
- Target: 30/30/40.
- Dettaglio completo in `fixtures/galleryPac.ts` 81-100.

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| tools/hub | entrambi / 4 | `/tools` | Menu → Strumenti | admin | `features/tools/ToolsHub.svelte` |
| tools/pac-step-liquidity | entrambi / 4 | `/tools/pac_allocator` | Strumenti → card «PAC Allocator» → compilare lo scenario → passo «Cassa» | admin + bozza digitata | `pac-allocator/planner/PacPlannerTool.svelte`, `shell/StepNav.svelte`, `shell/SummaryPanel.svelte` |
| tools/pac-step-brokers | entrambi / 4 | idem | Passo Broker → editor del broker aperto | idem | `PacPlannerTool.svelte` |
| tools/pac-step-assets | entrambi / 4 | idem | Passo «Asset» | idem | `steps/AssetsStep.svelte` |
| tools/pac-step-routing | entrambi / 4 | idem | Passo «Route» | idem | `PacPlannerTool.svelte` |
| tools/pac-step-review | entrambi / 4 | idem | Target del bond lasciati incompleti → passo «Riepilogo» (mostra gli avvisi) | idem | `PacPlannerTool.svelte` |
| tools/pac-step-targets | entrambi / 4 | idem | Passo «Obiettivi» | idem | `PacPlannerTool.svelte` |
| tools/pac-result | entrambi / 4 | idem | Bozza completa → «Calcola» → sezione allocazione del risultato | idem (solver locale) | `PacPlannerTool.svelte` |
| tools/pac-result-plan | entrambi / 4 | idem | Risultato → «Piano operativo» | idem | idem |
| tools/pac-result-proof | entrambi / 4 | idem | Risultato → «Prova e solver» | idem | idem |
| tools/rebalancer-step-assets | entrambi / 4 | `/tools/portfolio_rebalancer` | Strumenti → card «Ribilanciatore» → compilare lo scenario → passo «Asset», posizioni di Microsoft | admin + bozza digitata | `pac-allocator/planner/steps/AssetsStep.svelte` |
| tools/rebalancer-step-targets | entrambi / 4 | idem | Passo «Obiettivi» | idem | `pac-allocator/planner/steps/TargetsStep.svelte` |
| tools/rebalancer-step-strategy | entrambi / 4 | idem | Passo «Strategia», «Investi e vendi» | idem | `pac-allocator/planner/steps/RebalancerStrategyStep.svelte` |
| tools/rebalancer-step-tax | entrambi / 4 | idem | Passo «Fisco», preset «Personalizzata» | idem | `pac-allocator/planner/steps/TaxStep.svelte` |
| tools/rebalancer-result | entrambi / 4 | idem | Bozza completa → «Calcola» → sezione allocazione del risultato | idem (solver locale) | `pac-allocator/planner/result/ResultView.svelte` |
| tools/rebalancer-result-plan | entrambi / 4 | idem | Risultato → «Piano operativo» | idem (solver locale) | `pac-allocator/planner/result/OperationalPlan.svelte` |
| tools/rebalancer-result-taxes | entrambi / 4 | idem | Risultato → «Tasse del piano» | idem (solver locale) | `pac-allocator/planner/result/TaxSummary.svelte` |
| tools/pac-result-exposures | entrambi / 4 | `/tools/pac_allocator` | Risultato → «Esposizioni – ideale vs reale»: barre per tipo e settore e due mappe | idem (solver locale) | `pac-allocator/planner/result/ExposureSection.svelte`, `ExposureMaps.svelte` |

## ai-export

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| ai-export/dialog-dataset | entrambi / 4 | `/dashboard` | Periodo 1A → «AI Export» → «Esporta dati» → «Portafoglio e andamento» | **Demo** (`signInAsDemo`), dati LIVE | `lib/features/ai-export/AiExportOptionsPanel.svelte` |
| ai-export/acceptance-notice | entrambi / 4 | `/dashboard` | «AI Export» → «Richiedi analisi» → una delle analisi (nella prova: il regime di mercato) → «Copia AI Export»: avviso «Attenzione» da accettare. Si annulla | **Demo** (`signInAsDemo`), dati LIVE | `lib/features/ai-export/AiExportMenu.svelte` |

## support

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| support/donation-popup | entrambi / 4 | `/dashboard` | Accedere → popup donazione con i pulsanti social (X, Reddit, Facebook, Instagram, TikTok) | admin. **MOCK**: la risposta del login viene forzata a `show_donation_popup=true` | `lib/features/support/DonationPopupModal.svelte` |
| support/social-share-modal | entrambi / 4 | `/settings` | Impostazioni → Informazioni → card supporto → «Reddit» → modale di condivisione, messaggio scrollato in fondo | admin | `lib/features/support/SocialShareModal.svelte`, `AboutTab.svelte` |

## files

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| files/static-tab | entrambi / 4 | `/files?tab=static` | Menu → File → scheda «Risorse statiche» (alto su desktop) | admin | `routes/(app)/files/+page.svelte`, `files/FilesTable.svelte` |
| files/brim-tab | entrambi / 4 | `/files?tab=brim` | File → scheda «Report broker» | admin | `FilesTable.svelte` |
| files/static-grid | entrambi / 4 | `/files?tab=static` | Risorse statiche → vista «Griglia» | admin | `files/+page.svelte` |
| files/preview-modal-csv | entrambi / 4 | `/files?tab=brim&filename=schwab-export.csv` | Report broker → riga `schwab-export.csv` → anteprima (griglia) | admin | `files/FilePreviewModal.svelte` |
| files/preview-modal-image | entrambi / 4 | `/files?tab=static&filename=men_01.png` | Statiche → `men_01.png` → anteprima | admin | `FilePreviewModal.svelte` |
| files/preview-modal-pdf | entrambi / 4 | `…filename=ebook.pdf` | Statiche → `ebook.pdf` → anteprima (attendere ~4 s che spariscano i controlli pagina) | admin | `FilePreviewModal.svelte` |
| files/preview-modal-markdown | entrambi / 4 | `…filename=preview_markdown_sample.md` | Statiche → quel file → anteprima | admin | `FilePreviewModal.svelte` |
| files/preview-modal-text | entrambi / 4 | `…filename=preview_notes_sample.txt` | Statiche → quel file → anteprima | admin | `FilePreviewModal.svelte` |
| files/brim-report-sets | entrambi / 4 | `/files?tab=brim` | Report broker → badge dei set → filtro colonna «Caricato da» aperto | **account usa-e-getta** con broker «Danske Bank» e 7 file caricati via API | `FilesTable.svelte` |
| files/backups | entrambi / 4 | `/files?tab=backup` | File → scheda «Backup»: spazio occupato, backup sul server e pulizia automatica (alto su desktop) | admin. **MOCK** (lista dei backup e spazio) | `routes/(app)/files/+page.svelte`, `lib/features/files/StorageBar.svelte` |
| files/storage-bar | entrambi / 4 | `/files?tab=static` | File → «Risorse Statiche»: la barra «Spazio occupato» in cima alla pagina | admin. **MOCK** (spazio) | `lib/features/files/StorageBar.svelte` |

## transactions

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| transactions/list | entrambi / 4 | `/transactions` | Menu → Transazioni | **Demo** (`signInAsDemo`), dati LIVE | `routes/(app)/transactions/+page.svelte`, `transactions/TransactionsTable.svelte` |
| transactions/form-modal | entrambi / 4 | `/transactions` | Pulsante «+ Aggiungi» → modale nuova transazione (tipo di default) | admin | `modals/TransactionFormModal.svelte` |
| transactions/form-modal-sell, -dividend, -deposit, -adjustment, -transfer, -fxconversion, -cash-transfer, -withdrawal, -interest, -fee, -tax (11 shot) | entrambi / 4 | `/transactions` | «+ Aggiungi» → menu «Tipo» → scegliere SELL / DIVIDEND / DEPOSIT / ADJUSTMENT / TRANSFER (alto su desktop) / FX_CONVERSION / CASH_TRANSFER / WITHDRAWAL / INTEREST / FEE / TAX | admin | `TransactionFormModal.svelte` |
| transactions/picker-modal | entrambi / 4 | `/transactions` | Prima riga ⋮ → «Modifica» → chiudere il form → nell'editor multiplo, pulsante «Scegli transazioni» | admin | `modals/TransactionPickerModal.svelte`, `TransactionBulkModal.svelte` |
| transactions/action-modal | entrambi / 4 | `/transactions` | Prima riga (fra le prime 30) che nel ⋮ offre «Dividi» → clic su «Dividi» | admin | `modals/TransactionActionModal.svelte` |
| transactions/clone-flow | entrambi / 4 | `/transactions` | Prima riga ⋮ → «Clona» → chiudere il form → editor multiplo con il clone | admin | `TransactionBulkModal.svelte` |
| transactions/promote-merge-modal | entrambi / 4 | `/transactions?types=WITHDRAWAL,DEPOSIT&page_size=50` | Selezionare 2 righe (prelievo + deposito) → toolbar «Promuovi» → modale unione (o conferma) | admin; le righe dipendono dai dati | `modals/PromoteMergeModal.svelte` |
| transactions/bulk-delete-pair-modal | entrambi / 4 | `/transactions` | Riga che contiene «delete-safe» ed «ETH» → ⋮ → «Elimina» → editor con la coppia collegata | admin (riga di seed «delete-safe») | `TransactionBulkModal.svelte` |
| transactions/bulk-todo-banner | entrambi / 4 | `/transactions` | Importa → seleziona l'estratto conto «Demo Bank» → analizza → revisione → «Importa» → nell'editor espandere il banner «da fare» → clic sull'ultima voce (riga evidenziata) | account usa-e-getta. **MOCK**: le voci «da fare» sono iniettate nella risposta del parse | `TransactionBulkModal.svelte` |
| transactions/form-modal-reward | entrambi / 4 | `/transactions` | «+ Aggiungi Transazione» → Tipo «Premio» (alto su desktop) | admin | `TransactionFormModal.svelte` |
| transactions/form-unit-price | entrambi / 4 | `/transactions` | Nuovo acquisto di Apple su Interactive Brokers → quantità 12 → «Prezzo unitario» 83,4: sotto si legge il totale | admin. Non si salva | `lib/features/transactions/form/TxEntryModeToggle.svelte` |
| transactions/form-validate-now | entrambi / 4 | `/transactions` | Nuovo acquisto → importo 1000, data `abc`, quantità vuota → «Verifica ora»: due campi segnati in rosso | admin. Non si salva | `lib/features/transactions/form/TxFormFooter.svelte` |
| transactions/list-charges-open | entrambi / 4 | `/transactions` | Riga di un acquisto con spese → badge «2 spese»: commissione e imposta si aprono sotto | account usa-e-getta con un broker «Example Broker» e righe seminate | `lib/features/transactions/cells/TxTypeIconCell.svelte` |
| transactions/form-modal-charges | entrambi / 4 | `/transactions` | Selezionare l'acquisto → modifica: nel form, sezione «Spese collegate» con «+ Commissione», «+ Imposta» e totale | account usa-e-getta con un broker «Example Broker» e righe seminate | `lib/features/transactions/form/TxFormChargesSection.svelte` |
| transactions/charges-link-modal | entrambi / 4 | `/transactions` | Selezionare un acquisto e una commissione libera → «Collega»: finestra «Collega le spese», prima e dopo | account usa-e-getta con un broker «Example Broker» e righe seminate | `lib/features/transactions/TxChargesActionModal.svelte` |
| transactions/charges-delete-modal | entrambi / 4 | `/transactions` | Acquisto con spese → ⋮ → «Elimina»: «Tieni le spese» oppure «Elimina tutto» | account usa-e-getta con un broker «Example Broker» e righe seminate | `lib/features/transactions/TxChargesActionModal.svelte` |
| transactions/relink-events-modal | entrambi / 4 | `/transactions` | Pulsante «Ricollega eventi»: transazioni con un evento, senza evento e con più eventi | account usa-e-getta con un asset e i suoi eventi seminati | `lib/features/transactions/EventReconciliationModal.svelte` |

## brokers

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| brokers/list | entrambi / 4 | `/brokers` | Menu → Broker (alto su desktop) | **Demo** (`signInAsDemo`), dati LIVE | `routes/(app)/brokers/+page.svelte`, `brokers/BrokerCard.svelte` |
| brokers/detail | entrambi / 4 | `/brokers/[id]` | Broker → card «Harbourlane Savings» → scheda Panoramica | **Demo** (`signInAsDemo`), dati LIVE | `routes/(app)/brokers/[id]/+page.svelte` |
| brokers/edit-modal | entrambi / 4 | `/brokers/[id]` | Card «Harbourlane Savings» → pulsante «Modifica» | **Demo** (`signInAsDemo`), dati LIVE | `brokers/BrokerModal.svelte` |
| brokers/sharing-modal | entrambi / 4 | `/brokers` | Card «Coinbase» → icona condividi | admin | `brokers/BrokerSharingModal.svelte` |
| brokers/info-tab | entrambi / 4 | `/brokers/[id]` | Card «Coinbase» → scheda «Info» | admin | `brokers/[id]/+page.svelte` |
| brokers/positions-holdings-table / -holdings-map / -performance-table / -performance-map | entrambi / 4 | `/brokers/[id]` (Harbourlane Savings) | Harbourlane Savings → periodo 1A → scheda «Posizioni» → Detenute/Performance × Tabella/Mappa | **Demo** (`signInAsDemo`), dati LIVE | `dashboard/PositionsPanel.svelte`, `ExposureTable.svelte`, `ExposureTreemap.svelte`, `ContributionTable.svelte` |
| brokers/fifo-lots-panel, -wac-chart, -gantt-chart, -table, -comparison-chart, -comparison-chart-return, -custody-modal | entrambi / 4 | `/brokers/[id]` (Harbourlane Savings) | Harbourlane Savings → periodo Max → Posizioni → Detenute/Tabella → riga «Semiconductors» → menu ⋮ → «Analizza lotti» → stessi passi della dashboard | **Demo** (`signInAsDemo`), dati LIVE | `lots/LotsAnalysisPanel.svelte` + grafici dei lotti |
| brokers/transactions-tab | entrambi / 4 | `/brokers/[id]` | Broker → card «Charles Schwab» → scheda «Transazioni» | admin | `brokers/[id]/+page.svelte` |
| brokers/import-modal | entrambi / 4 | `/brokers/[id]` | Scheda Transazioni → «Storico importazioni» | admin | `brokers/BrokerImportFilesModal.svelte` |
| brokers/import-wizard-step1 | entrambi / 4 | `/transactions` | Transazioni → «Importa» → passo 1 | admin | `modals/ImportWizardModal.svelte` |
| brokers/import-wizard-step2 | entrambi / 4 | `/transactions` | Importa → «Avanti» → passo 2 (scelta file) | admin | `ImportWizardModal.svelte` |
| brokers/import-wizard-step3 | entrambi / 4 | `/transactions` | Passo 2 → spuntare `generic_simple.csv` → «Analizza» | admin | `ImportWizardModal.svelte` |
| brokers/import-wizard-step4-resolution | entrambi / 4 | `/transactions` | Passo 3 → «Continua» (confermare l'avviso) → passo 4 | admin | `ImportWizardModal.svelte` |
| brokers/import-wizard-duplicate | entrambi / 4 | `/transactions` | Come sopra, tabella del passo 4 centrata | admin | `ImportWizardModal.svelte` |
| brokers/import-bulk-staging | entrambi / 4 | `/transactions` | Prima riga ⋮ → «Modifica» → chiudere il form → editor multiplo | admin | `TransactionBulkModal.svelte` |
| brokers/import-wizard-assets-step | entrambi / 4 | `/transactions` | Importa → caricare `e2e/assets/demo_credit_agricole_titoli.csv` + `demo_credit_agricole_conto.csv` → broker «Interactive Brokers» → Avanti → Analizza → Continua → passo «Asset» | admin (file caricati e poi eliminati) | `ImportWizardModal.svelte` |
| brokers/import-wizard-fix-step | entrambi / 4 | idem | Confermare tutti gli asset → Continua → passo «Correzioni» | idem | idem |
| brokers/import-wizard-duplicates-step | entrambi / 4 | idem | Accetta tutto → Continua → passo «Duplicati» → priorità file visibile → primo livello espanso | idem | idem |
| brokers/import-nway-compare | entrambi / 4 | idem | Primo gruppo duplicati → «Confronta» | idem | `modals/TransactionCompareModal.svelte` |
| brokers/import-report-set-card | entrambi / 4 | `/transactions` | Importa → «Seleziona file» → pannello «Danske Bank» → spuntare il set (custody + cash) → espandere la card | account usa-e-getta + file campione Danske caricati via API | `transactions/import/ReportSetCard.svelte` |
| brokers/import-report-set-read-as | entrambi / 4 | idem | Card del set → menu «Leggi come» aperto | idem | `ReportSetCard.svelte` |
| brokers/import-report-set-file-menu | entrambi / 4 | idem | Riga «cash» del set → ⋮ (Anteprima / Rimuovi dal set / Elimina) | idem | `ReportSetCard.svelte` |
| brokers/import-report-set-missing | entrambi / 4 | idem | Set con il solo custody → card che segnala l'export cash mancante | idem | `ReportSetCard.svelte` |
| brokers/import-report-set-pairing | entrambi / 4 | idem | Set «gap» (2 custody + cash) → Analizza → riga del set ⋮ → «Vedi dettaglio» → sezione abbinamento | idem | `modals/ParseDetailModal.svelte` |
| brokers/import-wizard-gapfix-step | entrambi / 4 | idem | Revisione → tenere solo le righe di cassa → «Importa» → passo «Allinea con la banca» | idem | `import/GapFixStep.svelte` |
| brokers/positions-yoc | entrambi / 4 | `/brokers/[id]` (Harbourlane Savings) | Harbourlane Savings → periodo 1A → «Posizioni» → «Tabella» con le sole colonne Asset, YoC e, su desktop, Valore | **Demo** (`signInAsDemo`), dati LIVE | `lib/features/dashboard/ExposureTable.svelte` |

## media

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| media/image-edit-modal | entrambi / 4 | `/files` | File → Risorse statiche → «Carica» → scegliere un'immagine (`static/icons/transactions/buy.png`) → icona ✏️ modifica → vista ritaglio | admin | `ui/media/ImageEditModal.svelte`, `ui/media/FileUploader.svelte` |
| media/asset-picker-modal | entrambi / 4 | `/brokers/[id]` | Broker → card «Charles Schwab» → «Modifica» → clic sull'icona del broker → selettore immagini | admin | `ui/media/AssetPickerModal.svelte`, `BrokerModal.svelte` |
| media/file-uploader-empty | entrambi / 4 | `/files` | Risorse statiche → «Carica» (nessun file scelto) | admin | `FileUploader.svelte` |

## fx

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| fx/list | entrambi / 4 | `/fx` | Menu → FX → periodo 1A | admin; tassi del DB, poll live da fixture | `routes/(app)/fx/+page.svelte`, `fx/FxCard.svelte` |
| fx/list-table | entrambi / 4 | `/fx` | FX → vista «Lista» | admin | `fx/+page.svelte` |
| fx/list-filtered | entrambi / 4 | `/fx` | FX → filtro valuta → «EUR» | admin | `fx/+page.svelte` |
| fx/add-pair-routes | entrambi / 4 | `/fx` | «+ Aggiungi coppia» → USD / CHF → «Aggiungi percorso» → sezione diretti (scrollare in fondo) | admin; catalogo provider da fixture | `fx/FxPairAddModal.svelte` |
| fx/add-pair-chain | entrambi / 4 | `/fx` | Aggiungi coppia → NOK / CHF → Aggiungi percorso → espandere il gruppo catena → scegliere la prima catena | admin | `FxPairAddModal.svelte` |
| fx/sync-progress | entrambi / 4 | `/fx` | Pulsante «Sincronizza tutto» → modale di avanzamento | admin; **sync bloccato** dalla guardia offline (lo stato mostrato può differire, ?) | `fx/+page.svelte` |
| fx/detail-chart | entrambi / 4 | `/fx/EUR-USD` | FX → card «EUR/USD» → periodo 1A | admin | `routes/(app)/fx/[pair]/+page.svelte` |
| fx/detail-signals | entrambi / 4 | `/fx/EUR-USD` | Dettaglio → «Segnali» | admin | `fx/[pair]/+page.svelte` |
| fx/detail-measures | entrambi / 4 | `/fx/EUR-USD` | Dettaglio → «Misure» | admin | idem |
| fx/detail-editor | entrambi / 4 | `/fx/EUR-USD` | Dettaglio → «Modifica dati» | admin | `fx/FxDataEditorSection.svelte`, `ui/data-editor/DataEditor.svelte` |
| fx/detail-csv-import | entrambi / 4 | `/fx/EUR-USD` | Modifica dati → «Importa» | admin | `ui/data-editor/DataImportModal.svelte` |
| fx/chart-settings | entrambi / 4 | `/fx` | Pagina FX → ⚙️ impostazioni grafico | admin | `charts/ChartSettingsModal.svelte` |
| fx/provider-config | entrambi / 4 | `/fx/EUR-USD` | Dettaglio → pulsante «Provider» → modale coppia/provider | admin | `FxPairAddModal.svelte` |

## assets

Asset predefinito: ricerca «Apple» → prima card (Apple Inc.), route `/assets/[id]`.

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| assets/list | entrambi / 4 | `/assets` | Menu → Asset → periodo 1A | admin | `routes/(app)/assets/+page.svelte`, `assets/AssetCard.svelte` |
| assets/list-table | entrambi / 4 | `/assets` | Vista «Lista» (alto su desktop) | admin | `assets/+page.svelte` |
| assets/list-filtered | entrambi / 4 | `/assets` | Cercare «ETF» | admin | idem |
| assets/detail-chart | entrambi / 4 | `/assets/[id]` | Cercare «Apple» → card → periodo 1A | admin | `routes/(app)/assets/[id]/+page.svelte` |
| assets/detail-chart-candlestick | entrambi / 4 | idem | Grafico → tipo «Candele» | admin | idem |
| assets/detail-chart-rolling-return | entrambi / 4 | idem | Periodo 1S → «Rendimento a calendario/rolling» → finestra 1A → Segnali → confronto con asset «S&P 500» | admin | idem |
| assets/detail-signals | entrambi / 4 | idem | Periodo 1A → aprire «Segnali» | admin | idem |
| assets/detail-signals-ema | entrambi / 4 | idem | Segnali → selettore indicatori → gruppo Trend → «EMA» | admin | idem |
| assets/detail-signals-rsi | entrambi / 4 | idem | Momentum → «RSI» | admin | idem |
| assets/detail-signals-macd | entrambi / 4 | idem | Momentum → «MACD» | admin | idem |
| assets/detail-signals-bollinger | entrambi / 4 | idem | Volatilità → «Bollinger» | admin | idem |
| assets/detail-signals-tree | entrambi / 4 | idem | Segnali → selettore indicatori aperto (gruppo Trend) | admin | idem |
| assets/detail-signals-drawdown | entrambi / 4 | idem | Rischio → «Drawdown», parametro «storia completa» visibile | admin | idem |
| assets/chart-settings | entrambi / 4 | `/assets` | Lista asset → ⚙️ impostazioni grafico | admin | `charts/ChartSettingsModal.svelte` |
| assets/detail-events | entrambi / 4 | `/assets/[id]` | Apple → periodo Max → passare il mouse sull'evento 💰 a metà grafico → popover dividendo | admin. **MOCK**: 240 giorni di prezzi sintetici + dividendo finto | `assets/[id]/+page.svelte` |
| assets/detail-measures | entrambi / 4 | idem | Apple 1A → aprire «Misure» | admin | idem |
| assets/detail-measures-active | entrambi / 4 | idem | «+ Aggiungi misura» | admin | idem |
| assets/detail-classification | entrambi / 4 | idem | Apple → «Metadati/Classificazione» | admin | idem |
| assets/detail-editor | entrambi / 4 | idem | Apple → «Modifica dati» | admin | `assets/AssetDataEditorSection.svelte`, `DataEditor.svelte` |
| assets/create-modal | entrambi / 4 | `/assets` | «+ Aggiungi asset» | admin | `assets/AssetModal.svelte` |
| assets/type-picker-open | entrambi / 4 | `/assets` | Aggiungi asset → menu «Tipo» → espandere la famiglia ETF | admin | `AssetModal.svelte` |
| assets/create-provider-compare | entrambi / 4 | `/assets` | Aggiungi asset → «Altre info» → aggiungere un settore → Cerca online (yfinance) con ISIN `IE000NWGE006` → risultato → modale di confronto | admin. **MOCK**: fondo inventato «Northwind Global Equity UCITS ETF» | `assets/ProviderComparisonModal.svelte`, `AssetModal.svelte` |
| assets/distribution-editor-sector | entrambi / 4 | `/assets/[id]` (Tesla) | Cercare «Tesla» → card → «Modifica» → «Altre info» → editor settori | admin | `ui/input/DistributionEditor.svelte`, `AssetModal.svelte` |
| assets/distribution-editor-geographic | entrambi / 4 | idem | Scorrere all'editor geografico | admin | idem |
| assets/create-wizard-modal | entrambi / 4 | `/transactions` | Importa → Avanti → `generic_simple.csv` → Analizza → Continua → passo 4: selettore asset → «Crea nuovo» | admin | `AssetModal.svelte`, `ImportWizardModal.svelte` |
| assets/coingecko-search | entrambi / 4 | `/assets` | «+ Aggiungi Asset» → Cerca online `bitcoin`: risultati di CoinGecko (alto su desktop) | admin. **MOCK** (risposta della ricerca) | `lib/features/assets/AssetSearchAutocomplete.svelte` |
| assets/search-premium | entrambi / 4 | `/assets` | «+ Aggiungi Asset» → Cerca online `sample world equity`: sezione «Premium» sopra le altre fonti | admin. **MOCK** (risultati inventati) | `lib/features/assets/AssetSearchAutocomplete.svelte` |
| assets/provider-borsa-italiana | entrambi / 4 | `/assets` | «+ Aggiungi Asset» → nome «Enel S.p.A.» → provider «Borsa Italiana», ISIN IT0003128367: compaiono i suoi campi | admin | `lib/features/assets/AssetModal.svelte` |
| assets/provider-scheduled-investment | entrambi / 4 | `/assets/[id]` | «BTP Italia 2028» → «Modifica» → assegnazione provider: calcolatore a piano, con i periodi | admin | `lib/features/assets/ScheduledInvestmentEditor.svelte` |
| assets/edit-modal | entrambi / 4 | `/assets/[id]` | Apple Inc. → «Modifica» (alto su desktop) | admin | `lib/features/assets/AssetModal.svelte` |
| assets/enrichers-window | entrambi / 4 | `/assets/[id]` | «iShares Core MSCI World UCITS ETF USD (Acc)» → «Modifica» → «Arricchitori» → cercare `iShares Core MSCI World` | admin. **MOCK** (catalogo e risposte degli arricchitori) | `lib/features/assets/AssetModalDetails.svelte` |
| assets/bulk-edit-modal | entrambi / 4 | `/assets` | Vista a tabella → spuntare Apple, Microsoft e Tesla → modifica in blocco. Non si salva | admin | `lib/features/assets/bulk/AssetBulkEditModal.svelte` |
| assets/detail-chart-synthetic-benchmark | entrambi / 4 | `/assets/[id]` | Apple → Segnali → aggiungere «Crescita Composta» come riferimento | admin | `routes/(app)/assets/[id]/+page.svelte` |
| assets/detail-signals-obv | entrambi / 4 | `/assets/[id]` | Apple → Segnali → gruppo Volume → «OBV» | admin | `routes/(app)/assets/[id]/+page.svelte` |
| assets/detail-classification-timeline | entrambi / 4 | `/assets/[id]` | Apple → scheda «Profilo» → freccia «Versione precedente» → «Versioni nel tempo» | admin | `lib/features/assets/profile/ProfileClassification.svelte` |
| assets/detail-profile-changes | entrambi / 4 | `/assets/[id]` | «Amundi Core MSCI World UCITS ETF Acc» → «Profilo» → aprire «Ultime variazioni» | admin. Catalogo arricchitori da fixture | `lib/features/assets/profile/ProfileChangesPanel.svelte` |
| assets/detail-profile-history | entrambi / 4 | `/assets/[id]` | «Profilo» → card «Costo annuo (TER)» → orologio della storia | come sopra | `lib/features/assets/profile/ProfileHistoryModal.svelte` |
| assets/detail-profile-history-map | entrambi / 4 | `/assets/[id]` | «Profilo» → «Distribuzione geografica» → orologio della storia: barre di cosa è cambiato | admin. **MOCK** (storia dei paesi) | `lib/features/assets/profile/ProfileHistoryModal.svelte`, `ProfileMapBars.svelte` |
| assets/realign-window | entrambi / 4 | `/assets/[id]` | «Amundi Core MSCI World UCITS ETF Acc» → «Profilo» → «Riallinea»: finestra con gli arricchitori da rileggere | admin. Catalogo arricchitori da fixture | `lib/features/assets/profile/ProfileRealignModal.svelte` |
| assets/detail-profile-coupons, -floating | entrambi / 4 | `/assets/[id]` | «BTP Più Sc Fb33 EUR» → «Profilo» → card «Cedole», cedola fissa / variabile | admin. **MOCK** (piano cedolare inventato) | `lib/features/assets/profile/ProfileCoupons.svelte` |
| assets/risk-questions | entrambi / 4 | `/assets/[id]?tab=risk` | Apple → «Rischio e scenari» → «Movimenti». Su telefono: toccare il nome della domanda, resta aperto il menu | **Demo** (`TEST_DEMO`), dati LIVE | `lib/features/risk/levels/RiskLevelNav.svelte` |

## risk

Laboratorio di rischio:
- Route: `/assets?tab=correlation`, periodo 1A.
- Selezione: Apple Inc., RE Loan Milano, RE Loan Roma, Bitcoin, Ethereum.
- Benchmark: S&P 500.
- Selezione e benchmark sono preimpostati in localStorage: dal vivo vanno aggiunti a mano.

| Shot | Viewport/lingue | Route | Come arrivarci (IT) | Utente / dati | Componenti |
|---|---|---|---|---|---|
| risk/lab-correlation | entrambi / 4 | `/assets?tab=correlation` | Asset → scheda «Correlazione/Rischio» → selezionare i 5 asset → sezione correlazione | admin LIVE | `risk/AssetSetRiskPanel.svelte`, `risk/RiskAnalysisPanel.svelte` |
| risk/lab-hurt-table | entrambi / 4 | idem | Sezione tabella delle perdite | admin | `AssetSetRiskPanel.svelte` |
| risk/lab-risk-return | entrambi / 4 | idem | Sezione rischio/rendimento con benchmark S&P 500 (alto su desktop) | admin | idem |
| risk/lab-asset-picker | entrambi / 4 | idem | «+» → aggiungere Microsoft e Tesla; NVIDIA e «Test KRW Stock» risultano bloccati | admin | idem |
| risk/lab-benchmark-picker | entrambi / 4 | idem | Sezione rischio/rendimento → selettore benchmark aperto (elenco non utilizzabili visibile) | admin | idem |
| risk/lab-notice | entrambi / 4 | idem | Senza benchmark → avviso di risultati parziali (prezzo vecchio su RE Loan Roma) | admin. **MOCK** (prezzo vecchio iniettato) | idem |
| risk/lab-replay | entrambi / 4 | idem | Sezione «Replay storico» → aprire → «Esegui» → riquadro asset esclusi + tornado | admin. **MOCK** (RE Loan Roma escluso, iniettato) | idem |
| risk/whatif-simulation | entrambi / 4 | `/dashboard` | Periodo 1A → scheda «Rischio» → «Cosa succede se…?» → «+ Simulazione» → percorsi 2048, seed 123456 → «Esegui» | **Demo** (`signInAsDemo`), dati LIVE | `risk/levels/l4/L4Simulation.svelte`, `RiskLevelsPanel.svelte` |
| risk/lab-move-table | entrambi / 4 | `/assets?tab=correlation` | Sezione «Come si è mosso ciascuno?» | admin | `lib/features/risk/AssetSetMoveComparisonSection.svelte` |

---

**Conteggio per categoria:** auth 6, onboarding 3, dashboard 46, security 2, settings 38, tools 18, ai-export 2, support 2, files 11, transactions 27, brokers 35, media 3, fx 13, assets 42, risk 9 = **257**.

Su ogni riga resta un "?" dove non ho verificato:
- **Etichette dei pulsanti:** le etichette italiane esatte (es. «Analizza lotti», «Dividi», «Promuovi») sono dedotte dai `data-testid`, non lette dai file di lingua.
- **Componenti:** le liste transazioni della dashboard, forse live, sono da verificare.