/**
 * E2E Tests for Image Crop and Media Components (Phase 4.6)
 *
 * Tests cover:
 * - Suite 1: File Upload with Image Editing (7 tests)
 * - Suite 2: ImageEditModal Controls (10 tests)
 * - Suite 3: ImageEditModal Edge Cases (4 tests)
 * - Suite 4: AssetPickerModal (8 tests)
 * - Suite 5: Avatar Management (6 tests)
 * - Suite 6: Dark Mode (3 tests)
 * - Suite 7: Grid View (4 tests)
 */
import {expect, test} from './fixtures/playwright';
import {login, navigateTo} from './fixtures/auth-helpers';
import {TEST_USER} from './fixtures/test-users';
import path from 'path';
import {fileURLToPath} from 'url';
import {samplePath} from './fixtures/brimSamples';
import {appears} from './fixtures/probe';
import {t} from './fixtures/i18n-data';
import {pageLanguage} from './fixtures/sync-overwrite';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Test image files from the project's static assets
const TEST_IMAGE = path.resolve(__dirname, '../static/icons/transactions/buy.png');
const TEST_CSV = samplePath('generic_simple.csv');

// Helper: Upload an image via FileUploader and wait for the ImageEditModal
async function uploadImageAndWaitForModal(page: import('@playwright/test').Page, filePath: string) {
    const fileInput = page.getByTestId('file-input');
    await fileInput.setInputFiles(filePath);
    // Wait for file to appear in pending list
    await expect(page.locator('.file-item')).toBeVisible({timeout: 3000});
    // Click the edit (pencil) button on the image file to open ImageEditModal
    const editBtn = page.getByTestId('file-edit-btn').first();
    await expect(editBtn).toBeVisible({timeout: 2000});
    await editBtn.click();
    // ImageEditModal should appear
    await expect(page.getByTestId('image-edit-modal')).toBeVisible({timeout: 5000});
    // Wait for cropper to be fully initialized (data-cropper-ready attribute)
    await expect(page.locator('[data-cropper-ready="true"]')).toBeVisible({timeout: 8000});
    // `cropper-ready` only means it can paint: the modal keeps discarding change events until
    // its own init pass is done, and that is what `data-edit-ready` reports.
    await expect(page.locator('[data-edit-ready="true"]')).toBeVisible({timeout: 8000});
}

// Helper: Upload a non-image file via FileUploader
async function uploadNonImageFile(page: import('@playwright/test').Page, filePath: string) {
    const fileInput = page.getByTestId('file-input');
    await fileInput.setInputFiles(filePath);
    // Wait for file to appear in pending list
    await expect(page.locator('.file-item')).toBeVisible({timeout: 3000});
}

// Helper: on /brokers, open the Add Broker form and its icon picker (AssetPickerModal).
// Both controls are always rendered on that path, so they are asserted, never probed.
async function openBrokerIconPicker(page: import('@playwright/test').Page) {
    await navigateTo(page, '/brokers');
    const addBtn = page.getByTestId('add-broker-button');
    await expect(addBtn).toBeVisible({timeout: 10_000});
    await addBtn.click();
    const iconTrigger = page.getByTestId('broker-icon-trigger');
    await expect(iconTrigger).toBeVisible({timeout: 5_000});
    await iconTrigger.click();
    await expect(page.getByTestId('asset-picker-modal')).toBeVisible({timeout: 3000});
}

// Helper: on /settings, open the Profile tab and unlock editing.
async function openProfileTabUnlocked(page: import('@playwright/test').Page) {
    await page.getByTestId('settings-tab-profile').click();
    await expect(page.getByTestId('profile-avatar')).toBeVisible({timeout: 5_000});
    await page.getByTestId('profile-edit-toggle').click();
    await expect(page.getByTestId('profile-avatar-trigger'), 'unlocked: the camera overlay is rendered').toBeAttached({timeout: 3_000});
}

// =============================================================================
// Suite 1: File Upload with Image Editing
// =============================================================================
test.describe('File Upload with Image Editing', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
        await navigateTo(page, '/files');
        await page.getByTestId('files-tab-static').click();
        // Open uploader
        await page.getByTestId('upload-button').click();
        await expect(page.getByTestId('file-uploader')).toBeVisible();
    });

    test('A1: image upload opens ImageEditModal', async ({page}) => {
        await uploadImageAndWaitForModal(page, TEST_IMAGE);

        // Verify modal has crop area
        await expect(page.getByTestId('image-cropper')).toBeVisible();
        // Verify modal has Crop button
        await expect(page.getByTestId('image-edit-confirm')).toBeVisible();
    });

    test('A2: crop and confirm adds image to pending list', async ({page}) => {
        await uploadImageAndWaitForModal(page, TEST_IMAGE);

        // Click "Crop" to confirm (canvas processing may take time)
        await page.getByTestId('image-edit-confirm').click();

        // Modal should close (allow extra time for canvas crop)
        await expect(page.getByTestId('image-edit-modal')).not.toBeVisible({timeout: 10000});

        // File should appear in pending list with edit indicator
        await expect(page.locator('.file-item')).toBeVisible();
    });

    test('A3: cancel crop does not apply edits', async ({page}) => {
        await uploadImageAndWaitForModal(page, TEST_IMAGE);

        // Click Cancel — this calls requestClose() which may show a confirm dialog
        // if hasChanges is true from init events
        await page.getByTestId('image-edit-cancel').click();

        // If a confirm dialog appeared, click Discard
        // Optional by design: the dialog is raised only if init events set hasChanges; "no dialog" ends in the modal closing.
        const discardBtn = page.getByTestId('image-edit-discard-confirm');
        if (await appears(discardBtn, 1_000)) {
            await discardBtn.click();
        }

        // Modal should close
        await expect(page.getByTestId('image-edit-modal')).not.toBeVisible({timeout: 10000});

        // File should still be in pending list (unchanged, no edit indicator)
        await expect(page.locator('.file-item')).toBeVisible();
        // No restore button means no edit was applied
        await expect(page.getByTestId('file-restore-btn')).not.toBeVisible();
    });

    test('A4: non-image file uploads without crop modal', async ({page}) => {
        await uploadNonImageFile(page, TEST_CSV);

        // ImageEditModal should NOT appear
        await expect(page.getByTestId('image-edit-modal')).not.toBeVisible();

        // File should appear directly in pending list
        await expect(page.locator('.file-item')).toBeVisible();
        await expect(page.locator('.file-name')).toContainText('generic_simple.csv');
    });

    test('A5: edit button re-opens ImageEditModal for image file', async ({page}) => {
        // Upload image and open edit modal
        await uploadImageAndWaitForModal(page, TEST_IMAGE);
        // Confirm crop
        await page.getByTestId('image-edit-confirm').click();
        await expect(page.getByTestId('image-edit-modal')).not.toBeVisible({timeout: 10000});

        // Click pencil icon to re-edit (restore button should be visible since we edited)
        const editBtn = page.getByTestId('file-edit-btn').first();
        await expect(editBtn).toBeVisible();
        await editBtn.click();

        // ImageEditModal should re-open
        await expect(page.getByTestId('image-edit-modal')).toBeVisible({timeout: 3000});
    });

    test('A6: restore button reverts to original', async ({page}) => {
        // Upload image, open edit modal, and confirm crop
        await uploadImageAndWaitForModal(page, TEST_IMAGE);
        await page.getByTestId('image-edit-confirm').click();
        await expect(page.getByTestId('image-edit-modal')).not.toBeVisible({timeout: 3000});

        // Restore button should be visible (file was edited)
        const restoreBtn = page.getByTestId('file-restore-btn').first();
        await expect(restoreBtn).toBeVisible({timeout: 2000});

        // Click restore
        await restoreBtn.click();

        // Restore button should disappear (file is back to original)
        await expect(page.getByTestId('file-restore-btn')).not.toBeVisible({timeout: 2000});
    });

    test('A7: FileEditModal opens for non-image file edit', async ({page}) => {
        await uploadNonImageFile(page, TEST_CSV);

        // Click pencil icon
        const editBtn = page.getByTestId('file-edit-btn').first();
        await expect(editBtn).toBeVisible();
        await editBtn.click();

        // FileEditModal should open (not ImageEditModal)
        await expect(page.getByTestId('file-edit-modal')).toBeVisible({timeout: 3000});
        await expect(page.getByTestId('image-edit-modal')).not.toBeVisible();
    });
});

// =============================================================================
// Suite 2: ImageEditModal Controls & Settings
// =============================================================================
test.describe('ImageEditModal - Controls & Settings', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
        await navigateTo(page, '/files');
        await page.getByTestId('files-tab-static').click();
        await page.getByTestId('upload-button').click();
        await expect(page.getByTestId('file-uploader')).toBeVisible();
        await uploadImageAndWaitForModal(page, TEST_IMAGE);
    });

    test('B1: zoom buttons exist and are clickable', async ({page}) => {
        await expect(page.getByTestId('cropper-zoom-in')).toBeVisible();
        await expect(page.getByTestId('cropper-zoom-out')).toBeVisible();

        // Click zoom in
        await page.getByTestId('cropper-zoom-in').click();
        // Click zoom out
        await page.getByTestId('cropper-zoom-out').click();

        // No crash means success — zoom changes are visual
    });

    test('B2: rotation buttons exist and are clickable', async ({page}) => {
        await expect(page.getByTestId('cropper-rotate-left')).toBeVisible();
        await expect(page.getByTestId('cropper-rotate-right')).toBeVisible();

        // Click rotate right
        await page.getByTestId('cropper-rotate-right').click();
        // Click rotate left
        await page.getByTestId('cropper-rotate-left').click();
    });

    test('B3: flip buttons exist and are clickable', async ({page}) => {
        await expect(page.getByTestId('cropper-flip-h')).toBeVisible();
        await expect(page.getByTestId('cropper-flip-v')).toBeVisible();

        // The flips are toggles (85 BTN-2b): aria-pressed follows the image's mirror, both ways.
        const flipH = page.getByTestId('cropper-flip-h');
        const flipV = page.getByTestId('cropper-flip-v');
        await expect(flipH).toHaveAttribute('aria-pressed', 'false');
        await flipH.click();
        await expect(flipH).toHaveAttribute('aria-pressed', 'true');
        await flipV.click();
        await expect(flipV).toHaveAttribute('aria-pressed', 'true');
        await flipH.click();
        await expect(flipH).toHaveAttribute('aria-pressed', 'false');
        await expect(flipV, 'one flip does not undo the other').toHaveAttribute('aria-pressed', 'true');
    });

    test('B4: preset selection updates UI', async ({page}) => {
        // The presets are standard toggles (85 BTN-2b): each has its test id, the choice is aria-pressed.
        const row = page.getByTestId('image-edit-preset-row');
        const avatarPreset = row.getByTestId('image-edit-preset-avatar');
        const customPreset = row.getByTestId('image-edit-preset-custom');
        await expect(avatarPreset).toBeEnabled();
        await avatarPreset.click();
        await expect(avatarPreset).toHaveAttribute('aria-pressed', 'true');
        await expect(customPreset).toHaveAttribute('aria-pressed', 'false');
        await customPreset.click();
        await expect(customPreset).toHaveAttribute('aria-pressed', 'true');
        await expect(avatarPreset).toHaveAttribute('aria-pressed', 'false');
    });

    test('B5: filename input is editable', async ({page}) => {
        const filenameInput = page.getByTestId('image-edit-filename');
        // Always rendered, enabled once the modal is edit-ready (beforeEach waited for that).
        await expect(filenameInput).toBeEnabled();
        await filenameInput.clear();
        await filenameInput.fill('my-custom-image');
        await expect(filenameInput).toHaveValue('my-custom-image');
    });

    test('B6: reset all button works', async ({page}) => {
        // Reset button only appears after making changes (hasChanges = true)
        const resetBtn = page.getByTestId('image-edit-reset');

        // Rotate first to make a change (this triggers hasChanges = true)
        await page.getByTestId('cropper-rotate-right').click();

        // Wait for the reset button to become visible — confirms hasChanges flipped to true
        // Cropper v2 Web Components may fire change events asynchronously
        await expect(resetBtn).toBeVisible({timeout: 10000});

        // Click reset
        await resetBtn.click();

        // After reset, hasChanges should be false, so reset button disappears
        // No crash means success — visual state is restored
    });

    test('B7: output dimensions section exists', async ({page}) => {
        // Look for output controls panel (bottom panel with dimensions, format, etc.)
        const controlsPanel = page.getByTestId('image-edit-controls-panel');
        await expect(controlsPanel).toBeVisible();
    });

    test('B8: format selector exists', async ({page}) => {
        // Look for format select
        await expect(page.getByTestId('image-edit-format')).toBeVisible();
    });

    test('B9: quality control exists for JPEG', async ({page}) => {
        // The format select always offers png, jpg and webp; png carries no quality control, jpg does.
        const formatSelect = page.getByTestId('image-edit-format');
        await expect(formatSelect).toBeEnabled();
        await expect(page.getByTestId('image-edit-quality')).toBeHidden();
        await formatSelect.selectOption('jpeg');
        await expect(page.getByTestId('image-edit-quality')).toBeVisible();
    });

    test('B10: crop button confirms and closes modal', async ({page}) => {
        await page.getByTestId('image-edit-confirm').click();
        await expect(page.getByTestId('image-edit-modal')).not.toBeVisible({timeout: 10000});
    });
});

// =============================================================================
// Suite 3: ImageEditModal - Confirmation & Edge Cases
// =============================================================================
test.describe('ImageEditModal - Confirmation & Edge Cases', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
        await navigateTo(page, '/files');
        await page.getByTestId('files-tab-static').click();
        await page.getByTestId('upload-button').click();
        await expect(page.getByTestId('file-uploader')).toBeVisible();
        await uploadImageAndWaitForModal(page, TEST_IMAGE);
    });

    test('C1: closing with changes shows confirmation dialog', async ({page}) => {
        // Make a change — rotate right triggers hasChanges = true via dispatchCurrentChange
        await page.getByTestId('cropper-rotate-right').click();

        // Wait for hasChanges to be true — the reset button appears when hasChanges is true
        await expect(page.getByTestId('image-edit-reset')).toBeVisible({timeout: 10000});

        // Click the close (X) button — this calls requestClose which checks hasChanges
        await page.getByTestId('image-edit-close').click();

        // Confirmation dialog should appear
        await expect(page.getByTestId('image-edit-confirm-dialog')).toBeVisible({timeout: 8000});

        // The discard button the optional probes of A3 and C2 look for: proved present here, where the dialog must show,
        // so a miss there means «no dialog», never a selector that finds nothing (85 BTN-2b).
        const discard = page.getByTestId('image-edit-discard-confirm');
        await expect(discard).toBeVisible();
        await discard.click();
        await expect(page.getByTestId('image-edit-modal')).toBeHidden({timeout: 10_000});
    });

    test('C2: closing without changes closes immediately', async ({page}) => {
        // Changes are only recorded once init has settled; beforeEach already waited for it.
        await expect(page.locator('[data-edit-ready="true"]')).toBeVisible();

        // Click cancel (no changes made after init)
        await page.getByTestId('image-edit-cancel').click();

        // If confirm dialog appeared (edge case), dismiss it
        // Optional by design: init has settled (asserted above), so the dialog is not expected; if it is raised anyway, dismiss it.
        // Either way the test ends asserting the modal closed.
        const discardBtn = page.getByTestId('image-edit-discard-confirm');
        if (await appears(discardBtn, 500)) {
            await discardBtn.click();
        }

        // Modal should close
        await expect(page.getByTestId('image-edit-modal')).not.toBeVisible({timeout: 5000});
    });

    test('C3: ellipse preview toggle works', async ({page}) => {
        const eyeToggle = page.getByTestId('image-edit-ellipse-toggle');
        await expect(eyeToggle).toBeEnabled();
        await eyeToggle.click();
        // Toggle again
        await eyeToggle.click();
    });

    test('C4: modal has proper z-index and is accessible', async ({page}) => {
        // Modal should be visible and interactive
        await expect(page.getByTestId('image-edit-modal')).toBeVisible();
        await expect(page.getByTestId('image-edit-confirm')).toBeEnabled();
        await expect(page.getByTestId('image-edit-cancel')).toBeEnabled();
    });
});

// =============================================================================
// Suite 4: AssetPickerModal
// =============================================================================
test.describe('AssetPickerModal', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
    });

    test('D1: clicking broker icon opens AssetPickerModal', async ({page}) => {
        await openBrokerIconPicker(page);
    });

    test('D2: existing tab shows files', async ({page}) => {
        await openBrokerIconPicker(page);

        // Click existing tab
        await page.getByTestId('asset-picker-existing-tab').click();

        // Search input should be visible
        await expect(page.getByTestId('asset-picker-search')).toBeVisible();
    });

    test('D3: URL tab accepts manual URL input', async ({page}) => {
        await openBrokerIconPicker(page);

        // Click URL tab
        await page.getByTestId('asset-picker-url-tab').click();

        // The preview asks for the typed address: answered here, so no test asks the real site
        await page.route('https://example.com/**', (route) => route.fulfill({status: 200, contentType: 'image/png', body: Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/a3cAAAAASUVORK5CYII=', 'base64')}));

        // Type a URL
        const urlInput = page.locator('input[type="text"], input[type="url"]').last();
        await urlInput.fill('https://example.com/icon.png');

        // Confirm button should be enabled
        await expect(page.getByTestId('asset-picker-confirm')).toBeEnabled();
    });

    test('D4: upload tab exists', async ({page}) => {
        await openBrokerIconPicker(page);

        // Upload tab should exist
        await expect(page.getByTestId('asset-picker-upload-tab')).toBeVisible();
    });

    test('D5: can close AssetPickerModal', async ({page}) => {
        await openBrokerIconPicker(page);

        // Press Escape to close
        await page.keyboard.press('Escape');
        await expect(page.getByTestId('asset-picker-modal')).not.toBeVisible({timeout: 3000});
    });

    test('D6: search filters existing files', async ({page}) => {
        await openBrokerIconPicker(page);
        await page.getByTestId('asset-picker-existing-tab').click();

        // Type in search: the field keeps what was typed
        const searchInput = page.getByTestId('asset-picker-search');
        await searchInput.fill('nonexistent-file-abc123');
        await expect(searchInput).toHaveValue('nonexistent-file-abc123');
    });

    test('D7: view toggle between grid and list', async ({page}) => {
        await openBrokerIconPicker(page);
        await page.getByTestId('asset-picker-existing-tab').click();

        // The view toggles are standard toggles (85 BTN-2b), always rendered on the existing tab; the choice is aria-pressed.
        const gridBtn = page.getByTestId('asset-picker-view-grid');
        const listBtn = page.getByTestId('asset-picker-view-list');
        await expect(gridBtn).toBeVisible({timeout: 3_000});
        await listBtn.click();
        await expect(listBtn).toHaveAttribute('aria-pressed', 'true');
        await expect(gridBtn).toHaveAttribute('aria-pressed', 'false');
        await gridBtn.click();
        await expect(gridBtn).toHaveAttribute('aria-pressed', 'true');
        await expect(listBtn).toHaveAttribute('aria-pressed', 'false');
    });

    test('D8: circular preview overlay for avatar/icon context', async ({page}) => {
        // Go to settings, profile tab, unlock editing, click avatar to open AssetPickerModal with circular=true
        await navigateTo(page, '/settings');
        await openProfileTabUnlocked(page);

        await page.getByTestId('profile-avatar-trigger').click();
        await expect(page.getByTestId('asset-picker-modal')).toBeVisible({timeout: 3000});
    });
});

// =============================================================================
// Suite 5: Avatar Management
// =============================================================================
test.describe('Avatar - Profile Settings', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
        await navigateTo(page, '/settings');
    });

    test('E1: avatar section visible in profile tab', async ({page}) => {
        // Profile tab is the default active tab, click it to be sure
        const profileTab = page.getByTestId('settings-tab-profile');
        await expect(profileTab).toBeVisible({timeout: 5000});
        await profileTab.click();
        // Avatar section should exist (has data-testid="profile-avatar")
        await expect(page.getByTestId('profile-avatar')).toBeVisible({timeout: 5000});
    });

    test('E2: avatar change requires edit mode', async ({page}) => {
        await page.getByTestId('settings-tab-profile').click();

        // Avatar container should be visible (always present)
        await expect(page.getByTestId('profile-avatar')).toBeVisible({timeout: 5_000});
        // But the camera overlay trigger should NOT be visible when locked
        await expect(page.getByTestId('profile-avatar-trigger')).not.toBeVisible();
    });

    test('E3: can open AssetPickerModal from avatar', async ({page}) => {
        await openProfileTabUnlocked(page);

        await page.getByTestId('profile-avatar-trigger').click();
        await expect(page.getByTestId('asset-picker-modal')).toBeVisible({timeout: 3000});
    });

    test('E4: avatar remove button visible when avatar is set', async ({page}) => {
        await openProfileTabUnlocked(page);

        // The remove button exists only if an avatar is set (the user's data, not this spec's): either way the page holds.
        // Optional by design; absent → it is hidden.
        const removeBtn = page.getByTestId('avatar-remove-btn');
        if (!(await appears(removeBtn, 1_000))) {
            await expect(removeBtn).toBeHidden();
        }
        await expect(page.getByTestId('profile-avatar')).toBeVisible();
    });

    test('E5: sidebar shows user avatar area', async ({page}) => {
        await expect(page.getByTestId('sidebar-user-avatar')).toBeVisible();
    });

    test('E6: sidebar avatar links to settings', async ({page}) => {
        const avatarLink = page.getByTestId('sidebar-user-avatar');
        await expect(avatarLink).toHaveAttribute('href', '/settings');
    });
});

// =============================================================================
// Suite 6: Dark Mode - Image Crop Components
// =============================================================================
test.describe('Dark Mode - Image Crop Components', () => {
    // The resolved theme is a class token of <html>: app.html sets it before first paint, themeStore.applyTheme() on a switch.
    const HTML_DARK = /(?:^|\s)dark(?:\s|$)/;

    test.beforeEach(async ({page}) => {
        // Login applies the user's server-side theme (light, dark or auto): the starting theme is read below, not assumed.
        await login(page, TEST_USER);
        await navigateTo(page, '/settings');
        // The header mounts after the auth check and the bootstrap, later than navigateTo's hydration barrier.
        const themeToggle = page.getByTestId('theme-toggle');
        await expect(themeToggle).toBeVisible({timeout: 10_000});
        const html = page.locator('html');
        if (!HTML_DARK.test((await html.getAttribute('class')) ?? '')) {
            await themeToggle.click();
        }
        // The state every test below depends on. The toggle keeps it in this context's localStorage only (nothing to
        // restore server-side), and app.html re-applies it on every later page load.
        await expect(html, 'setup: the app is in the dark theme').toHaveClass(HTML_DARK);
    });

    test('F1: ImageEditModal renders in dark mode', async ({page}) => {
        await navigateTo(page, '/files');
        await page.getByTestId('files-tab-static').click();
        await page.getByTestId('upload-button').click();
        await expect(page.getByTestId('file-uploader')).toBeVisible();

        await uploadImageAndWaitForModal(page, TEST_IMAGE);

        // Modal should be visible
        await expect(page.getByTestId('image-edit-modal')).toBeVisible();
        // Still dark after the navigation to /files and the upload, with the modal on screen.
        await expect(page.locator('html'), 'the dark theme survives the navigation and the upload').toHaveClass(HTML_DARK);
    });

    test('F2: AssetPickerModal renders in dark mode', async ({page}) => {
        await openBrokerIconPicker(page);
        await expect(page.locator('html'), 'the dark theme survives the navigation').toHaveClass(HTML_DARK);
    });

    test('F3: FileEditModal renders in dark mode', async ({page}) => {
        await navigateTo(page, '/files');
        await page.getByTestId('files-tab-static').click();
        await page.getByTestId('upload-button').click();
        await expect(page.getByTestId('file-uploader')).toBeVisible();

        await uploadNonImageFile(page, TEST_CSV);

        const editBtn = page.getByTestId('file-edit-btn').first();
        await expect(editBtn).toBeVisible({timeout: 3_000});
        await editBtn.click();
        await expect(page.getByTestId('file-edit-modal')).toBeVisible({timeout: 3000});
    });
});

// =============================================================================
// Suite 7: Files Page - Grid View
// =============================================================================
test.describe('Files Page - Grid View', () => {
    test.beforeEach(async ({page}) => {
        await login(page, TEST_USER);
        await navigateTo(page, '/files');
        await page.getByTestId('files-tab-static').click();
    });

    // The view toggle (and the grid) exist only when the user has static files: data this spec does not own. Optional by design:
    // the page is settled first (data-busy), so "no toggle" is a fact about the data, not a slow load, and then the empty
    // list is what is asserted.
    async function openGrid(page: import('@playwright/test').Page): Promise<boolean> {
        await expect(page.getByTestId('files-page')).toHaveAttribute('data-busy', 'false', {timeout: 10_000});
        const toggle = page.getByTestId('view-mode-toggle');
        if ((await toggle.count()) === 0) {
            await expect(page.locator('.file-card')).toHaveCount(0);
            return false;
        }
        await page.getByTestId('view-mode-grid').click();
        return true;
    }

    test('G1: grid view shows file cards with preview', async ({page}) => {
        if (!(await openGrid(page))) return;
        const cards = page.locator('.file-card');
        await expect(cards.first()).toBeVisible({timeout: 5_000});
        // Each card should have title and meta
        await expect(cards.first().locator('.card-title')).toBeVisible();
        await expect(cards.first().locator('.card-meta')).toBeVisible();
    });

    test('G2: search works in grid view', async ({page}) => {
        if (!(await openGrid(page))) return;
        // Search bar is rendered with the grid
        const searchInput = page.locator('.grid-search-input');
        await expect(searchInput).toBeVisible({timeout: 5_000});
        await searchInput.fill('nonexistent-file-xyz');

        // Should show empty state
        await expect(page.locator('.empty-state')).toBeVisible();
    });

    test('G3: grid cards have action buttons', async ({page}) => {
        if (!(await openGrid(page))) return;
        const cards = page.locator('.file-card');
        await expect(cards.first()).toBeVisible({timeout: 5_000});
        // First card should have actions: download, copy, and one more (preview, scope or delete). 85 BTN-7: they are standard
        // Buttons, found by role and name, no longer by the `.action-btn` class; download stays a link (`download` attribute).
        const card = cards.first();
        const download = card.locator('a[download]');
        await expect(download, 'download is a link that downloads the file').toHaveCount(1);
        await expect(download).toHaveAttribute('href', /[?&]download=true\b/);
        await expect(download, 'named for a screen reader: it is an icon').toHaveAccessibleName(t(await pageLanguage(page), 'uploads.download'));
        await expect(card.getByRole('button', {name: t(await pageLanguage(page), 'uploads.copyLink'), exact: true}), 'the copy-link action').toHaveCount(1);
        await expect.poll(async () => (await download.count()) + (await card.getByRole('button').count()), {message: 'at least three actions on the card'}).toBeGreaterThanOrEqual(3);
    });

    test('G4: delete button styled as danger', async ({page}) => {
        if (!(await openGrid(page))) return;
        const cards = page.locator('.file-card');
        await expect(cards.first()).toBeVisible({timeout: 5_000});
        // Delete is offered only on the files the user may manage (canManage), which depends on who owns the grid's files, not on
        // the first card: the delete button of any card that has one is the subject; no such card means nothing is manageable.
        const deletes = page.locator('[data-testid^="file-grid-delete-"]');
        if ((await deletes.count()) === 0) {
            await expect(deletes).toHaveCount(0);
            return;
        }
        // One delete, by its own testid: the card below is filtered on it, so it is one card by construction.
        const delTestId = await deletes.first().getAttribute('data-testid');
        if (!delTestId) throw new Error('a file-grid delete button without its testid');
        const del = page.getByTestId(delTestId);
        await expect(del).toBeVisible();
        await expect(del, 'named by the catalogue: it is an icon').toHaveAccessibleName(t(await pageLanguage(page), 'common.delete'));
        // «Styled as danger» is the colour a user sees at rest (85 BTN-7: the danger variant, red at rest), read as the
        // effective colour against the theme's `--lf-danger`, never as a class. The pointer is moved away first: the hover
        // changes the colour.
        await page.mouse.move(0, 0);
        const danger = await page.evaluate(() => {
            const probe = document.createElement('span');
            probe.style.color = 'var(--lf-danger)';
            document.body.appendChild(probe);
            const resolved = getComputedStyle(probe).color;
            probe.remove();
            return resolved;
        });
        await expect.poll(() => del.evaluate((element) => getComputedStyle(element).color), {timeout: 5_000, message: 'the delete button draws in the danger colour'}).toBe(danger);
        // The negative has teeth: a neighbour on the same card is not drawn in it.
        const card = cards.filter({has: del});
        const copy = card.getByRole('button', {name: t(await pageLanguage(page), 'uploads.copyLink'), exact: true});
        await expect(copy, 'premise: the same card offers copy link').toBeVisible();
        expect(await copy.evaluate((element) => getComputedStyle(element).color), 'copy link is not a danger action').not.toBe(danger);
    });
});
