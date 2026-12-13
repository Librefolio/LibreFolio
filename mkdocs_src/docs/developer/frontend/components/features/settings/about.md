# ℹ️ About Tab and Legal Notice

The read-only About tab, and the legal notice of the instance, which the tab shares with the Welcome page, the sign-in
pages and the sidebar.

---

## ℹ️ AboutTab {: #abouttab }

`lib/features/settings/tabs/AboutTab.svelte`, read-only system information. The root, `about-tab`, carries
`data-busy` while it loads.

- **Version** (from the Git tag): `about-version`, the `app_version` of `GET /system/info`; a click opens the
  changelog.
- **Links**: website, GitHub, license.
- **Support** (`about-support-card`): `SupportActions`, whose **Buy Me a Coffee** link and «Or share» divider follow
  `donationsVisible()`, shown only once `GET /system/instance` has answered `selfhosted`
  ([Instance configuration](../../../state/app-state/instance-config.md#instance-config)). The share buttons stay on every instance.
- **Legal notice** (`about-legal-card`): the `legal.title` heading, then [`LegalNotice`](#legal-notice). It does not
  depend on the diagnostics: it shows, links included, when `GET /system/info` fails.
- **System information**: backend/frontend info (versions, platform, dependencies), with **Copy for Issue**
  (`about-copy-report`).

---

## ⚖️ The legal notice {: #legal-notice }

`lib/features/legal/` holds the legal notice of the instance: two components that read `legal` of `instanceConfig`,
the `{terms_url, privacy_url}` of `GET /system/instance`
([Public instance configuration](../../../../architecture/settings/public_instance.md#public-instance-configuration)).

| Component | Shows | Used by |
|---|---|---|
| `LegalNotice.svelte` (`legal-notice`) | `legal.disclaimer`, then a row with **Terms of service** (`legal-terms-link`, `legal.terms`) and **Privacy policy** (`legal-privacy-link`, `legal.privacy`), each only while its address is set; no row without either | `AboutTab` (`about-legal-card`); `WelcomePage`, under its card ([Welcome](../../../onboarding/login-to-first-guide.md#welcome)) |
| `LegalLinks.svelte` (`legal-links`) | One line: `legal.disclaimerShort`, then the same two links, each after a `·`. Prop `tone`: `page` (the default) or `bar`, the colours of the sidebar's bar | [`AuthPageFrame`](../auth/link-cards.md#authpageframe-and-authcard) (`auth-legal-links`), under the card of every sign-in page; `Sidebar` (`sidebar-legal-links`, `tone="bar"`), after the version while the sidebar is expanded |

- Both links open in a new tab, with `rel="noopener noreferrer"`: the page they open gets no `window.opener` and no
  `Referer`.
- Neither component loads the configuration: the page around it does (the `(app)` layout, `AuthPageFrame`). The default
  configuration has no `legal`, so until the answer the notice shows without links, and the links appear in place when
  it lands.
- The keys `legal.title`, `legal.disclaimer`, `legal.disclaimerShort`, `legal.terms` and `legal.privacy` belong to the
  `app` i18n subsystem (`frontend/src/lib/i18n/app/`, prefix `legal`).
- AI Export carries the English texts of `legal.title` and `legal.disclaimer` as the `legal_notice` section of every
  prompt, whatever the interface's language, without the components and without links
  ([Exact Prompt Order](../../../../architecture/patterns/ai_export_composition/index.md)).
- A test keeps those two constants equal to the English catalogue, so a change to either text changes every exported
  prompt.
- Colour roles only, as everywhere: no palette class and no `dark:` variant, which the tests check in each place.

**Tests.** `./dev.py test front-utility component-unit` runs `LegalNotice.test.ts`, `LegalLinks.test.ts`,
`AboutTab.legal.test.ts`, `AuthPageFrame.legal.test.ts` and `Sidebar.legal.test.ts`;
`./dev.py test front-utility onboarding-component-unit` runs `WelcomePage.legal.test.ts`.
