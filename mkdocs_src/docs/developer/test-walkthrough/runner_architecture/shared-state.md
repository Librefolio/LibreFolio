# 🧹 Shared State: Whoever Commits, Cleans Up

This is a **rule for whoever writes the next test**, not an implementation note. It is the one rule of the runner
you can break without any tool telling you.

---

## 📏 The rule {: #shared-state-whoever-commits-cleans-up }

> **A test that commits to a shared surface must restore it, in its own teardown, without assuming a freshly
> populated database.**

The consolidated passes and the parallel pass run many units against one database, so **what one unit leaves
behind becomes the next one's input**. A spec that writes and walks away breaks a spec in a *different file*,
which is what makes this class of bug expensive.

"Shared surface" is almost everything: most tables have no owner (see
[the four classes](inventory.md#the-four-classes)). `Transaction` has no `user_id`, so a committed transaction is
visible to every later test.

Tests that only *read*, and fixtures that flush and roll back, already comply. **The only candidates are fixtures
and specs that deliberately call `commit()`**: few, and easy to find.

---

## 🐍 Backend

A module fixture that commits puts back what it wrote:

```python
@pytest_asyncio.fixture(scope="module")
async def fx_asset_ids():
    ...                       # writes and commits
    yield asset_id
    async with ... as session:   # and now puts it back
        await session.execute(delete(PriceHistory).where(...))
        await session.execute(delete(FxRate).where(...))
        await session.execute(delete(Asset).where(Asset.id == asset_id))
        await session.commit()
```

Without that teardown the committed FX rows collide with a later `session.add()` on the same `(date, base, quote)`
key, and the failure surfaces in another file.

---

## 🎭 Frontend (E2E)

An E2E test writes over HTTP, so there is no session to roll back. Use `trackTransactionWrites()` from
`frontend/e2e/fixtures/db-cleanup.ts`: it records the transactions this page's own commits created, and its
`cleanup()` deletes exactly those.

```ts
import {trackTransactionWrites, type TransactionWriteTracker} from '../fixtures/db-cleanup';

let txWrites: TransactionWriteTracker | undefined;

test.beforeEach(async ({page}) => {
    await login(page, TEST_USER);
    // After login (it reads through page.request, which needs the session cookie), before any commit.
    txWrites = await trackTransactionWrites(page);
    await goToTransactions(page);
});

test.afterEach(async () => {
    await txWrites?.cleanup();   // afterEach runs for a red test too
});
```

A row is the test's own only when two facts agree:

1. a committed `POST /transactions/commit` made by this page reported its id as created (a `create`, `split` or
   `promote` result) — this catches rows created **indirectly** too, such as the second half of a linked pair;
2. the id was not in the snapshot `trackTransactionWrites()` took when it started — so a split or a promote of
   fixture data never deletes the fixture row it came from.

`cleanup()` skips the ids already gone (deleting one half of a linked pair removes both) and throws when the
delete request fails.

!!! warning "Never delete whatever is new since a snapshot"

    "New" is not "mine". Under concurrent workers the rows a neighbour is still using are new too: a helper that
    deletes everything new removes them, or fails with a 500 on a row the neighbour already removed.

A test that commits rows nobody else should see can also work on an account of its own: `openOwnedAccount()` and
`openAccountWithPair()` in `frontend/e2e/fixtures/owned-pair.ts` register a disposable account, and
`cleanupOwnedAccount()` deletes its brokers (their transactions go with them) and then the account.

!!! example "Two correct specs, one broken contract"

    `tx-clone.spec.ts` clones "the first paired giver row on an editable broker" and commits it. That row is the
    `delete-safe` ETH transfer. `tx-delete.spec.ts` then deletes that pair and asserts nothing matching survives,
    and finds the clone. So `tx-clone` commits only onto a broker or an account of its own and deletes what it
    commits, and `tx-delete` deletes only rows it creates.

---

## 🧽 The transaction-hygiene fixture

On top of each test's own cleanup, the consolidated frontend pass restores the transaction table **between spec
files**. The fixture is `txHygiene` in `frontend/e2e/fixtures/playwright.ts`, next to the JS-coverage one.

1. When a new spec file starts, it photographs the transaction ids through a worker-scoped API context (one
   login per worker).
2. When the next file starts, `restore()` compares the ids with that baseline.
3. If no baseline id is missing, it deletes the difference. The last file of a worker is restored when the worker
   ends.

The damage it prevents is rarely a duplicate key. It is **row inflation**: `tx-tooltips` scans the first 20 rows
for an `access-test` transaction, `tx-split-promote` looks for a paired row on page one. Once earlier files have
added a hundred rows that sort ahead of the fixtures, neither finds what it needs, and the spec that gets blamed is
the one that only reads.

### 📄 Per file, not per test

State may accumulate inside a file: one test can build on the previous one. Wiping between tests would break those
chains. What sharing one invocation takes away is the reset *between* spec files, so that is the invariant the
fixture restores, and no more.

### 🔁 Both directions: inflation and deflation

A file that **destroys** mock rows cannot be repaired through the API: no call brings back a row with its original
id and its original half of a linked pair. With fewer rows, `tx-picker-pagination` would click two rows that are one
linked pair, and four of its tests would time out behind a modal that opened by itself.

So when a baseline id is missing, `restore()` repopulates (`populate_mock_data --force --with-reports`), checks the
global settings through `initGlobalSettings()` from `global-setup.ts`, and logs the worker's API context back in:
after a repopulate the users have new ids and the session cookie is stale.

!!! info "A repopulate costs time that belongs to a test"

    Playwright charges test-scoped fixture setup to the current test's timeout (30 s by default in
    `playwright.config.ts`). The fixture grants `testInfo.setTimeout(+25 s)` **only when a repopulate actually
    happened**: a blanket increase would hide the slowness those timeouts exist to catch.

### ⚙️ When it is active

The fixture runs only when `LF_TX_HYGIENE=1` **and** `E2E_WORKERS` is at most 1 (unset counts as 1). The
consolidated pass sets `LF_TX_HYGIENE=1` only when it runs Playwright with one worker; a spec run by hand keeps the
plain path.

Above one worker, tests from different files interleave against one database: "every id that appeared since this
file started" would include rows other workers are still using, and a repopulate would wipe the database under
them. So the fixture switches itself off, with a warning if `LF_TX_HYGIENE=1` was set anyway, and each test's own
cleanup is all that is left.

When the fixture's cleanup fails, it never turns the test red: inventing a red in the innocent spec that happened
to run first is worse than the defect being cured.

---

## 🔗 Related

- 🏗️ **[Test Runner Architecture](index.md)** — the overview
- 📦 **[Consolidated passes](consolidation.md)** — why specs share one database
- 🧭 **[Inventory and isolation classes](inventory.md)** — which units may run side by side
