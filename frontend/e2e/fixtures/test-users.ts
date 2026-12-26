/**
 * Test user credentials
 * These users are created by _ensure_test_users() in test_runner.py
 */

export const TEST_USER = {
    username: 'e2e_test_user',
    email: 'e2e@test.example.com',
    password: 'E2eTestPass123!',
};

export const TEST_ADMIN = {
    username: 'e2e_test_admin',
    email: 'e2eadmin@test.example.com',
    password: 'E2eAdminPass123!',
};

// Second user for multi-user tests
export const TEST_USER_2 = {
    username: 'e2e_test_user2',
    email: 'e2e2@test.example.com',
    password: 'E2eTestPass456!',
};

// Gallery empty-state user — no broker access, used to photograph dashboard empty state
export const TEST_EMPTY = {
    username: 'e2e_test_empty',
    email: 'empty@test.example.com',
    password: 'E2eEmptyPass123!',
};

// A margin broker of its own with one asset still sold short (populate_short_position): the pictures and checks of
// short sales. No other user can open it.
export const TEST_SHORT = {
    username: 'e2e_user_short',
    email: 'short@test.example.com',
    password: 'E2eShortPass123!',
};

// A year of operations a person could have written, on three brokers of its own (demo_year.py): the guide's pictures and
// the public demo. No other user can open them.
export const TEST_DEMO = {
    username: 'Demo',
    email: 'demo@test.example.com',
    password: 'E2eDemoPass123!',
};

export const SUPPORTED_LANGUAGES = ['en', 'it', 'fr', 'es'] as const;
export type Language = (typeof SUPPORTED_LANGUAGES)[number];
