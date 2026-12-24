---
title: "Tests that build the schema from the models prove a database no install has"
category: problem
status: resolved
date: 2026-12-15
tags: [tests, database, alembic, migrations, sqlmodel, schema-drift, release-1.5]
related:
  - concepts/single-migration-strategy
  - entities/db-models
  - sources/release15-portfolio-backend-2026-12
---

# Problem: two schemas, one of them only in the tests

## Symptoms

None: every test was green. About 150 test files build their database with `SQLModel.metadata.create_all`, while a real
install is created by the migrations. The only written trace was a comment in one test, which used the migrations because
the other way had no cascade.

## Root cause

The two descriptions of the schema are written by hand and nothing compared them. Measured on the whole schema:

- **foreign keys** that cascade in production and did nothing in the models (prices, events and provider links of an asset;
  accesses of a broker; settings of a user);
- **18 columns** with a server default in production and none in the models, so a raw `INSERT` without them failed in a test;
- **declared types** of a dozen columns, and a `CHECK` on the broker role missing from the models.

So a test could pass, or fail, for a reason no install has.

## Fix

**The migrations are the truth, and a model follows them.** The models were aligned (no migration was needed: only the
models were wrong) and `test_models_match_migrations.py` compares the two schemas table by table: columns, types, keys with
their `ON DELETE`, indexes, unique column sets, checks, server defaults. A new drift is a red test naming the table.

## Lessons

- When one fact has two hand-written descriptions, write the comparison, not a reminder.
- Names of `UNIQUE` constraints are left out on purpose: SQLite does not read back an inline `UNIQUE` like a table
  constraint. What is unique is compared instead.
- A column that only the models drop still exists in every install: the drop of `price_history.adjusted_close` is in the
  release's one migration.

Source: [[sources/release15-portfolio-backend-2026-12]].

## Source files

| Role | Path |
|------|------|
| The guard | `backend/test_scripts/test_db/test_models_match_migrations.py` |
| Its harness | `backend/test_scripts/test_db/alembic_harness.py` |
| Models | `backend/app/db/models/` |
| The release's migration | `backend/alembic/versions/007_release_1_5_0_schema.py` |
