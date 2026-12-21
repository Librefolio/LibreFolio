/**
 * Settings Types
 *
 * Types for user preferences and global application settings.
 * Derived from Zod schemas in generated.ts.
 */

import {z} from 'zod';
import {schemas} from '$lib/api/generated';

// =============================================================================
// TYPES DERIVED FROM ZOD SCHEMAS
// =============================================================================

/**
 * User settings (preferences).
 * Retrieved from GET /settings/user
 */
export type UserSettings = z.infer<typeof schemas.UserSettingsRead>;

/**
 * Single global setting.
 */
export type GlobalSetting = z.infer<typeof schemas.GlobalSettingRead>;
