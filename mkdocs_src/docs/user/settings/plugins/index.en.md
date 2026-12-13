# 🧩 Plugin Settings

The **Plugins** tab holds what the price and exchange-rate sources ask for: the API key of a paid data source, a
region, or a preference of your own. Every user has it; what you can change there depends on
[whose setting it is](personal-and-instance.md).

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins"
         alt="The Plugins tab: the menu on the left with All, To configure and the families, each with its count; the search field; the Prices family with the Borsa Italiana, CoinGecko, CSS Web Scraper, JustETF and Yahoo Finance forms, each with its badge, its settings and its Calls block">
</div>

Open **Settings** (gear icon in the sidebar), then **Plugins**, after **Preferences**; on a phone, the tab with the
puzzle-piece icon. The book icon at the top of the tab opens this guide.

---

## 📋 What the Tab Lists {: #what-is-listed }

Every plugin that asks for something, and every plugin that calls an outside service, for its
[Calls](calls.md) block.

Each sits under its family, such as **Prices** for the
[price providers](../../assets/providers/index.md), **Exchange rates** for the
[exchange-rate providers](../../fx/providers/index.md) and **Broker imports** for the
[broker import plugins](../../transactions/import/index.md). A family with no such plugin is left out.

Among the plugins shipped with LibreFolio:

| Plugin | What it asks for |
|---|---|
| **JustETF**, **Borsa Italiana** | A personal [search preference](search-preferences.md) |
| **CoinGecko** | An [account card](../coingecko-key.md) (API key and plan) and a few settings of its own |
| **Banxico**, **BOK** (exchange rates) | A key; for Banxico, a token |
| **Generic CSV** (broker import) | A personal **Date format**, the order of day, month and year in your files ([Date format](../../transactions/import/generic-csv.md#day-month-order)) |
| **Yahoo Finance**, most central banks | Nothing: only their **Calls** block |

A plugin added to your installation may ask for more. The **Tools** group appears only for a
[Tool](../../tools/index.md) with settings of its own, and none has any. When no plugin asks for anything, the tab
says *No installed plugin asks for settings.*

---

## 📚 In This Section {: #in-this-section }

| Page | What it covers |
|---|---|
| 🧾 **[One Plugin, One Form](form.md){: #form }** | Save, discard, the messages of a refused save, [Use the default](form.md#use-the-default){: #use-the-default } |
| 👥 **[Personal and Whole-Instance Settings](personal-and-instance.md){: #personal-and-instance }** | Whose each setting is, and [the settings the server sets](personal-and-instance.md#set-by-the-server){: #set-by-the-server } |
| 🔐 **[Secrets](secrets.md){: #secrets }** | API keys and tokens: write-only, replace, clear |
| 🚦 **[Configured or To Configure](status.md){: #configured }** | The badge of each plugin, and [what a setting with a problem says](status.md#problems){: #problems } |
| 📊 **[Calls and Their Limits](calls.md){: #calls }** | How many calls a plugin made, and the limits an administrator sets |
| 🛠️ **[Configure, From an Asset](configure.md){: #configure }** | The same form, opened from the asset dialog or from **Search Online** |
| 🔎 **[Search Preferences](search-preferences.md){: #search-preferences }** | JustETF's currency and Borsa Italiana's language, and [the 👑 in the results](search-preferences.md#crown){: #crown } |

---

## 🧭 The Menu {: #menu }

On the left of the tab, as in **Global Settings**, a menu chooses what the page shows:

- **All**: every plugin once, under its family. The shared settings cards are under **Shared** only; a plugin that
  reads one links to it.
- **To configure**: only the plugins that still miss something. It appears when one does.
- One family: **Prices**, **FX rates**, **Imports** (the broker import plugins), **Tools**, **Asset profile** and
  **Shared** (a settings card several plugins share, such as the [CoinGecko account](../coingecko-key.md)).

Each entry shows how many plugins it holds; an amber dot marks a family with a plugin to configure. On a phone the
menu is the **Category** list above the page. **Open**, on a plugin's shared settings row, shows the card even when
the menu hides it.

### 🔎 Search {: #search }

The **Search plugins or settings** field keeps the cards that hold **every word** you type, in any of their texts:
name and code, description, and the names and descriptions of the settings, in the language of the page.

- Capitals and accents do not matter; spelling does (*gecko*, not *geko*).
- Numbers are never searched: a count or a limit is not a word.

!!! example "Two searches"

    *swiss* finds the **Swiss National Bank**, whose description says so (*svizzera* in Italian). *gecko daily limit*
    finds only the **CoinGecko** account card: the CoinGecko price plugin has no limit of its own.

The menu's numbers follow the search, and its entries stay, with 0. When nothing matches, the page says so; inside
one family, a link searches them all.

The page's address keeps the choice and the search, as in `…/settings/plugins?family=fx&q=swiss`: bookmark it or
send it, and **Back** returns to the previous choice. The link of the *to configure* window opens the page on its
plugin.

---

## 🔗 Related {: #related }

- 🎛️ **[User Preferences](../preferences.md)** — Language, base currency, theme and guides
- ⚙️ **[Settings Overview](../index.md)** — Every tab of Settings
- 📡 **[justETF](../../assets/providers/justetf.md)** and 🇮🇹 **[Borsa Italiana](../../assets/providers/borsa-italiana.md)** — The two providers with a search preference
- 🔑 **[Get and Set the CoinGecko Key](../coingecko-key.md)** — A shared account: the key every CoinGecko plugin uses
- 🛠️ **[Plugin Settings for administrators](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — The server variables, the instance key and the encryption of the secrets
- 🧩 **[Plugin Settings for developers](../../../developer/architecture/patterns/plugin_settings/index.md)** — How a plugin declares its settings
