---
title: "Source: static demo, test tools, documentation tool study and way of working in release 1.5"
category: source
source_type: plan
date_ingested: 2026-12-24
original_path: LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/32_staticDemo/plan-phase1.5StaticDemo.prompt.md
tags: [demo, testing, vitest, dependencies, docs, agents, method, release-1.5]
related:
  - decisions/static-demo-recorded-answers
  - decisions/docs-stay-on-material-not-zensical
  - decisions/agent-rules-have-one-home
  - concepts/heavy-tests-batched-into-trains
  - problems/lucide-barrel-slowed-every-vitest-file
  - problems/frontend-updates-that-change-timing
  - entities/test-runner
---

# Source: demo, tools and method in release 1.5

## Summary

Five small subjects read together: the plan of a public demo without a server, the analysis of the test tools, the small
lots (updated libraries, security leftovers), the study of a possible new documentation tool, and the audit of the
agents' skills.

## Key takeaways

- **The demo is the app**, answering from recorded files, and it never calculates.
- **A slow test suite had one cause**: an icon import that compiled the whole icon set for every file.
- **A minor update can move the clock** under tests that control it, with nothing red in the build or in the types.
- **A tool that ignores what it does not know, in silence, is worse than one that refuses it**: the new documentation tool
  would have published one language out of four, with a green build.
- **Two copies of a rule drift**, even with a check that compares them.

## Wiki pages updated

Created: [[decisions/static-demo-recorded-answers]], [[decisions/docs-stay-on-material-not-zensical]],
[[decisions/agent-rules-have-one-home]], [[concepts/heavy-tests-batched-into-trains]],
[[problems/lucide-barrel-slowed-every-vitest-file]], [[problems/frontend-updates-that-change-timing]]. Updated: [[entities/test-runner]], [[concepts/runtime-lanes]],
[[problems/core-ignorecase-hides-a-test-file]], [[decisions/docs-style-photo-of-today-short-pages]], and the pages that
cited the removed `.github` instructions.

## Source files

| Role | Path |
|------|------|
| Demo build | `frontend/scripts/demo/build.mjs` |
| Test tools analysis | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/26_testTools/analisi-TT.md` |
| Small lots | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/13_smallLots/plan-phase1.5SmallLots.prompt.md` |
| Documentation tool | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/09_zensical/REPORT-cosa-smette-e-alternative.md` |
| Skill audit | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.5/00_coordination/audit-skill-20261216` |
