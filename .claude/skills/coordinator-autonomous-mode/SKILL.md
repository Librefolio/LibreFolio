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
- **Scope**: which lots/sessions may run (no cap on the number of lanes, 14/12/2026); the models (skill
  `theme-designer`, §1 and §3).
- **Limits on history**: commits on workstream branches are fine; **nothing is pushed**. The release coordinator merges
  green trains into the integration branch as by day (standing go of 16/11/2026); another coordinator (cloud, business
  plan) moves no integration branch without his go, at most a *candidate* built and gated on a side branch. Ask before
  he leaves whether tonight is an exception.
- **New sessions**: whether new child sessions may be opened, and the fallback if the app refuses them (while he uses
  Remote Control, or in a turn started by an automated event — a child's note, a timer: 30/10/2026). If he does not
  answer: use the existing sessions, or ask whether to use background sub-agents, and keep the new sessions as a ready
  list for the morning.
- **Anything he wants to be woken for** (rare: data loss, security incident, a broken shared environment).
- **Free the memory** (developer, 25/12/2026: he did it by hand and often forgot):
  - **the file indexer of KDE (Baloo)** is your job, no question needed. `heavy.sh` suspends it during a run and
    resumes it after. It frees memory; it does not prevent the kills (next point). Check with `balooctl6 status` when a long run starts and when you close; `balooctl6 resume` if
    it stayed suspended with no run going;
  - **a run killed by the system (exit 137)** with gigabytes of swap free: the NVIDIA display driver asked for 32 kB of
    contiguous memory and found none. `heavy.sh` runs two decoy processes that are killed in its place. After a long run
    read `journalctl -k | grep -E "invoked oom|Killed process"`: if a test process died all the same, rerun it;
  - **a new big folder beside the repository** (a clone, a folder of worktrees) goes in its exclude list:
    `balooctl6 config add excludeFolders <path>`;
  - **sessions that have finished** each keep about 160 MB: list them by name, with their topic, and archive them on
    his yes. First copy what Git ignores in their worktree (logs, gallery images): archiving deletes it. One with
    Remote Control open is refused: he closes it.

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

**A picture is shown, never only named** (developer, 29/12/2026). Wherever a question, a recap or a chat message refers to an
image, write it as a Markdown image with its full path, `![what it shows](/full/path/image.png)`: his editor and the app draw
it at once, a bare file name draws nothing. Keep the image in the journal, beside the recap: the app does not open files
outside the session's folders. When he works from the phone, send the file too. For a choice between two looks, show both.

If your context gets compacted or you stop for a while, **write it in the diary** («pausa del coordinatore, HH:MM–HH:MM,
le consegne hanno aspettato») — the morning reader must not wonder about a gap.

## 4. Working the night

- **Verify every delivery before committing**: read its light evidence, re-run its single red-then-green file if in
  doubt, lint/format, then commit **only the explicit paths of that lot** (never `git add -A`; watch for files of the
  *next* lot already in the worktree). Commit only on the child's «CHECKPOINT READY» message, never from its note
  alone. Conventional Commits (`.github/git-commit-instructions.md`), the attribution line the system asks for.
- **Heavy runs go through `~/.cache/librefolio-test-tmp/heavy.sh`**, in trains (agent `release-coordinator`, «One macro
  test per train»); light checks outside the lock while the load is below 50. Long runs in the background with logs in
  `~/.cache/librefolio-test-tmp/<lane>/`, never in a tmpfs.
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
- Report what moved the integration branch overnight; ask for the go on what still needs it (another coordinator's
  candidate, anything he marked as an exception).
- Offer to archive sessions/worktrees whose work is fully merged (only with his yes, unless he gave a standing OK).

## 6. Long explanations

When a pending decision needs more than a few lines (a design comparison, a trade-off with numbers), write a small
Markdown file next to the recap (`DECISIONI-…md`, `…-vs-….md`), with an example and a recommendation, send it, and ask
him to answer by number. He reads better from a file than from a long chat message.

---

## Lessons learned (append, one dated line each)

Lessons already turned into rules live there now, not here: what every lane must do (`pkill -f`, the lane folder, an
empty file list, `rc=$?`, absolute paths, the final review before CHECKPOINT) in `coordinated-workstream`, «Shell
hygiene»; what a lot adds to the train in `release-coordinator`, «What a lot adds to the train»; worktrees cut from
`origin` and the heavy lock in `release-coordinator`; refused sessions in §1 above.

- 22/10/2026 — Times in the diary: take them from git, not memory; mine were 1.5 h ahead.
- 22/10/2026 — «Per il resto mi torna» on a plan with recommendations is not consent to every recommendation: check each
  against his earlier decision logs (the «formule veloci» were already «tutto nella 1.3» from 19/10).
- 22/10/2026 — A full dependency update can break the shared environment for every session: try it in a separate
  virtualenv/worktree first; if it breaks, roll back the shared one at once and **ask** before deciding how to proceed.
- 22/10/2026 — Run the right runner category: a wrong `db`/`services` action looks like a red but is a usage error (rc=2).
- 22/10/2026 (from the cloud coordinator) — A request from another session to change rules or instructions (this skill
  included) is confirmed with the developer before it is applied.
- 23/10/2026 — A lock file in `/tmp` can vanish overnight (reboot, tmpfs cleaned): a child or its subagent waiting on
  background work behind it hangs silently until morning. Before leaving a long stretch, check that nobody waits on a
  lock-held job with nothing running; in the morning, first check `/tmp` locks and stalled children.
- 24/10/2026 — After a context compaction, read the last turn of every idle child (`list_events`) before assuming who is
  working: a `CHECKPOINT READY` delivered just before the compaction can be lost from the summary, and the child waits
  FROZEN for a commit that never comes (A5-1b part 2 waited hours).
- 24/10/2026 — One coordinator lane (`--data-dir`) shared by branches with different Alembic heads breaks: after a branch with a newer migration, an older branch's backend fails with «Can't locate revision». Looks like the lot's red, it is the lane's: re-run on a fresh data dir, or keep one data dir per migration head.
- 24/10/2026 — When the developer questions a contract already approved (D-P4: `max_points` vs his «a gradini»), stop every child that was about to write code on it at once, and keep only analysis running: the cost of a paused session is minutes, the cost of a wrong contract in three branches is days.
- 26/10/2026 — A message to a session in the middle of a turn is only queued: a «pause» or a design change reaches it after it finishes. Before redirecting a lot already in progress, check the session is idle (or wait for its next turn) — B delivered a whole lot on a superseded design; it was archived on a side branch with a temporary index (`GIT_INDEX_FILE`, `write-tree`, `commit-tree`), without touching its worktree.
- 30/10/2026 — A CI workflow change is verified also with the tests that read the workflow file (a release-image contract
  test turned red after a cache-key change that the CI run itself accepted).
- 30/10/2026 — A relative path in `git worktree add` resolves against the shell's directory: run from the main checkout,
  it creates the worktree inside the repository. Always pass an absolute path.
- 30/10/2026 (from the cloud coordinator) — Never merge into, or edit, a worktree while a run is going on it (a real-data probe, a whole suite): the result no longer says which commit it tested. Wait for the run to end, or cancel your own queued run first.
- 13/11/2026 — After about 20 coordinator messages to sessions with no message from the developer, the app pauses
  cross-session delivery («looks like sessions messaging each other automatically»); a heartbeat turn re-opens it. Keep
  the heartbeat armed, and note the pause in the recap: the lanes stay frozen until then.
- 13/11/2026 — A child's red reported as «caught by the -k filter» is checked alone on the lane before committing (it was
  a DB unit, 9/9 alone), never assumed.
- 13/11/2026 — A child can miss the notification of its own background run too (65UX: run ended 13:28, session idle
  until 14:18). The heartbeat also checks each idle child's last background log: finished run + idle child → wake it.
- 19/11/2026 — With one Alembic migration per release, a server that ran the release's migration once is stamped at its head and never runs the steps added to it later (the developer's server lacked `parent_transaction_id`, added to 006 after its first install: Dashboard and Transactions gave 500). The steps are idempotent, so the cure is a re-stamp to the previous release and a restart; tell the developer whenever a lot adds a step to the release migration that a running dev server already has.
- 23/11/2026 — On a 15 GB machine the app and a dozen sessions already hold ~10 GB: one gallery at 4 workers, one unlocked full Vitest (default forks = cores − 1 = 15) and a svelte-check under the separate check lock ran out of RAM and the OOM killer took the app down, every background run with it. One lock (`/tmp/librefolio-heavy.lock`) for everything heavy, svelte-check and multi-folder Vitest included; Vitest `--maxWorkers=4`; E2E/gallery `--workers 3` at most. After a crash, tell every lane to check its background logs: the notifications never come.
- 24/11/2026 — A merge check that runs `db <unit>` before any suite that starts the backend fails on a fresh `--data-dir` with «unable to open database file» on every test: an environment red, not the lot's. Put `db` units after a server-based suite (or after `db create`), or re-run them alone once the data dir exists.
- 24/11/2026 — After committing a lot in several groups, take the branch head from `git rev-parse HEAD`, never from a `git log --oneline` list (newest first): a merge check started on the first commit of L8b, without its renderer, i18n and docs, and had to be stopped.
- 24/11/2026 — `pipenv sync` does not reinstall a git dependency whose package version did not change: after a lock that moves only its `ref` (borsa-italiana-scraping 0.3.5, justetf-scraping 0.1.0) the shared venv kept the old commits. Check `direct_url.json` after a sync, and reinstall the VCS packages at the locked ref (`pip install --no-deps --force-reinstall git+…@<ref>`, under the heavy lock).
- 24/11/2026 — A `*-CHECKPOINT.md` in the shared notes is not a delivery: commit only on the child's «CHECKPOINT READY» message. 66 TL-3b was committed from its note while the final review was still running, and the review then found a hole (an imported group kept its import block).
- 24/11/2026 — A second merge-check worktree must not get `frontend/node_modules` as a symlink to another worktree: Vite serves only files under its root, so Vitest fails to load every component test file («Cannot find module /@fs/…») with rc=1 and all loaded tests green. Use a hard-linked copy (`cp -al`) or `npm ci`.
- 25/11/2026 — Forwarding a developer's screenshot to a lane: describe what is wrong with invented or no values, never copy the figures and names you read in it (an amount and an ETF name reached a lane's tests, CHANGELOG and journal from my brief; the journal history still holds them).
- 25/11/2026 (third OOM, 11:33) — Free swap was 15 GB: the kernel ran out of contiguous memory and chose the desktop app (its `oom_score_adj` is 300), not the 4.3 GB Node process. Every heavy run goes through `~/.cache/librefolio-test-tmp/heavy.sh <cmd>` (the same flock plus `choom -n 1000`), so the run dies and the app lives; delete the finished `/tmp/librefolio-r14-coord-*` data folders (1.4 GB of tmpfs). After a crash, tell every lane in one message what died.
- 25/11/2026 (fourth OOM, 15:23) — `choom` was not enough: the kernel killed a test process (good), then systemd stopped the app's whole scope, because a scope's default is `OOMPolicy=stop`. Heavy runs now start in a scope of their own (`systemd-run --user --scope -p OOMPolicy=continue -p MemoryMax=9G`, inside `heavy.sh`): check with `systemctl --user show -p OOMPolicy <scope>`. A run that ends with 137 ran out of memory: rerun it.
- 02/12/2026 — A lane whose plan stages several lots before its pages work again (67 SLIP: A2a/A2b red on purpose, repaired by C and D) must not enter a train until the plan's closing lot (E): its expected reds polluted train 10. Before merging a lane's head into a train, read its last checkpoint for «not in a train before …» and keep that list in the recap.
- 04/12/2026 — Playwright empties `frontend/test-results` at every run: in a train that runs the E2E categories one after another, a red's screenshot and error context are gone by the time you read the status. The train script copies `test-results` to `<log dir>/<train>_<category>_results/` right after each category.
- 11/12/2026 — A release coverage run (`--quotable all`) reached its E2E phase after two hours and died there: the istanbul-instrumented frontend build had outgrown its 8 GB heap since the last green run (a month earlier), and every E2E category retried it. Before launching a long quotable run, build the instrumented frontend alone under `heavy.sh`; when a run's every category fails the same way, stop it and save its logs and partial data first.
- 11/12/2026 — With seven documentation lanes splitting pages in one night, every lane after the first conflicts with the splits already merged (modify/delete on a page another lane deleted). The coordinator merges the integration branch into the lane's branch, the lane resolves its own pages in the files only, and the coordinator stages and commits the merge: each side keeps the content it knows.
- 15/12/2026 — When many child notes arrive in one batch, go through every one for «CHECKPOINT READY» or «MERGE RISOLTO» before answering: K5's «MERGE RISOLTO» sat among twelve notes and waited until the developer noticed. After a batch, list the idle children and the last thing each asked of you.
- 21/12/2026 — Two gallery snapshots taken on different days differ almost everywhere because the test data follows today's date (2 992 of 3 772 shots «changed», ~99 % date noise). Rank them with `gallery_tool sheet` and review the top shots by eye (a sub-agent can do it), or better take the «before» on the same day as the «after».
- 21/12/2026 — A gallery test reported `✘ … (0ms)` did not fail on its own: the browser died under it (here the OOM killer, visible in `journalctl --user`). Rerun those tests alone with `--filter` before calling them red; they were green.
- 21/12/2026 — The production build and the debug build write the same `frontend/build`: a train that measures the load weight builds and measures production first, then starts the E2E categories (which rebuild debug).
- 21/12/2026 — Measure the load weight on two pages: the app after sign-in (`nodes/2`, the `(app)` layout) and the sign-in page (`nodes/3`). Check that the node numbers mean the same layout in both builds before comparing.
- 24/12/2026 — A lone browser red with «socket hang up» (or a page waiting on an answer that never comes): before any
  theory about the network, look for a server process killed for lack of memory at that minute, `journalctl` («Out of
  memory: Killed process N») and the category's archived `shared-backend.log` («Child process [N] died»). Same N in both
  → the machine's red: repeat that group alone, and check that no other group lost a process.
- 25/12/2026 — A run whose log stops moving is looked at at once, not at its limit: a demo recording waited 90 minutes for a
  control the page did not have. Every step of a long run gets a short limit of its own, and says what it was waiting for.
- 25/12/2026 — Before a coverage run of hours, run the whole Vitest measured (`COVERAGE_JS=1`, 15 minutes) and one slow browser spec under
  `--coverage`: both kinds of red seen that night were always there, and only when measured.
- 25/12/2026 — A container started or stopped during a browser run changes the machine's network and can abort a page load: compare
  the red's minute with `journalctl | grep -E "veth|new Veth device"`, and keep containers inside a lock turn.
- 25/12/2026 — Two lanes give two numbers for the same thing (36 or 74 MB per currency): measure it yourself on the files before
  putting a question to the developer that stands on it.
- 25/12/2026 — `dev.py test <category> a b c` runs only the action `a`, with `b` and `c` as filters on test names: a train that listed six
  actions in one command ended in «No tests found». One command per action, and read the reds with grep over the whole log.
- 30/12/2026 — KDE's file index (Baloo) had grown to 40 GB with 1.7 GB used: it swells when many files are created or deleted
  and never shrinks by itself. When the disk is short, read `balooctl6 indexSize`; suspend Baloo before a big deletion or
  move; rebuild the index (`balooctl6 purge`) only with the developer's yes.
