# ✏️ Change a Setting {: #change-a-setting }

Every setting of the tab changes the same way: unlock the tab, edit, save.

---

## 🔓 1. Unlock the tab {: #1-unlock-the-tab }

**Where:** **Settings › Administration › Global Settings**. The panel groups the settings by category.
Click the **lock icon** (🔒) in the header.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Global Settings, tab locked: the categories on the left, every setting with its value, then the scheduler status, its schedule and the server caches" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💾 2. Edit and save {: #2-edit-and-save }

- Nothing is written until you click **Save** next to a setting or **Save All** in the header. **Undo** and **Undo All** bring back the saved values.
- **Reset to Default** and **Reset All to Defaults** fill in the defaults, ready to save.
- Saved values apply right away, without a restart.

??? note "🔒 Locking with unsaved changes — when a dialog asks first"

    Click the lock with unsaved changes: it asks whether to discard them. **Cancel** keeps your edits; **Discard** brings back the saved values and locks the tab.

??? tip "💻 Missing settings — recreate them from the command line"

    Every server start recreates the missing settings with their default value. To do it without a restart, **in the server's terminal**, with the [command-line tool](../cli_tools/index.md):

    ```bash
    pipenv run ./dev.py user init-settings
    ```

    The values you changed are kept.
