---
name: cli-output
description: Use this skill whenever you write or change what a command prints or what the server logs — a new command or option, a confirmation, a refusal, a warning, a result, a log line, the last lines before a process stops. It holds how a message reads (the important fact first, one emoji, lists set apart, what to do after 👉, the command alone on its line), what never changes for machines (`--json`, codes, exit codes), and how a server log line differs from a command's output.
---

# Writing command output and log lines

A person reads a command's output in a hurry, often when something went wrong: they must find at once **what happened, what
it touches, what to type now**. A log line has another reader, a program first.

## Part 1. What a command prints

1. **The important fact comes first**, in one short sentence without a final stop: the outcome or the risk, never the
   reasoning. What explains it goes under it, indented by three spaces.
2. **One emoji opens a block.** These six say how it went, and only they do. A line that only names a thing may open with
   the thing's own (📦 an archive, 🔑 a key), one already in use. The sentence reads well without any of them.

   | | Means | | Means |
   |---|---|---|---|
   | ✅ | done | ℹ️ | good to know, nothing to fix |
   | ⚠️ | careful: a risk, or done only in part | ⏳ | waiting, or in progress |
   | ❌ | refused or failed | 👉 | what you do now |

   Two spaces after ⚠️ and ℹ️, one after the others: terminals draw those two narrower than they are.
3. **A blank line separates blocks**, and stands above and below a list. A result of one line needs none.
4. **A list has one item per line**, with the columns aligned. What the items share is written once above them: the folder,
   the time zone. After about ten items say how many are left, but show whole any list the person is asked to approve.
5. **What to do comes after 👉, last** (only a question may follow). One action per line, in order. Nothing to do, no 👉.
6. **A command to copy stands alone on its line**, whole and ready to paste: no full stop, no quotes around it, no `<name>`
   when the program knows the name.
7. **A refusal says what did not happen** («Nothing restored»), and a partial success says what is missing.
8. **Before something is lost**, say what, list it, say how to save it, then ask. The question is the last line. An empty
   answer is a no.
9. **Lines stay under about 110 characters.** A longer one holds two facts.
10. **Progress is not success.** «Building…» has no ✅ and no green. A long step says what it waits for.

### What stays as it is

- **Lines for machines**: `--json` prints one line on standard output, and what is meant for people goes to standard error.
  A better sentence never changes a field, a value or their order.
- **Exit codes and stable codes.** A code a script or a guide looks for stays in round brackets at the end of the first
  line: `(no_space)`. Rewording keeps it.
- **Colours only on a terminal**: none when the output goes to a file or a pipe, or when `NO_COLOR` is set. A colour never
  says something the words do not.
- **English only**, sentence case, no capitals for emphasis, no exclamation marks. Plain words before internal names.
- **No secrets**: a password or a key is never printed. A single-use link only by the command whose job is to make it.
- **No ASCII copy of the emoji.** An old terminal shows a box, and rule 2 keeps the sentence whole.

### Before and after

**1. A risk, with a question**

```text
⚠️  To make room for the safety backup, the next start may delete all these backups (2, 77.0 MB):
   2026-10-15 09:41:00 UTC   46.0 MB   /data/backups/librefolio-backup-20261015-094100-ui-8c1f2a90/archive.zip
   (and the other one, as long)
```

```text
⚠️  These 2 backups may be deleted (77.0 MB)
   Before it restores, LibreFolio makes a safety backup of the data of now: it may need their room.

   In /data/backups:
     • 2026-10-15 09:41 UTC   46.0 MB   librefolio-backup-20261015-094100-ui-8c1f2a90
     • 2026-10-08 22:00 UTC   31.0 MB   librefolio-backup-20261008-220000-cli-41d7be03

👉 Do you need any of them? Copy them elsewhere before you answer.

   Type "delete" to allow it, or press Enter to stop here:
```

**2. A refusal with a way out**: the command was inside the sentence.

```text
❌ A restore already waits for the next start: ./dev.py backup pending --cancel drops it (restore_already_pending)
```

```text
❌ Nothing restored: another restore already waits for the next start (restore_already_pending)

👉 To drop the one that waits:
      ./dev.py backup pending --cancel
```

**3. A success with several facts**

```text
✅ 'anna' is the owner of the instance, with the address of LIBREFOLIO_ADMIN_EMAIL; its password no longer works and its sessions ended
```

```text
✅ 'anna' now owns this instance
   Their old password no longer works, and their open sessions ended.
   A link to choose a new password went to the address in LIBREFOLIO_ADMIN_EMAIL.
```

## Part 2. What the server logs

A log line is **one structured event**, read by a program and searched later. The rules above do not apply to it.

- **The event is a short, constant sentence**: `"Safety backup made before a restore"`. Names, sizes and codes go in fields
  of their own, never in the sentence, so that one search finds every occurrence.
- **No emoji, no colour, no line breaks, no 👉.**
- **No personal data**: no address, no username, no file content, no link that opens something. An internal id is enough.
- **The level says who should care**: `info` a step of normal work, `warning` something a person may want to know, `error`
  something that did not work. A cause is written once, with its traceback, where it is caught.

**A plain block goes last only when all three are true**: the process is about to stop or cannot start, a person must act,
and the reason would be buried above (a traceback, the closing lines of the server). It follows Part 1 (fact, reason, command
alone on its line, page of the guide) between two rules of `=`, without emoji, on standard error, printed when the process
ends. It is **added** to the structured line, never in its place, and it says nothing that line or its error does not say.

## In LibreFolio

- Commands: `dev.py`, `scripts/backup_cli.py`, `scripts/user_cli.py`. The helpers `print_success`, `print_warning`,
  `print_error` and `print_info` (`scripts/cli_base.py`) add the emoji: never write it again in the message.
  `text_to_stderr` keeps standard output for the one JSON line.
- Log: `get_logger` of `backend/app/logging_config.py`; causes and levels in `.claude/rules/backend.md`, «Errors».
- The first plain block at the end is the failed database upgrade: `backend/app/utils/runtime/upgrade_report.py`.
- The guide quotes some lines word for word: after rewording, search `mkdocs_src/docs/` and the tests for the old sentence.
