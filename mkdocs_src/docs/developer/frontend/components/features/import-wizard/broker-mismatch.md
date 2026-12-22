# 🧭 Step `upload`: a file in the wrong broker {: #broker-mismatch }

A broker that sets a **default import plugin** says what its files are. Right after an upload, the
[Import Wizard](../import-wizard.md) checks each file just uploaded against it: a file that plugin cannot read was
probably assigned to the wrong broker.

Scalable Capital is the typical case: two accounts, two brokers, two default plugins that refuse each other's export.
Without the check, `pickBestPlugin` quietly reads such a file with the first compatible plugin, in the wrong broker.

```mermaid
flowchart LR
    N[Next on upload] --> UP[uploadAllPendingFiles]
    UP --> C{default plugin reads it?}
    C -- yes --> W[set warnings]
    C -- no --> P[prompt] --> M[Move / Remove / Keep] --> W
```

---

## 🪝 The hook

`goNext()` on `upload` notes the entries it is about to upload (`uploadIds`: the `pending` entries that have a
broker), awaits `uploadAllPendingFiles()`, then calls `reviewDefaultPluginMismatches(uploadIds)`:

1. among those entries, it keeps the ones that uploaded (`status === 'uploaded'`, with a `serverFileId`) and that
   `findDefaultPluginMismatch` flags, from the `compatible_plugins` the upload returned and the wizard's `brokers`;
2. for each, in upload order, `fetchRefusalReason` asks the default plugin why it refuses the file
   ([The reason](#broker-mismatch-reason)), then `askMismatch` opens the prompt and returns a promise that
   `answerMismatch` resolves;
3. it applies the answer — `moveUploadedFile`, `removeUploadedFile`, or nothing for *keep* — and goes no further once
   the wizard is closed.

The check comes before `collectStep1SetWarnings()`
([the missing export](report-sets.md#step-upload-the-missing-export)), so a file is moved, kept or removed before
anything groups it into a set.

- Only the files this click uploads are checked: a stored file reused with **Next** is not.
- When the user removed every file (`pendingFiles` is empty), the wizard stays on `upload`.

## 🧮 The pure util and its tests

`lib/features/transactions/import/defaultPluginCheck.ts` holds the two decisions, without state or I/O.

**`findDefaultPluginMismatch(compatiblePlugins, brokerId, brokers, options)`** returns `null` when:

- the broker has no default import plugin (absent, `null` or `''`, or a broker missing from the list);
- its default plugin is among the file's `compatible_plugins`;
- one of them is in `options.reportSetPlugins`: a file a report-set plugin reads is read through its set, whatever
  the broker's default.

Otherwise it returns `{brokerId, defaultPlugin, readers, targets}`:

- `readers` — a copy of `compatible_plugins` (empty when no plugin reads the file);
- `targets` — the **other** brokers whose default plugin is one of the readers, best plugin first (the order of
  `compatible_plugins`), then in the order of `brokers`; possibly none;
- brokers whose default plugin is in `options.fallbackPlugins` are targets only when no broker of a specific plugin
  is.

**`resolveParseRefusalMessage(refusal, t)`** gives the refusal in the UI language:

- `importWizard.parseRefusal.<code>` with `context` as values, as the notices do (`resolveBrimNoticeMessage`), shown
  as written;
- a plugin that `context` names by `plugin_code` gets its `plugin_name` in the UI language (`brimPluginName`, see
  [i18n](#broker-mismatch-i18n));
- without a code or a translation, the plugin's English `message`, trimmed, with a capital and a final period unless it
  already ends with `.`, `!` or `?`; an empty message stays empty.

The wizard builds `options` from the plugin catalogue (`ensureImportPlugins`): `reportSetPlugins` are the plugins with
`report_roles`, `fallbackPlugins` those with a `detection_priority` below 50 — the Generic CSV.

`defaultPluginCheck.test.ts`, beside it (Vitest), pins both contracts on the Scalable pair:

- when a broker is never questioned;
- the order of the targets, and who is never one (the broker itself, brokers without a default plugin);
- the files a report-set plugin reads, the brokers of a fallback plugin, the empty reader list, inputs left untouched;
- the refusal's translation — the plugin it names included — and the fallback sentence.

## 💬 The reason {: #broker-mismatch-reason }

`fetchRefusalReason(fileId, pluginCode)` calls
`GET /brokers/import/files/{file_id}/plugin-check?plugin_code=<default plugin>` — see
[Saying why with a code](../../../../architecture/patterns/brim_plugin_guide/refusals.md#cannot-parse-detail) — and resolves
its `refusal` with `resolveParseRefusalMessage`. A failed call, or a plugin with nothing to say, leaves the reason out:
the prompt still says where the file belongs.

## 🪟 The prompt: `ImportBrokerMismatchModal.svelte`

`lib/features/transactions/import/ImportBrokerMismatchModal.svelte` (`import-broker-mismatch-modal`) is mounted by the
wizard while `mismatchPrompt` is set. Its props:

- `broker` (a `BrokerMismatchBroker`) — the file's broker;
- `defaultPlugin` (a `BrokerMismatchPlugin`) — that broker's default plugin;
- `targets` (`BrokerMismatchTarget`: a broker with its `plugin`).

`reviewDefaultPluginMismatches` builds them from the wizard's `brokers` and the plugin catalogue: plugin names in the
UI language (`brimPluginName`), a plugin's icon from its `icon_url`, and each broker's `icon_url`, `portal_icon_url` and
default plugin, so that its icon follows [`BrokerIcon`](../brokers/forms.md#brokericon)'s chain.

What the prompt shows:

- the intro (`intro`) names the file, its broker and the default plugin;
- **Assigned to** (`fromLabel`, `import-broker-mismatch-from`): the broker's icon and name, with a chip for the
  default plugin — its icon, its name and *cannot read it* (`cannotRead`);
- **Notes from the plugin** (`reasonTitle`, `import-broker-mismatch-reason`): the reason, only when there is one;
- one target: **Move it to** (`toLabel`) above the broker's card (`import-broker-mismatch-target`), its default
  plugin's chip marked *can read it* (`canRead`);
- several targets: `targetMany` above a radio group of such cards (`import-broker-mismatch-targets`, one
  `import-broker-mismatch-target-<brokerId>` each), the first preselected; the choice holds for one file (`fileKey`)
  and resets with the next;
- no target: `noTarget` with the names of the plugins that read the file, or `noReader` when none does;
- **Remove**, **Keep it here** and **Move** (only with a target, with the chosen broker's icon), and a counter in the
  header (`File {current} of {total}`) when several files are questioned;
- closing — Escape or a click on the backdrop — answers *keep*; while a move or a removal runs (`busy`), the buttons
  are disabled and closing does nothing.

`ImportBrokerMismatchModal.test.ts`, beside it (Vitest, jsdom), pins which branch renders — one target, several, none,
no reader at all — the broker **Move** answers with, a choice reset by the next file, and what `busy` locks. The flow
with real uploads, from the plugin check to the move, is `e2e/transactions/tx-import-broker-mismatch.spec.ts`.

## ↪️ The answers

- **Move** — `moveUploadedFile(entryId, brokerId)` uploads the same `File` again to the chosen broker, with the
  session's `batch_id` (`uploadBatchId`, so it can still join a set) and its `custom_filename` when the user renamed
  it. It points the entry at the new upload, then deletes the copy in the wrong broker.
- **Move failures** — a failed upload changes nothing; a failed delete leaves the old copy, which Files can delete,
  while the entry follows the moved file. Both are reported in a toast: the server's error, else
  `brokerMismatch.moveFailed` or `brokerMismatch.removeFailed`.
- **Remove** — `removeUploadedFile(entryId)` deletes the upload and drops the entry; when the delete fails, the entry
  stays (`brokerMismatch.removeFailed`).
- **Keep** — nothing changes: in `select`, `pickBestPlugin` chooses as it does for any file — the first compatible
  plugin, or the default one when no plugin reads the file.

`resetState()` answers *keep* to a prompt left open when the wizard closes: nothing is moved or removed behind the
user's back.

## 🌐 i18n {: #broker-mismatch-i18n }

Three namespaces, in the four catalogues:

- `importWizard.brokerMismatch.*` — the prompt: `title`, `counter`, `intro`, `fromLabel`, `cannotRead`, `reasonTitle`,
  `toLabel`, `canRead`, `targetMany`, `noTarget`, `noReader`, `move`, `keep`, `remove`, `moveFailed`, `removeFailed`.
- `importWizard.parseRefusal.<code>` — the plugins' refusals by code, with the refusal's `context` as parameters (see
  [Saying why with a code](../../../../architecture/patterns/brim_plugin_guide/refusals.md#cannot-parse-detail)). A refusal
  whose code has no key is shown in the plugin's English. The codes:
    - Scalable: `scalable_deposit_file`, `scalable_broker_file`, `scalable_prime_file` (these three with
      `{plugin_name}`) and `scalable_mixed_file`;
    - shared: `csv_only` (with `{plugin_name}`), `file_unreadable`, `no_header_row`, `missing_columns` (with
      `{columns}`, and a plural on `count`) and `no_movement_rows`;
    - DEGIRO: `degiro_csv_only` and `degiro_not_account_statement`.
- `brimPlugins.<code>.name` — every plugin name the prompt shows: the default plugin, the targets' plugins, the
  `noTarget` list, and the `{plugin_name}` of a refusal, which the backend writes in English and
  `resolveParseRefusalMessage` replaces from the refusal's `plugin_code`. The lookup is `brimPluginName`
  (`lib/utils/brim/pluginText.ts`), which falls back to the plugin's own English name; see
  [Register the name and description](../../../../architecture/patterns/brim_plugin_guide/registration.md#plugin-name-i18n).
