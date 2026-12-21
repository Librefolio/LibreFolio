---
name: theme-designer
description: "Use this skill whenever LibreFolio work is organised into lanes, and when a topic needs design before code: the developer asks the coordinator for a designer session («progettista», Fable or Opus by task) on a topic; the designer designs it with the developer in its own journal folder, may question the coordinator, and when the project is ready sends READY with the lots; the coordinator runs the lanes; the designer stays on as consultant, and what it cannot answer goes to the developer. Also holds the split between mechanical and design tasks, the lane policy (as many lanes as possible, conflicts resolved at merge, the heavy lock batched into trains), what waves are for, and the closing check where the consultant verifies the whole topic and the developer decides on each omission."
---


# Designer → coordinator → lanes

> Developer decision, 14/12/2026: the way release 1.4 was built (from 12/11/2026) is the standing way of working.

## Two kinds of task

- **Mechanical task**: the goal and the files are already clear, nothing is left to decide. Examples: split a file
  without changing behaviour, fix a defect whose cause is known, finish a migration whose rule is written. It needs no
  designer. The coordinator writes the lot, or has it written, and starts the lane.
- **Design task**: something is still to be decided about behaviour, data, numbers or the user's screens. It follows the
  flow below, with a designer.

When in doubt, it is a design task. A mechanical task that turns out to hide a decision goes back to a designer.

## Roles

| Role | Who | Does | Never |
|---|---|---|---|
| **Developer** | the human | chooses the topics, decides product, scope, numbers shown, stored data, wording; approves each design; answers the questions that reach him | — |
| **Designer** («progettista») | one session per design topic, created by the coordinator | designs the topic with the developer, writes the plan and its lots in its own folder, sends READY, then answers questions as consultant | writes code, starts sessions, touches worktrees, commits |
| **Coordinator** | agent `release-coordinator` | creates the designer, answers its questions on the state of the code and of the other lanes, turns lots into lanes, owns file ownership, local Git, trains and merges, relays questions | decides product behaviour alone |
| **Lane** | agent `coordinated-workstream`, a nested session in its own worktree | implements its lots one at a time, delivers light checkpoints | asks the developer directly, commits, merges |

```mermaid
sequenceDiagram
    participant Dev as Developer
    participant Coo as Coordinator
    participant Des as Designer
    participant L as Lanes
    Dev->>Coo: create a designer on topic X (with context)
    Coo->>Des: brief: topic, context, folder NN_name
    Des->>Dev: study, then real choices with numbers
    Des->>Coo: questions on code, other lanes, decisions
    Dev->>Des: decisions, design approved
    Des->>Coo: READY (plan path, lots)
    Coo->>L: one nested worktree session per lane
    L->>Coo: question the plan does not answer
    Coo->>Des: question
    Des-->>Coo: answer (written in the plan)
    Des->>Dev: only what the design cannot decide
    L->>Coo: CHECKPOINT READY (light)
    Coo->>Coo: commit, next train, merge
    Coo->>Des: all lanes OK, tests green: final check
    Des->>Dev: omissions found: now, later or leave?
    Des->>Coo: plan updated, closing note
```

## 1. Starting a designer

- **The developer asks the coordinator** to create a designer on a topic, and adds what he knows: the goal, examples,
  links, earlier decisions.
- **The coordinator creates the designer session.** Its brief holds the developer's words and context, the relevant
  journal and backlog entries, and the folder name. It also says which model to use.
- **Model by task.** Fable for open design: the shape of a subsystem, user experience, imagination. Opus for precise
  work: financial maths, security, delicate contracts, re-anchoring an existing plan on code that moved.
- **Its own folder.** Each designer writes in one folder inside the active phase of the journal:
  `<journal>/Release_N/Phase_X.Y/NN_<topic_name>/`. `NN` is the next free topic number, which the coordinator gives in
  the brief. The active phase is the one named in the journal's `README.md` and in `CLAUDE.md`, and it changes from
  release to release. The plans and the working notes (`notes/`) live there. The folder is the topic's memory: the
  coordinator and the lanes read the plans there, and a new session picks the work up from it (skill `plan-archive`
  for the layout and the archive).
- **A topic from `TODO_FUTURI.md`.** If the topic comes from `TODO_FUTURI.md`, its section moves into the designer's
  folder (copy it into the first plan or a note) and is removed from `TODO_FUTURI.md`: from then on the plan is the one
  place it lives.

## 2. Design: the designer with the developer

- **The designer talks with the developer directly.** It may question the coordinator at any time: the state of the
  code, what other lanes are touching, earlier decisions.
- **Study first, lots last.** Start from the shape of the subsystem: the kinds of information, how they cluster, which
  existing machinery to extend, how it grows later. Then the questions about form. Only then scope and lots. Park
  purely technical objections (caches, optimisations) for the plan unless they change the flow or what the user sees.
- **No obvious questions.** When a domain principle or an earlier decision of the developer already answers a point,
  write it as a decision he can veto. Real choices come with measured numbers, an example, and the code that would
  break.
- **Every code explained once.** A plan or a message to the developer explains each id or short name (a lot, a
  decision, a library, a tool) the first time it appears, in plain words.
- **UI changes start from today's screens**: an HTML mockup at three widths, made of the app's own pieces (colour
  roles, our components, lucide icons, ECharts for charts), the smallest change that does the job: skill
  `design-system`, «Mockups».
- **Read before designing**: `wiki-search` for the domain, the journal's phase files, the code in read-only.

## 3. READY: the lots the designer hands over

The plan is `NN_<topic_name>/plan-phase<X.Y><Topic>.prompt.md`. Each lot states:

- an id with the topic's code, the goal and the definition of done;
- **the files it touches**, production and tests: the coordinator builds the ownership map from this list;
- its dependencies: other lots, other topics, the release's single migration file;
- the model of the lane: Opus for financial maths, security and delicate contracts, Sonnet for ordinary work, Haiku
  for mechanical work;
- the size in lane-days, the red tests to write first, the E2E and gallery sections the train must run;
- the decisions already taken (with date and who), and each open point with the designer's proposal.

The plan is anchored to the code at the handoff commit; if the code moved, the designer re-anchors file and line
references first. Once the developer has approved the design, the designer sends the coordinator «READY» with the plan
path.

**An approved READY is the go for its lanes** (developer decision, 16/12/2026). The coordinator starts the lanes it
lists without asking the developer again, and cites the READY (designer, date, plan path, lot) in each lane's brief;
for the lane that citation is the developer's authorization (agents `release-coordinator` and
`coordinated-workstream`). A lot the developer has not approved, or one that changed after his approval, waits for
his go.

## 4. Development: the coordinator and the lanes

- **As many lanes as possible** (developer, 14/12/2026). There is no cap on the number of lanes.
- **Fewer conflicts by design, not by waiting.**
  - Each file has one owner lane at a time.
  - Lots are ordered so that a file's restructuring lands before the features that edit it.
  - A conflict that happens anyway is resolved at merge time: the coordinator opens the merge, the lane that owns the
    files resolves them, the coordinator commits (`release-coordinator`, «Baseline update protocol»).
- **A lane starts when its lots are ready and its files are free.**
- **The heavy lock is batched, not queued per lot.**
  - Lanes deliver light checkpoints.
  - While the lock is busy, the coordinator merges everything that arrives into the next train.
  - When the lock frees, one run covers the whole train; what arrives meanwhile rides the train after.
  - Details: `release-coordinator`, «One machine, many sessions».
- Session creation, lanes, ports, Git and checkpoints: agents `release-coordinator` and `coordinated-workstream`.

### What waves are for

Waves keep lanes from stepping on each other; they are not gates.
- A task started in one wave may run on into the next ones.
- A new lane may start while others are still open, provided the areas it touches are stable. That is the case when
  the lanes on them are polishing and debugging, not reshaping.
- When the code is about to receive many parallel features, a first wave of consolidation pays off. Its job is to
  split oversized files, remove duplicates and finish the migrations left behind, so that the feature lanes start on
  clean ground. The developer decides when to open one.

## 5. The designer as consultant

- From READY on, the designer starts no sessions, writes no code, and does not touch worktrees. It writes in its folder
  when a question changes the plan, and elsewhere in the journal only when the coordinator asks.
- **Model downgrade.** A designer running on Fable may move to Opus once the plan is detailed enough that the
  remaining questions are about applying it. If the developer has not already said so, the coordinator asks him when
  that moment comes.
- **Questions climb one step at a time: lane → coordinator → designer → developer.**
  - The coordinator answers what the plan or the coordination rules already decide.
  - The designer answers what its design decides, and writes the answer in the plan (decision, date).
  - Product behaviour, numbers shown, stored data, user wording and scope go to the developer, with the designer's
    proposal and numbers. Nothing in this list is decided by the coordinator or the lane alone.
- A case the plan does not cover becomes a plan addendum, written by the designer and relayed by the coordinator.

## 6. Closing a topic: the consultant checks the whole

A topic is not closed when its last lane says OK. It closes after a final check by its consultant:

1. **When**: every lane of the topic has delivered, and the coordinator sees no problem, tests included (the train that
   carried the last lots is green).
2. **The coordinator goes back to the consultant** and asks it to:
   - verify against the code that every lot and every point of the plan was really done, not only marked done;
   - update the plan files: each step ✅ with its date, the implementation notes, the detours;
   - mark what was forgotten or left half done, item by item.
3. **For each omission found, big or small, the developer decides case by case.** The options are:
   - fix it now, before closing;
   - fix it right after, as a new lot or in the next release;
   - leave it, written down as accepted.

   A truly trivial omission (a missing translation key, a stale comment) is fixed at once without asking; the consultant
   lists it in the closing note.
4. **The consultant writes a short closing note** in its folder: what was delivered, what was left and why, where each
   residue went (the next release's starting list or the future backlog). Then the topic folder is ready for the
   archive (skill `plan-archive`). Any `TODO_FUTURI.md` item the topic realised is removed there too.
