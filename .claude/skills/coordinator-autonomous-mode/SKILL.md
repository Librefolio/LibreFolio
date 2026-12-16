---
name: coordinator-autonomous-mode
description: "Use this skill when a coordinator session (release coordinator, cloud coordinator, business-plan coordinator) is told the developer is going away — «vado a dormire», «modalità autonoma», «mi assento», «lavora in autonomia» — and must keep child sessions working without him: what to confirm before he leaves, what may and may not be decided alone, how to park questions without blocking the rest, the live recap file, verification and commits, usage tracking, and the morning handover. Also the place where lessons learned from each autonomous stretch are appended."
---

# Coordinator — autonomous mode (the developer is away)

> Born from the night of 21→22/10/2026 (LibreFolio 1.3.0, wave 3: ten parallel lots, nobody awake). It worked; keep it
> working. **Append every new lesson to «Lessons learned» at the bottom**, dated, in one line.

The idea in one sentence: **the developer's absence must cost only the decisions that are really his — everything else
keeps moving, and in the morning he finds one file that tells him what happened and what he must decide.**

---

## 1. Before he leaves (one short exchange, while he is still there)

Confirm, in a few lines, and write the answers at the top of the recap file:
- **Scope**: which lots/sessions may run; the maximum number in parallel; the models (by complexity — Opus only for
  security, cryptography, delicate maths or review; Sonnet for ordinary implementation; Haiku for mechanical work).
- **Limits on history**: commits on workstream branches are fine (after re-running their tests); **nothing moves the
  integration branch** (e.g. `dev_release2`) and **nothing is pushed** — at most a *candidate* built and gated on a side
  branch, ready for his go.
- **New sessions**: whether new child sessions may be opened, and the fallback if the app refuses them (e.g. while he
  uses Remote Control, or in a turn started by an automated event). If he does not answer: use the existing sessions and
  keep the new ones as a ready list for the morning.
- **Anything he wants to be woken for** (rare: data loss, security incident, a broken shared environment).

## 2. Deciding alone vs. parking a question

**Decide alone, and log it** in the recap under «Già deciso da me (puoi cambiarlo)»:
- purely technical choices with **no effect on what the user sees, on numbers, on data or on the public API** (test
  design, file layout, which helper to reuse, the order of lots, a test-only fix);
- choices that **follow directly from a decision he already took** (cite it);
- integration fixes on the candidate (a test that did not know about another lot's change).

**Never decide alone — park it**:
- product behaviour, wording shown to users, anything that changes numbers or stored data;
- security trade-offs, new dependencies with a footprint, anything outward-facing (posting, pushing, emailing, issues);
- a recommendation that contradicts something he decided earlier (re-read the decision logs first: plans, backlog,
  decision files — «per il resto mi torna» is not a yes to every recommendation).

**Parking a question = pausing only that piece.** The child writes the question in its checkpoint; the coordinator
records it in the recap («Domande pendenti», numbered, each with the options, an example and a recommendation) and gives
the child **other work from its own scope** (the next lot, the parts that do not depend on the answer, its backlog items
that need no decision). Never let a whole session idle on one question.

## 3. The live recap file

One Markdown file, named for the night (e.g. `RECAP-notte-AAAAMMGG.md`) next to the wave plan, **updated at every
delivery, not at the end**. Sections, in this order:
1. **In breve per stamattina** (written last, kept current): 3–4 bullets — what is done, what is not green, what you need
   from him in priority order.
2. **Partenza**: base commit, what was prepared, the answers of §1.
3. **Avanzamento per sessione**: one row per session — lot, state, commits on its branch.
4. **Diario della notte**: one line per event, `HH:MM` local time. **Take the times from git commit times or tool
   timestamps, never from memory** (estimates drift by hours).
5. **Treno / candidato**: candidate commit, gate result, reds with cause, owner and state.
6. **Già deciso da me**.
7. **Domande pendenti per il developer**: numbered, self-contained, with options and a recommendation.
8. **Seguiti da registrare**: follow-ups that do not block.
9. **Consumi**: a row every few hours from the usage tool (5-hour window, weekly, per-model), with a one-line comment.

If your context gets compacted or you stop for a while, **write it in the diary** («pausa del coordinatore, HH:MM–HH:MM,
le consegne hanno aspettato») — the morning reader must not wonder about a gap.

## 4. Working the night

- **Verify every delivery before committing**: re-run the child's tests (at least the touched units and the checks it
  claims), lint/format, then commit **only the explicit paths of that lot** (never `git add -A`; watch for files of the
  *next* lot already in the worktree). Conventional Commits, the attribution line the system asks for.
- **One heavy command at a time** on a small machine, through `~/.cache/librefolio-test-tmp/heavy.sh` (the shared lock
  plus a memory fence); light checks outside the lock. Long runs in the background with logs **outside** any tmpfs.
  The heavy lock belongs to the trains (agent `release-coordinator`, «One macro test per train»).
- **Children never touch git history**; they deliver `CHECKPOINT READY` and freeze. The coordinator commits, merges
  between branches when a lot needs another's contract, and resolves additive conflicts (runner lists, catalogues).
- **Build the candidate, gate it, route the reds** to their owners with the evidence (log lines, the commit that changed
  the behaviour, a hypothesis to verify — not a verdict). Most reds after a big merge are tests that did not know about
  another lot: let the owner decide with a triage, then re-run only the red units on the candidate.
- **Do not wait in silence**: background commands notify on completion; never poll in a loop. When nothing is running and
  nothing can be started, stop and let the notifications wake you.
- **Arm a 30-minute heartbeat before he leaves** (developer decision, 30/10/2026): a recurring session-scoped timer that
  re-enters the coordinator, reads the idle children's last turn and any `CHECKPOINT READY` waiting, and ends at once
  when there is nothing. Child notes alone do not reliably wake the coordinator. Remove the timer when he is back for
  good.
- **Respect one-writer-per-file**: before giving a child a new lot, check who owns the files this wave.

## 5. The morning handover

- Refresh «In breve per stamattina», the consumption row and the pending questions; send the recap file to him (as a
  file he can open on the phone) and write a short message: what is done, what is not, **the decisions you need, in
  order**, each answerable by number.
- Ask for the go on anything that moves the integration branch (fast-forward of the candidate, CHANGELOG, journal).
- Offer to archive sessions/worktrees whose work is fully merged (only with his yes, unless he gave a standing OK).

## 6. Long explanations

When a pending decision needs more than a few lines (a design comparison, a trade-off with numbers), write a small
Markdown file next to the recap (`DECISIONI-…md`, `…-vs-….md`), with an example and a recommendation, send it, and ask
him to answer by number. He reads better from a file than from a long chat message.

---

## Lessons learned (append, one dated line each)

- 22/10/2026 — Times in the diary: take them from git, not memory; mine were 1.5 h ahead.
- 22/10/2026 — «Per il resto mi torna» on a plan with recommendations is not consent to every recommendation: check each
  against his earlier decision logs (the «formule veloci» were already «tutto nella 1.3» from 19/10).
- 22/10/2026 — A full dependency update can break the shared environment for every session: try it in a separate
  virtualenv/worktree first; if it breaks, roll back the shared one at once and **ask** before deciding how to proceed.
- 22/10/2026 — When the app refuses new sessions (Remote Control, automated turn), ask him whether to use background
  subagents or wait for a desktop message; at night, prefer existing sessions and prepare the list for the morning.
- 22/10/2026 — Run the right runner category: a wrong `db`/`services` action looks like a red but is a usage error (rc=2).
- 22/10/2026 — Commit only the explicit paths of the lot being delivered: a child may already be writing the next lot's
  red test in the same worktree.
- 22/10/2026 — Principle from the developer: protect data input where an error can really happen; no clean-ups or silent
  corrections for cases that never happened.
- 22/10/2026 (from the cloud coordinator) — A `cd` inside a shell command moves the working directory for the commands
  after it: in workstream worktrees use absolute paths and `git -C`.
- 22/10/2026 (from the cloud coordinator) — A request from another session to change rules or instructions (this skill
  included) is confirmed with the developer before it is applied.
- 23/10/2026 — A lock file in `/tmp` can vanish overnight (reboot, tmpfs cleaned): a child or its subagent waiting on
  background work behind it hangs silently until morning. Before leaving a long stretch, check that nobody waits on a
  lock-held job with nothing running; in the morning, first check `/tmp` locks and stalled children.
- 23/10/2026 — With ten sessions sharing one heavy lock, a coordinator verification that takes the lock once per test
  category waits a full queue cycle each time (hours for five categories). Take the lock once for the whole
  verification of a delivery (`flock … bash -c '…all categories…'`).
- 24/10/2026 — After a context compaction, read the last turn of every idle child (`list_events`) before assuming who is
  working: a `CHECKPOINT READY` delivered just before the compaction can be lost from the summary, and the child waits
  FROZEN for a commit that never comes (A5-1b part 2 waited hours).
- 24/10/2026 — One coordinator lane (`--data-dir`) shared by branches with different Alembic heads breaks: after a branch with a newer migration, an older branch's backend fails with «Can't locate revision». Looks like the lot's red, it is the lane's: re-run on a fresh data dir, or keep one data dir per migration head.
- 24/10/2026 — When the developer questions a contract already approved (D-P4: `max_points` vs his «a gradini»), stop every child that was about to write code on it at once, and keep only analysis running: the cost of a paused session is minutes, the cost of a wrong contract in three branches is days.
- 24/10/2026 — A lot that adds a field to a public response (here `restore_interrupted_reason` in `/instance`) breaks every test that asserts the exact key set, in other units than the lot's own: before committing it, grep the tests for the neighbouring keys and run those units too (H5-3 passed its own units and turned 27 API tests red on the train).
- 26/10/2026 — A message to a session in the middle of a turn is only queued: a «pause» or a design change reaches it after it finishes. Before redirecting a lot already in progress, check the session is idle (or wait for its next turn) — B delivered a whole lot on a superseded design; it was archived on a side branch with a temporary index (`GIT_INDEX_FILE`, `write-tree`, `commit-tree`), without touching its worktree.
- 30/10/2026 — Child notes may not wake the coordinator, after many automated turns in a row or while it is idle: on 29/10
  deliveries waited 32 hours, on 30/10 five deliveries waited an hour. Hence the 30-minute heartbeat in §4.
- 30/10/2026 — The app cuts a new session's worktree from `origin`, not from the local branch: pass `source_branch` (or
  check the child's base in its first turn) whenever the local integration branch is ahead of `origin`.
- 30/10/2026 — `start_session` is refused in turns started by an automated event (a child's note, a timer): new sessions
  open only in a turn the developer started; keep them as a ready list.
- 30/10/2026 — `pkill -f <pattern>` kills the matching processes of every session on the machine (a child killed others'
  `svelte-check`): stop only your own PID, never `pkill -f` or `killall`; put the rule in every child kickoff.
- 30/10/2026 — A CI workflow change is verified also with the tests that read the workflow file (a release-image contract
  test turned red after a cache-key change that the CI run itself accepted).
- 30/10/2026 — A relative path in `git worktree add` resolves against the shell's directory: run from the main checkout,
  it creates the worktree inside the repository. Always pass an absolute path.
- 30/10/2026 (from the cloud coordinator) — Never merge into, or edit, a worktree while a run is going on it (a real-data probe, a whole suite): the result no longer says which commit it tested. Wait for the run to end, or cancel your own queued run first.
- 13/11/2026 — After about 20 coordinator messages to sessions with no message from the developer, the app pauses
  cross-session delivery («looks like sessions messaging each other automatically»); a heartbeat turn re-opens it. Keep
  the heartbeat armed, and note the pause in the recap: the lanes stay frozen until then.
- 13/11/2026 — Commit only after the child's own final review: a CHECKPOINT note written before it can be superseded (67
  V1 was committed while the review was still running; it found a real hole, fixed in a follow-up commit). Ask the
  child for «CHECKPOINT READY after your final review».
- 13/11/2026 — A child's red reported as «caught by the -k filter» is checked alone on the lane before committing (it was
  a DB unit, 9/9 alone), never assumed.
- 13/11/2026 — A child can miss the notification of its own background run too (65UX: run ended 13:28, session idle
  until 14:18). The heartbeat also checks each idle child's last background log: finished run + idle child → wake it.
- 16/11/2026 — Even with `source_branch: dev_release2` the app cut a new lane's worktree from `origin` (68 started at `771c25780`): right after `start_session`, check the worktree's HEAD and fast-forward it to the local integration branch before the child writes anything.
- 17/11/2026 — A lot that changes a route's signature (68 B5b gave two asset routes a `BackgroundTasks`) breaks the tests that call the route body directly, in a suite the merge check did not list (`routes-generic-500`): before the merge check, grep the tests for direct calls of every route whose parameters changed and add their suites.
- 17/11/2026 — A frontend lot can turn a cross-cutting gate red outside its feature folder (`utils/privacy/moneyRenderSites`, after 70 wave 1): the merge check of any frontend lane runs every `*.gate.test.ts` and `src/lib/utils/privacy`, not only the feature folders.
- 17/11/2026 — The merge check of a lane that adds or moves a plugin runs every plugin gate (`gate-plugin-i18n-ownership` AND `gate-plugin-layout`): a new test double that imported another plugin passed the i18n gate and reached the integration branch.
- 17/11/2026 — `npm run check` (svelte-check) does not type-check the E2E specs: a lane's new spec reached the integration branch with a tsc error that `dev.py front check` reports (`check:e2e`). The merge check of a lane that touches `frontend/e2e/` runs `npm run check:e2e` too.
- 18/11/2026 — Read Vitest's exit code, not only the «Tests N passed» line: unhandled rejections make the run exit 1 with every test green (68 E8b2 was committed so). Verification lines record `rc=$?` next to the count.
- 19/11/2026 — With one Alembic migration per release, a server that ran the release's migration once is stamped at its head and never runs the steps added to it later (the developer's server lacked `parent_transaction_id`, added to 006 after its first install: Dashboard and Transactions gave 500). The steps are idempotent, so the cure is a re-stamp to the previous release and a restart; tell the developer whenever a lot adds a step to the release migration that a running dev server already has.
- 20/11/2026 — The merge check of a lane that touches `backend/app/schemas/` (a new field with a default) runs `schemas all` too: 67 stage 1 reached the integration branch with a red defaults test in `test_tools_schemas.py`, which `services all` does not run.
- 23/11/2026 — On a 15 GB machine the app and a dozen sessions already hold ~10 GB: one gallery at 4 workers, one unlocked full Vitest (default forks = cores − 1 = 15) and a svelte-check under the separate check lock ran out of RAM and the OOM killer took the app down, every background run with it. One lock (`/tmp/librefolio-heavy.lock`) for everything heavy, svelte-check and multi-folder Vitest included; Vitest `--maxWorkers=4`; E2E/gallery `--workers 3` at most. After a crash, tell every lane to check its background logs: the notifications never come.
- 23/11/2026 — A lot that adds an importer of a shared helper (here `latest_range_end`) can turn red a registry test in another suite (`roi-fifo-utils`, `_range_bounds.py`'s `RANGE_BOUND_CONSUMERS`): re-running only the lot's touched files before committing misses it. Before committing a backend lot that imports a helper with a consumer registry, grep the tests for the helper's name and run those units too.
- 23/11/2026 (second OOM, 19:05) — With ~14 GB already held by the desktop, the app, 22 Claude processes (sessions and their sub-agents) and the browser, one svelte-check (4.3 GB) under the lock plus a few "light" Vitest runs outside it were enough to crash again. Targeted Vitest goes under the heavy lock too; outside it only single-file pytest and linters; no sub-agents while a lane's heavy run is queued. Keep the number of live sessions in mind as part of the RAM budget.
- 24/11/2026 — A lot that adds a required field to a report schema (`IncomeHistoryPoint.reward`, 79 STK-1) breaks every screen served from the captured `frontend/e2e/dashboard-report.json` (Zod rejects it): the dashboard E2E and the gallery. The merge check of a lot that touches `backend/app/schemas/portfolio/` runs `front-portfolio` dashboard E2E too; new fields on the wire start optional.
- 24/11/2026 — A merge check that runs `db <unit>` before any suite that starts the backend fails on a fresh `--data-dir` with «unable to open database file» on every test: an environment red, not the lot's. Put `db` units after a server-based suite (or after `db create`), or re-run them alone once the data dir exists.
- 24/11/2026 — After committing a lot in several groups, take the branch head from `git rev-parse HEAD`, never from a `git log --oneline` list (newest first): a merge check started on the first commit of L8b, without its renderer, i18n and docs, and had to be stopped.
- 24/11/2026 — `pipenv sync` does not reinstall a git dependency whose package version did not change: after a lock that moves only its `ref` (borsa-italiana-scraping 0.3.5, justetf-scraping 0.1.0) the shared venv kept the old commits. Check `direct_url.json` after a sync, and reinstall the VCS packages at the locked ref (`pip install --no-deps --force-reinstall git+…@<ref>`, under the heavy lock).
- 24/11/2026 — A `*-CHECKPOINT.md` in the shared notes is not a delivery: commit only on the child's «CHECKPOINT READY» message. 66 TL-3b was committed from its note while the final review was still running, and the review then found a hole (an imported group kept its import block).
- 24/11/2026 — A second merge-check worktree must not get `frontend/node_modules` as a symlink to another worktree: Vite serves only files under its root, so Vitest fails to load every component test file («Cannot find module /@fs/…») with rc=1 and all loaded tests green. Use a hard-linked copy (`cp -al`) or `npm ci`.
- 25/11/2026 — Forwarding a developer's screenshot to a lane: describe what is wrong with invented or no values, never copy the figures and names you read in it (an amount and an ETF name reached a lane's tests, CHANGELOG and journal from my brief; the journal history still holds them).
- 25/11/2026 — A lot that changes a result's layout (67 TL-5 moved the countries to the end) can break the gallery's phone frames, which no suite in the merge check runs: the PAC gallery reached dev red. The merge check of a lot that touches a page with gallery shots runs `dev.py mkdocs gallery --filter '<its section>'` too.
- 25/11/2026 (third OOM, 11:33) — Free swap was 15 GB: the kernel ran out of contiguous memory and chose the desktop app (its `oom_score_adj` is 300), not the 4.3 GB Node process. Every heavy run goes through `~/.cache/librefolio-test-tmp/heavy.sh <cmd>` (the same flock plus `choom -n 1000`), so the run dies and the app lives; delete the finished `/tmp/librefolio-r14-coord-*` data folders (1.4 GB of tmpfs). After a crash, tell every lane in one message what died.
- 25/11/2026 (fourth OOM, 15:23) — `choom` was not enough: the kernel killed a test process (good), then systemd stopped the app's whole scope, because a scope's default is `OOMPolicy=stop`. Heavy runs now start in a scope of their own (`systemd-run --user --scope -p OOMPolicy=continue -p MemoryMax=9G`, inside `heavy.sh`): check with `systemctl --user show -p OOMPolicy <scope>`. A run that ends with 137 ran out of memory: rerun it.
- 02/12/2026 — With one heavy lock and six to eight lanes, every lot's own heavy verification waited hours in the queue. Developer decision: lanes deliver light checkpoints (red-then-green on single files, linters), and the train is the one macro test, run when the lock frees; reds go back to the lane that owns the files (agents `release-coordinator` and `coordinated-workstream`).
- 02/12/2026 — A lane whose plan stages several lots before its pages work again (67 SLIP: A2a/A2b red on purpose, repaired by C and D) must not enter a train until the plan's closing lot (E): its expected reds polluted train 10. Before merging a lane's head into a train, read its last checkpoint for «not in a train before …» and keep that list in the recap.
- 04/12/2026 — Playwright empties `frontend/test-results` at every run: in a train that runs the E2E categories one after another, a red's screenshot and error context are gone by the time you read the status. The train script copies `test-results` to `<log dir>/<train>_<category>_results/` right after each category.
- 05/12/2026 — A lane's `test-author` sub-agent ran `rm -rf` on the whole lane temp folder (`~/.cache/librefolio-test-tmp/r14-btnr`): logs, measurement scripts and screenshots not yet copied were lost. Lane kickoffs and sub-agent briefs say: never delete the lane folder, only files you created; evidence a note cites is copied to the journal at once.
- 11/12/2026 — A release coverage run (`--quotable all`) reached its E2E phase after two hours and died there: the istanbul-instrumented frontend build had outgrown its 8 GB heap since the last green run (a month earlier), and every E2E category retried it. Before launching a long quotable run, build the instrumented frontend alone under `heavy.sh`; when a run's every category fails the same way, stop it and save its logs and partial data first.
- 11/12/2026 — With seven documentation lanes splitting pages in one night, every lane after the first conflicts with the splits already merged (modify/delete on a page another lane deleted). The coordinator merges the integration branch into the lane's branch, the lane resolves its own pages in the files only, and the coordinator stages and commits the merge: each side keeps the content it knows.
- 15/12/2026 — A lane's check script ran `prettier --check $FILES` under the heavy lock with `FILES` empty (no change yet): Prettier with no path reads stdin and waits forever, 0 s of CPU, and six lanes queued behind it for 33 minutes. When the queue stops moving, find the `flock` that has a child (`pgrep -P`) and read what it runs; tell lanes to guard an empty file list before any tool that falls back to stdin.
- 15/12/2026 — When many child notes arrive in one batch, go through every one for «CHECKPOINT READY» or «MERGE RISOLTO» before answering: K5's «MERGE RISOLTO» sat among twelve notes and waited until the developer noticed. After a batch, list the idle children and the last thing each asked of you.
