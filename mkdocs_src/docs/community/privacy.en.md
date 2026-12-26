# 🔒 Privacy of This Guide

This page is about the guide you are reading: the public website, and the copy inside a LibreFolio installation under
`/mkdocs/`. The app keeps its own data and makes its own connections, which this page does not cover.

Whoever runs an installation can read everything stored in it. You can take a copy of your own data with
**Download my data**, in your [profile](../user/settings/profile/index.md#your-data). If you run an installation,
read [Privacy for Hosts](../admin/privacy_for_hosts.md).

The guide has no analytics and sets no cookies. Search runs in your browser.

---

## 💾 What the guide keeps in your browser

| Name | What it remembers |
|---|---|
| `….__palette` | The light or dark theme |
| `gallery-lang` | The language of the screenshots |
| `librefolio-locale`, `librefolio-theme` | Your language and theme, shared with the app |
| `lf-docs-search-all-languages` | Whether the search looks in all languages |
| `….__source` | The GitHub figures at the top of the page |
| `lf-docs-search-query`, `docs-scroll-pct` | Your search and your place on the page, while it reloads |

The `…` stands for the address of the guide, such as `/mkdocs/`.

The last two rows are forgotten when you close the tab; the others stay until you clear the site's data.

Inside an installation, the guide and the app share one address, so the guide reads the app's theme and language.

---

## 🌐 Other sites your browser contacts

Each of these sites can see your IP address, your browser and the address of the site that holds the guide.

| Site | When | What for |
|---|---|---|
| GitHub (`api.github.com`) | On any page | Stars, forks and latest version at the top |
| GitHub (`raw.githubusercontent.com`, `api.github.com`) | On the home page, near the download figures | Download statistics |
| A central bank, broker or price service | When the guide holds no copy of its logo (a few sites), or when both the guide's and the public guide's copy fail to load | That logo |

The guide shows its own copies of the logos of banks, brokers and price services, so reading about one does not
contact its site. The exception is the few sites that do not let the guide keep a copy.

A site that sends your browser a file may also set its own cookies.

A link to another site contacts that site only when you click it.

### 🏠 A copy inside an installation

Your own server sends these pages, and whoever runs it decides what it logs. The browser also contacts:

- **The public guide** (`librefolio.github.io`), on every page, for the list of pages in each language.
- **The public guide** again for the screenshots and logos that the copy does not hold, such as the screenshots in the
  light Docker image.
- **jsDelivr** for formulas and diagrams, only if the guide's own files for them do not load.

---

## 🌍 The public website

The public guide is hosted on GitHub Pages. GitHub logs and stores the IP address of every visitor for security
purposes, whether or not the visitor is signed in to GitHub
([GitHub's description](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages#data-collection)).

How GitHub handles that data is in the
[GitHub Privacy Statement](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).
