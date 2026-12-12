# 🛠️ Configure, From an Asset {: #configure }

You do not have to leave an asset to change its provider's settings: **Configure** opens the same
form as this tab, for that one price provider, over the dialog you are in.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugin-configure-from-asset" alt="The plugin settings form opened with Configure over the asset dialog"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🧾 In the Asset Dialog {: #asset-dialog }

1. Open **+ Add Asset**, or **Edit** on an asset, and expand **Provider Assignment**.
2. Choose the provider. When it has settings, **Configure** sits next to its :material-help-circle-outline: help
   link; on a phone, its :material-tune: icon alone.
3. Click **Configure**, change the settings, and **Save**.

When the provider cannot work yet, a yellow warning triangle replaces the sliders icon on **Configure**, with a
tooltip saying it needs configuring. On a read-only panel the triangle shows alone, with no **Configure**. After a
save the triangle follows, and the asset you are editing stays as it was.

---

## 🔍 In Search Online {: #search-online }

When a provider must be configured before it can search, the results start with a line *… must be configured before
it can search*, naming the provider, and its own **Configure** button. Once you save, the search runs again: a
provider that could not search is never mistaken for one that found nothing.

---

## 🔗 Related {: #related }

- 🚦 **[Configured or To Configure](status.md)** — When a plugin can work
- 📡 **[Price providers](../../assets/providers/index.md)** — Which provider prices what
