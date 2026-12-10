# 👥 Front-User Tests

Frontend tests for multi-user isolation, broker sharing, account deletion and the user stores.

## 🔍 What's Tested

These Playwright and Vitest tests cover multi-user collaboration features:

| Test Suite | Description |
|------------|-------------|
| **Multi-User** (`multi-user`) | Data isolation between users, visibility rules; runs serially, its tests sharing two browser contexts |
| **User Store Unit Tests** (`user-unit`) | Vitest units for `auth` and `clientSession` stores |
| **Broker Sharing** (`broker-sharing`) | BrokerSharingModal, ownership chart, RBAC roles (Owner, Editor, Viewer), share percentage |
| **Account Deletion** (`account-deletion`) | Settings → Profile deletion: the last-owner rule on a shared and a co-owned broker |

## 🚀 Running

```bash
# Run all front-user tests
./dev.py test front-user all

# List the units (actions), each with its description
./dev.py test front-user --help

# List the Playwright tests of every unit, without running them (Vitest files are not listed)
./dev.py test front-user all --list

# Run a single action (multi-user, user-unit, broker-sharing, account-deletion)
./dev.py test front-user broker-sharing

# Run with visible browser
./dev.py test front-user all --headed
```

## 📂 Test Location

```text
frontend/e2e/brokers/
├── multi-user.spec.ts        # Multi-user isolation
├── broker-sharing.spec.ts    # Broker sharing & RBAC
└── account-deletion.spec.ts  # Account deletion, last-owner rule

frontend/src/lib/stores/app/
├── auth.test.ts              # Vitest unit (user-unit)
└── clientSession.test.ts     # Vitest unit (user-unit)
```
