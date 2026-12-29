# 📤 BRIM Parse Contract

Every BRIM plugin is a `BRIMProvider` subclass registered through the provider registry. This page is what a parse
gives back, which rows it may leave out, how it links charges, and the plugin folder. Writing a plugin, step by step:
the [BRIM Plugin Guide](../../../architecture/patterns/brim_plugin_guide/index.md).

```python
class MyBrokerProvider(BRIMProvider):
    @property
    def provider_code(self) -> str:
        return "broker_mybroker"

    @property
    def detection_priority(self) -> int:
        return 100  # Higher = tried first

    def can_parse(self, file_path) -> bool:
        """Return True when this file belongs to this broker."""
        ...

    def parse(self, file_path, broker_id) -> BRIMParseOutput:
        """Convert broker rows into TXCreateItem objects inside BRIMParseOutput."""
        ...
```

Plugins are discovered once per process, the first time the registry is used
([Plugin discovery](concurrency.md#what-runs-where)).

## 📤 What a parse returns

`BRIMParseOutput` has these channels, and choosing between them shapes the wizard:

| Channel | Meaning | Rendered as |
|---------|---------|-------------|
| `transactions` | rows the plugin read | review table |
| `validation_issues` | rows the schema refused | parse-detail modal, red |
| `warnings` (`BRIMNotice`) | a statement about the **file** — `info` (blue) or `warning` (amber) | parse-detail + confirmation modal |
| `field_todos` (`BRIMFieldTodo`) | a **field** of one accepted row is a guess | the *Fix flagged rows* step |
| `extracted_assets[].notices` (`BRIMAssetNotice`) | something about the **instrument** | amber banner in the asset-create modal |

- **Evidence.** Notices and todos can carry `BRIMEvidence`: the source rows as a small table, with 1-based line
  numbers that render a jump into the file preview.
- **Context keys.** `BRIMFieldTodo.context` carries a small set of keys the correction step reads directly
  (`split_hint`, `split_suggestions`, `compare_nominal`, …). A notice's `context.report_issue` puts a link to open an
  issue on GitHub under its message.

The full contract, with worked examples from `broker_credit_agricole/plugin.py`:
[Talking to the import wizard](../../../architecture/patterns/brim_plugin_guide/wizard.md#talking-to-the-import-wizard).

---

## 🚮 Rows left out {: #brim-row-skips }

A plugin leaves a row out only for a reason it can name: *known rows quietly, unknown rows loudly* (the rule and the
helper: [BRIM Plugin Guide → Rows left out](../../../architecture/patterns/brim_plugin_guide/wizard.md#row-skips)).

- **A row the plugin knows it may drop** gets no notice, at most one log line (Scalable, Revolut and Trading 212 write
  one).
- **A row it does not recognise, does not import yet or cannot read** goes to one of two shared `warning` notices,
  built by `RowSkips` in `_brim_io.py`.
- **Each notice** carries the count, one evidence table (the file's header, a last column *Reason*, the rows and their
  1-based lines) and `context.report_issue`, which shows the link *open an issue on GitHub*. The wizard words them once
  for all plugins (`importWizard.brimNotice.<code>`, `importWizard.brimEvidence.<code>`).

| Code | The row is |
|---|---|
| `rows_not_recognized` | a type, status or description the plugin does not recognise, or recognises but does not import yet |
| `rows_unreadable` | a row whose date, amount, currency or a required field cannot be read |

What each plugin sends there:

| Plugin | From version | `rows_not_recognized` | `rows_unreadable` | Left out quietly |
|---|---|---|---|---|
| DEGIRO | 2.1.0 | — (own codes: its six `degiro_*` notices carry `report_issue`) | — | information lines (no amount), internal rows (cash sweep, reservations) |
| Crédit Agricole | 1.5.0 | — (own codes: `ca_securities_unknown_causale`, `ca_unknown_causale`, `ca_account_invalid_amount` carry `report_issue`) | a currency code that does not exist (one notice for the securities rows, one for the account rows) | — |
| Scalable (both accounts) | 1.1.0 | a `status` not known | an empty `status` | `pending`, `cancelled`, `canceled`, `expired`, `rejected` |
| Fineco | 1.5.0 | a `Descrizione` the plugin does not map (also a `compravendita` with another `Segno`) | too few cells, no readable date, an empty `Descrizione` | — |
| Directa | 1.1.0 | a type not known | too few columns, an unreadable date, a missing type | — |
| Revolut (Invest layout) | 1.3.0 | a `Stock split` with no readable positive `Quantity` (a reverse split), or with no ticker | — | `Transfer` |
| Trading 212 | 1.2.0 | `stock distribution`, `currency conversion`; a `stock split close`/`open` that is a reverse split (fewer shares after), has equal shares, or has no partner | — | `transfer` |
| eToro | 1.4.0 | — (no type goes to the shared notice) | — | — |
| Trade Republic | 1.2.0 | Transaction export: a (`category`, `type`) it does not map, a negative dividend, a positive fee, a sign a type does not allow. Dutch CSV: an unknown type; a row whose `Kosten` or `Belasting` is not zero (the row is imported, the fee and tax are not) | Transaction export: an unreadable date, number or currency, a trade or dividend without a symbol, a trade without shares. Dutch CSV: an unreadable date or amount, a missing ISIN | a repeated `transaction_id`; a row whose amount, fee and tax are all zero. A row of another account (`account_type` ≠ `DEFAULT`, a child's `JUNIOR`) is ignored with its own info note, `traderepublic_other_account`, without `report_issue` |
| Swissquote | 1.2.0 | a forex leg without its partner, with costs, or in an order of more than two legs; an unknown transaction | an unreadable date, a missing or zero net amount, a missing currency, a missing ISIN and symbol, a quantity not positive on a trade | — |
| Interactive Brokers | 1.1.0 | an unknown direction, a trade without an ISIN (a currency trade) | an unreadable date | — |
| Intesa Sanpaolo (movements list) | 1.1.0 | an `Operazione` it does not map (the reason names it) | an `Operazione` without a readable `Data`; a mapped one without a readable `Importo` | a blank row, a row with no `Operazione` (a footer, a balance line) |
| XTB (History report) | 2.0.0 | a `Type` not known; a `BUY` or `SELL` of amount 0; an amount whose sign does not fit its type; a sub-account transfer without its opposite row | an empty `Type`; an unreadable `Time` or `Amount`; a trade or dividend without a symbol; a trade whose comment gives no quantity | a total row; a cash row of amount 0 |
| Deblock | 1.0.0 | a type or description not seen in a Deblock export; a fee in another currency than the one paid, or on a deposit | an amount that is not a plain number, a negative fee, an unreadable timestamp or time zone, a date after today, a missing or non-positive amount received or sent | a blank row |

**A fee or a tax that cannot be read** adds to the table, in every plugin that reads one beside the amount
(`io.fee_is_unreadable`):

- the charge is money of its own, so the cash would be wrong without it → `rows_unreadable`, nothing of the row is imported;
- the amount already holds the charge → the row is imported, with the shared warning `charge_unreadable` naming its line.

**A cell that names no currency** never refuses the file for one row (`skips.invalid_currency`). It is a code that does not exist
(`ZZZ`, `NaN`), a name or a number in place of the code (`EURO`, `978`), or a code of no money (`XXX`, `XTS`). One rule for every
importer, `is_fiat_currency`; `ALL` is a currency, the Albanian lek:

- the code of the row's amount → `rows_unreadable`, nothing of the row is imported;
- the code of its fee or tax only → the two rules above, as for a charge that cannot be read;
- in a crypto report, a cell that may hold a coin or a currency → `rows_unreadable` when it is neither (`skips.invalid_symbol`), so no
  coin called `EURO` is created;
- the code of a balance in the file's header → the file is refused, naming the code: it is the account's currency, and there is no
  single row to leave out.

Danske Bank has its own cure for the same rule (`excluded_status`,
[Danske notices](../danske_bank/charges_and_notices.md#danske-notices)). The Generic CSV is the one plugin in `ROW_SKIPS_PENDING`: the user writes its
file, so each row it leaves out has a coded notice of its own (`generic_*`, [Generic CSV](../generic_csv.md)), never a plain string. The `RowSkips` notices of a beta plugin also carry `beta: true` in
their context ([Rows left out](../../../architecture/patterns/brim_plugin_guide/wizard.md#row-skips)). The contract test `./dev.py test external brim-row-skips`
(`backend/test_scripts/test_external/test_brim_row_skips.py`) classifies every registered plugin in one set or the
other.

---

## 💸 Charges and their parent {: #linked-charges }

A FEE or a TAX can name the transaction it was paid for, its **parent** (`parent_transaction_id`). The link, the
rules the service enforces and the import's review table are on
[Linked Charges](../../transactions/linked_charges/index.md); this section is the plugin's side: what to emit, and when to
link.

### ✂️ Every item is only itself

A trade carries its own amount, and each fee or tax is a row of its own, linked to the trade. Never emit as the
trade's amount a total that includes the charges.

When the file gives only that total, split it only where the file proves the split:

- a commission column (Fineco's *Controvalore* without its commission, `_net_of_commission`);
- a quantity × price that explains the total within a bound (Danske Bank's `_trade_split`).

Without such proof, keep the total and ask with a `BRIMFieldTodo` (`split_hint: "trade_charges"`), proposing no amount
the file does not give.

### 🎯 Link only to one certain parent

Two cases are certain:

- **The operation of the same row**: a row with fee and tax columns (Fineco, Scalable, Trade Republic, IBKR, Parqet,
  Trading 212, Revolut, CoinTracking, Delta, Relai, Investimental, Deblock, Generic CSV).
- **A single match once the whole file is read**: the order reference (DEGIRO `Order Id`, Directa
  `Riferimento ordine`), the date and ISIN of an income (DEGIRO, Directa), a date the charge's description names
  (Crédit Agricole), the only withdrawal of the day (Danske Bank), the number of the position (eToro
  `Position ID`), the reference the user writes (Generic CSV `parent_ref`).

Zero candidates, or several, leave the charge **free**: never an error, never a notice. The parent must also be one of
the seven parent types (`BUY`, `SELL`, `DIVIDEND`, `INTEREST`, `DEPOSIT`, `WITHDRAWAL`, `REWARD`): the fee of an
`ADJUSTMENT` stays free, and so does a tax booked on a fee.

### 🧰 The helpers

The three helpers of `BRIMProvider` (`backend/app/services/brim/brim_provider.py`) apply the service's own rules
(`charge_link_issue` in `services/transactions/charges.py`) to the incoming rows. A link they refuse leaves the charge
free, with the values the plugin passed.

| Helper | Use it when |
|--------|-------------|
| `_create_charge_of(parent, row_num, transactions, validation_issues, **fields)` | The same-row pattern: `parent = self._create_transaction(...)`, then one call per charge. A refused parent (`None`) gives a free charge |
| `_create_linked_charge(row_num, transactions, validation_issues, parent, **fields)` | The parent is already a row of this output. A charge type other than FEE or TAX, or a parent not in `transactions`, is a programming error (`ValueError`) |
| `_link_existing_charge(charge, parent, transactions, row_num=…)` | The file lists the charge before its parent, or the match needs every row: link after reading, keeping the output's order. Returns whether it linked |

- **A valid link** gives the charge the parent's broker and `parent_ref`, the parent's `ref`. `_ensure_ref` names a
  parent that has none `r<n>`, unique in the output.
- **The asset is filled only when it is missing.** A charge passed without an asset takes the parent's, a fake id
  included: a DEGIRO currency commission with no ISIN lands on its trade's asset.
- **An asset the plugin passed** is never changed nor removed, so a charge on another asset is not linked.

### 🔁 Reimport

The link is not part of the [duplicate key](workflow.md#deduplication-logic): a row emitted with a link meets the same
row saved without one, so a file imported before is recognised as before. A reimport never links rows already saved: a
charge whose parent is skipped as a duplicate arrives as a row of its own
([Import Wizard, linked charges](../../../frontend/components/features/import-wizard/step-components.md#review-linked-charges)).

!!! warning "A version that changes a trade's amount"

    A commission split out of a trade breaks that recognition for the old trades, which would count twice. Bump
    `plugin_version` and add a CHANGELOG line under ⚠️ Breaking changes asking the user to delete those transactions
    and import the files again, as Danske Bank 1.2.0 does.

**Linking never changes an amount**: each row keeps the amount the file prints. Fineco links the commission of a
*Rimborso* or a dividend to that row, but nets it out of a *Compravendita titoli* only ([Fineco](fineco.md)); its user
page states the limit. Change how an amount is read only with a real statement that proves the new reading.

| Plugin | Linking from version | What it links |
|--------|---------|---------------|
| Fineco | 1.6.0 | The commission of a row → the operation of that row |
| Scalable (both accounts) | 1.3.0 | Fee and tax of a trade → the trade; tax withheld on a dividend or an interest → that income |
| Trade Republic (Transaction export) | 1.3.0 | Fee and tax columns → the booking of the row |
| DEGIRO | 2.2.0 | Costs of an order → the one BUY/SELL of its `Order Id`, never the FX leg; a dividend tax → the one dividend of its day and ISIN (the time decides between several) |
| Crédit Agricole | 2.1.0 | Withholding → its coupon; detach fee → the coupon of the date it names; capital gain tax → the one sale of the date it names ([details](../credit_agricole/account_rows.md#linked-charges)) |
| Danske Bank | 1.2.0 | The commission split out of a trade → that trade; an account tax → the one withdrawal of its day |
| Directa | 1.2.0 | Commission and Tobin tax → the one BUY/SELL of its order reference; «Rit.…» with a reference → the one SELL; «Rit.…» without → the one dividend or interest of its date and ISIN |
| Deblock | 1.0.0 | The processing and gas fees of an onramp → that onramp's BUY |
| eToro | 1.5.0 | Overnight fee and SDRT → the one «Open Position» of their `Position ID` |
| Generic CSV | 1.2.0 | The `fee` and `tax` columns → their row; a fee or tax row → the one row its `parent_ref` names |
| IBKR 1.2.0, Parqet 1.1.0, Trading 212 1.3.0, Revolut 1.4.0, CoinTracking 1.1.0, Delta 1.1.0, Relai 1.1.0, Investimental 1.1.0 | (left) | The fee (and tax) of a row → the operation of that row; a crypto-paid fee is an `ADJUSTMENT`, the fee of a `REWARD` or of an `ADJUSTMENT` stays free |

---

## 🗂️ Plugin layout and translations {: #plugin-layout }

Each plugin is a folder of `backend/app/services/brim_providers/`, named after its `provider_code`:

```text
backend/app/services/brim_providers/
├── __init__.py                                   ← the family's docstring
├── _brim_io.py, _brim_output.py, _scalable.py    ← helpers shared by the plugins (discovery skips them)
├── sample_reports/                               ← what belongs to no plugin: README and malformed/ fixtures
└── broker_directa/
    ├── __init__.py   ← its docstring and nothing else
    ├── plugin.py     ← the code, loaded as backend.app.services.brim_providers.broker_directa.plugin
    ├── sample_reports/ ← its sample exports, read by the tests
    ├── static/       ← optional: its icons, served as /api/v1/uploads/plugin/brim/broker_directa/<file>
    └── i18n/         ← en.json, it.json, fr.json, es.json: brimPlugins.broker_directa.name and .description
```

- **No re-exports.** The package re-exports nothing: code and tests import a plugin's names from its `plugin` module,
  and patch them there.
- **Name and description.** The UI shows them in the user's language from `brimPlugins.<code>.name` and
  `.description`, and falls back to the English `provider_name` and `description` when a key is missing.
- **Where the keys live.** In the plugin's own `i18n/` fragment, merged by the frontend build into the catalogue.
  `./dev.py test utils gate-plugin-i18n-ownership` keeps them there, and every plugin's code equal to its folder name.
- **Mounted plugins.** A plugin mounted into a container with a docker-compose volume has its code but not its
  translations, and shows the English fallback.
- **The wizard's wording** of a plugin's notices and refusals (`importWizard.brimNotice.<code>`,
  `importWizard.brimEvidence.<code>`, `importWizard.parseRefusal.<code>`) belongs to no plugin: it lives in the
  `importWizard` subsystem.

How to write the folder and its keys:
[BRIM Plugin Guide → Auto-Discovery](../../../architecture/patterns/brim_plugin_guide/contract.md#auto-discovery) and
[Register the name and description](../../../architecture/patterns/brim_plugin_guide/registration.md#plugin-name-i18n).
