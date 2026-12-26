---
title: "Heavy tests run once per train, light ones per lot"
category: concept
tags: [method, testing, release-trains, parallelism, agents, lanes, release-1.5]
related:
  - concepts/runtime-lanes
  - concepts/run-cache-and-campaign-semantics
  - decisions/agent-rules-have-one-home
  - problems/git-merge-stash-failed-on-locked-index
  - sources/release-1-5-demo-tools-method
---

# Concept: heavy tests batched into trains

## Definition

Many lots are written in parallel, each in its own lane ([[concepts/runtime-lanes]]). Separate ports and data folders
make their runs independent, but not their memory: browsers, builds and type checks started together exhaust one
machine, and the red that follows looks like a flaky test. So:

- a **lot** runs only the light tests of what it touches, and is delivered as a checkpoint;
- a **train** merges the lots that are ready and runs the heavy tests once for all of them;
- the heavy runs take turns behind **one lock**. While a train runs, what arrives waits for the next one: the lock is
  taken per train, not queued per lot.

## Consequences

- A lot's green says little about the whole. The train is the first place where all the gates of the frontend, the
  type check of the browser tests and the full build meet.
- Every new test file is registered in the runner in the same lot, or the train does not run it.
- After a red in a train, compare the merged tree with the lot's before suspecting a race
  ([[problems/core-ignorecase-hides-a-test-file]]).

## Where it applies

Any release built by several lanes. A single change made alone runs the suites it touches, and needs none of this.

## Source files

| Role | Path |
|------|------|
| The coordinator's rules on trains and the lock | `.claude/agents/release-coordinator.md` |
| What a lane delivers | `.claude/agents/coordinated-workstream.md` |
| Lots, lanes, waves | `.claude/skills/theme-designer/SKILL.md` |
| One lane's port and data folder | `scripts/cli_base.py` |
| Registration of the tests | `scripts/test_runner/_registry.py` |
