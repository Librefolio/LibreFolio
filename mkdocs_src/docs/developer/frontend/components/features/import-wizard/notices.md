# 🗣️ Notices and evidence tables

A BRIM plugin writes in the language of the bank's files. The wizard shows what the plugin found in the **user's
language**: it words each notice, each field todo and each evidence table by a stable **code**, and shows the plugin's
own text only when no key exists.

The resolvers are in `lib/features/transactions/resolveBrimNotice.ts`; `BrimNoticeList.svelte` and
`BrimEvidenceTable.svelte` draw the result.

---

## 🔑 Which key words what

| What | Key under `importWizard.` | Code from |
|---|---|---|
| A notice's message, a todo's message | `brimNotice.<code>` | `notice.code`, `todo.reason_code` |
| The comment of an evidence table | `brimEvidence.<code>` | the same code |
| The comment of one table among several, or of one variant | `brimEvidence.<comment_code>` | `evidence.comment_code` |
| The title of an evidence table | `evidenceTitles.<title_code>` | `evidence.title_code` |
| A column the plugin wrote | `evidenceColumns.<header_code>` | `evidence.header_codes[i]` |
| A split suggestion | `brimSuggestion.<code>` | `context.split_suggestion_codes[i]` |
| A warning of a report set | `reportSet.warning.<code>` | `warning.code` |
| Why a securities row stands alone | `reportSet.reason.<reason>` | the outcome's `reason` |

All four languages go in with the lot that needs them. The contract test `frontend/src/lib/i18n/brimDanskeNoticeKeys.test.ts`
lists each code with the contexts its plugin sends; it fails when a key is missing, names a value the context lacks,
or leaves a brace in the text.

## 📄 What stays as the plugin wrote it

- **A column of the user's file** is never translated: its `header_codes` entry is `""`, and a table with no
  `header_codes` shows its headers as they are. A code with no key shows the plugin's text.
- **A key the context cannot fill** (a note stored before the plugin sent a value) shows the plugin's sentence, never
  the template with its braces: `translateWithValues` checks the result for a `{token}` left over.
- **A list in the context** cannot be a placeholder; send it joined into one string.

## 💶 Figures in a message

`brimNoticeValues(context)` formats a figure by the **name of its parameter**, never by how the value looks:

| Parameter | Shown as |
|---|---|
| `amount`, `cash`, `charges`, `nominale`, `delta` | money in the context's `currency`, masked under privacy |
| `price` | a unit price, never masked |
| `quantity`, `added_quantity` | the locale number, never masked |

- The formatted amount **already carries its currency**: a text never writes `{currency}` after it.
- A currency that is not an ISO code (a crypto ticker) is written after the number; a three-letter ticker is taken for
  an ISO code and loses its decimals, so a message about such an amount names the row and the ticker, not the figure.
- A plugin that wants a figure formatted names it with one of these parameters and sends `currency`.

```mermaid
flowchart LR
    C[code and context] --> K{key exists?}
    K -- no --> P[plugin text]
    K -- yes --> V{every value present?}
    V -- no --> P
    V -- yes --> T[the key's text]
```

## ➕ Adding a code

1. Write the key in the four sources under `import/i18n/`, with `./dev.py i18n add` (ICU `plural` texts must differ
   between languages).
2. Add its row, with every context the plugin may send, to the contract test.
3. If the text carries money, add it to `brimMaskedAmountNotices.test.ts`: the digits disappear under privacy, the
   currency stays.
4. An evidence table that a plugin builds gets a `title_code` and `header_codes`; one note with several tables, or one
   comment with variants, gives each table a `comment_code`.

## 🔗 Related

- 🧱 **[Where the wizard's state lives](modules.md)**
- **[BRIM Plugin Guide](../../../../architecture/patterns/brim_plugin_guide/index.md)** — the codes from the plugin's side.
