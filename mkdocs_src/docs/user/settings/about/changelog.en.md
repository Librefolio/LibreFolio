# 📜 Changelog Modal {: #changelog-modal }

The **changelog modal** shows what changed in each release of LibreFolio, in your interface language. Open it from
the **version number at the bottom of the sidebar**, on any page, or from the **version label under the title** of
the [About](index.md) tab.

<div class="lf-screenshot-carousel" data-carousel="changelog-modal" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="changelog-modal" data-title="Releases"
         alt="Changelog modal with foldable releases and search">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="changelog-modal-search" data-title="Search"
         alt="Changelog modal search opening the matching folds">
</div>

- Only the most recent release starts open; its sections and sub-sections fold too. **Expand all** and
  **Collapse all** open or close them all.
- A version chip at the top unfolds that release and scrolls to it.
- The search opens the sections that match; a result chip jumps to the exact spot.
- A release not translated yet appears in English, marked **Not translated yet**. A link opens the changelog file on
  GitHub.

---

## 🔄 Checking for updates

The modal header has a **Check for updates** button: it compares the version running here with the latest
**stable** release on GitHub, read again rather than taken from the automatic check's hourly memory. Your instance asks GitHub, not your browser.

When an administrator has turned the [automatic check](../../../admin/settings/what_each_setting.md#setting-check-for-a-new-version) off, only administrators see the button.

A release
counts only once its Docker image is on the registry, so one still being built is not offered yet
([Update Notifications](../../../admin/index.md#update-notifications)).

A check started here always tells you how it went:

- If LibreFolio is **up to date**, a confirmation toast appears, with the version detected online.
- If GitHub has **no stable release**, or a newer release's **Docker image is not available yet**,
  a warning says so.
- If the check **fails**, for example when GitHub or the registry cannot be reached, an error asks you to try again.
  A failed check never reports that you are up to date.
- If a newer release exists and you are an **admin**, the **New version available** modal opens on top of the
  changelog, with **How to update** (the [updating guide](../../installation.md#updating)) and **Release notes on
  GitHub**.

    <div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
        <img class="gallery-img" data-category="auth" data-name="update-available-modal" alt="The New version available dialog over the Dashboard, as at sign-in: the running and the new version side by side, How to update, Release notes on GitHub, Skip this version and Remind me later">
    </div>

    **Remind me later** brings it back at the next sign-in; **Skip this version** stops the automatic check from
    prompting again for that release, while a check started here still shows it. Admins are also checked
    automatically at sign-in ([Update Notifications](../../../admin/index.md#update-notifications)).
- If a newer release exists and you are **not an admin**, the **Update available — contact an administrator** dialog
  lists the instance's administrators, so you know whom to ask. Their email addresses, when available, come with a
  mailto link and a copy button. Users who are not admins are never checked automatically.

---

## ✨ What's new after an update {: #whats-new }

When LibreFolio has been updated since your last visit, the next time you open it a **What's new in LibreFolio**
window shows the part of the changelog for each version released since the last one you saw.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="whats-new-modal" alt="The What's new in LibreFolio window with the changelog part of the new version, Full changelog and Got it">
</div>

- Each part is in your interface language when its translation is ready; otherwise it is in English,
  marked **Not translated yet**, as in the changelog.
- **Full changelog** opens the complete changelog on GitHub, in a new tab.
- **Got it** closes the window, and so do <kbd>Esc</kbd> and a click outside it. It does not come
  back until the next update. If LibreFolio cannot record that you closed it, for example because
  the connection dropped, the window shows again the next time you open LibreFolio.
- It waits until no guide and no other window is open, and comes before the
  [donation popup](support.md#donation-popup) and the update notice.
- A new account never sees it: it starts with the version it was created on.

??? info "Data from an earlier version"

    An account older than this window has no last version seen: the window shows the part of the version running.

---

## 🔗 Related

- ℹ️ **[About](index.md)** — Version, license and system information
- 🔔 **[Update Notifications](../../../admin/index.md#update-notifications)** — The automatic check, for administrators
