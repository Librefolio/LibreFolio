/**
 * User & Authentication Types
 *
 * Types for user authentication and profile management.
 * Derived from Zod schemas in generated.ts.
 */

import {z} from 'zod';
import {schemas} from '$lib/api/generated';

// =============================================================================
// TYPES DERIVED FROM ZOD SCHEMAS
// =============================================================================

/**
 * User information returned from authentication endpoints.
 * Used in login response, /auth/me, register response, etc.
 */
export type AuthUser = z.infer<typeof schemas.AuthUserResponse>;

// =============================================================================
// FRONTEND-ONLY TYPES
// =============================================================================

/** Catalogue keys of the sign-in failures the login card translates. */
export type AuthErrorKey = 'auth.invalidCredentials' | 'auth.invalidInput' | 'auth.loginFailed' | 'auth.accountDisabled' | 'auth.loginServerUnreachable' | 'auth.loginServerError' | 'auth.tooManyAttempts' | 'email.verification.loginRequired';

/**
 * Why the last sign-in failed: a catalogue key, translated where it is drawn so it follows
 * the language. Never the transport's own message: that is English, whatever the language.
 */
export type AuthError = {key: AuthErrorKey};

/**
 * Authentication state for the auth store.
 */
export interface AuthState {
    /** Currently authenticated user, or null if not logged in */
    user: AuthUser | null;
    /** Whether an auth operation is in progress */
    isLoading: boolean;
    /** Why the last sign-in failed, or null */
    error: AuthError | null;
    /** Whether initial auth check has completed */
    isInitialized: boolean;
}
