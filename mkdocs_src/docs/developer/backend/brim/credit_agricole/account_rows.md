# 💳 Crédit Agricole — Account rows on their own

How an account row with no securities row is booked. Part of the [Crédit Agricole Importer](index.md).

---

## 💳 The account arm {: #account-arm }

The account arm (`Booking.book_account_row`) runs row by row over the account rows that are `standalone`.
Transactions keep the bank's description verbatim (up to 500 characters; maturities compose their own) and are
tagged `import`, `credit_agricole` and the causale's slug (`slug_causale`: `CEDOLE, DIVIDENDI, PREMI ESTRATTI` →
`cedole_dividendi_premi_estratti`).

### 🗃️ The causale registry

`classify_account_row` returns `(type, cash, tier)`. Tiers 2 to 4 all book a `DEPOSIT` or a `WITHDRAWAL` by sign —
the cash is always right — and differ only in what the plugin declares about the row.

| Tier | Causali | Result |
|---|---|---|
| 1 typed | `COMMISS./SPESE SU OPERAZ. TITOLI`, `COMMISSIONI/SPESE`, and `INTERESSI/COMPETENZE` debits | `TAX` when the description contains `CAPITAL GAIN`, `D.LGS 461`, `461/97`, `IMPOSTA`, `BOLLO` or `RITENUTA`, else `FEE`; a positive amount is a refund → `DEPOSIT` |
| 1 typed | `CEDOLE, DIVIDENDI, PREMI ESTRATTI`, and `INTERESSI/COMPETENZE` credits | `DIVIDEND` when the description says `DIVIDEND` and carries an ISIN, else `INTEREST`; a negative amount is a clawback → `WITHDRAWAL` |
| 1 typed | `TITOLI SCADUTI O ESTRATTI` credits | see [Matured securities](#matured-securities) |
| 2 unresolved | `COMPRAVENDITA TITOLI/FONDI/OPZIONI` rows not booked as a trade; `GIROCONTO/BONIFICO` credits that are fund redemptions | by sign, plus a `ca_account_trade_unresolved` blocker |
| 3 declared cash | `PAGAMENTO TRAMITE POS`, `PAGAMENTO UTENZE`, `PRELIEVO SPORT. AUTOM. ALTRA BANCA`, `PRELIEVO NOSTRO SPORTELLO AUTOM.`, `ACCREDITO EMOLUMENTI`, `GIROCONTO/BONIFICO` | by sign, silently |
| 4 unknown | anything else | by sign, plus one `ca_unknown_causale` info notice for all such rows |

### 🔗 Linking rows to a security

- **Income** that names an ISIN (`[A-Z]{2}[A-Z0-9]{9}[0-9]`) is linked to an asset keyed `isin:<ISIN>`, named after
  the text before the ISIN, without a leading `CEDOLA` or `DIVIDENDO`.
- **Securities charges** that name an ISIN (`SPESE STACCO CEDOLA … TIT: <ISIN> <name> MOV:…`) get the same key,
  named after the text between the ISIN and `MOV:`.
- The bank prints that name in full while coupon lines cut it at 19 characters, so `asset_id_for` keeps the longer
  name when one is the other cut short (`is_truncation_of`).
- A `COMMISS./SPESE SU OPERAZ. TITOLI` fee or tax that names no ISIN gets a `ca_account_charge_unallocated` warning
  todo on `asset_id`, shown in the charges panel of the correction step: the user assigns it or keeps it on the
  account.
- **Withholding.** An income credit whose description spells `RITENUTA: <x>` is imported gross (the credited
  amount plus x), with a separate `TAX` of −x on the same asset (tag `withholding_tax`): the two sum back to the
  credited amount. A clawback is never grossed up. A paired coupon gets the same treatment from `book_movement`.

### 🪢 Linked charges {: #linked-charges }

A charge names its parent (`parent_ref`) when the file ties it to **exactly one** row of the same output; with
none or several it stays free. The rows keep their order: the fee and the capital gain are matched by
`Booking.link_charges` once every row is booked (`BRIMProvider._link_existing_charge`), because the combined file
may list a charge before its parent.

- **Withholding** (`RITENUTA: <x>`) → the coupon of its own row, in both arms (`_create_linked_charge`).
- **Detach fee**, `SPESE STACCO CEDOLA DEL <date> … TIT: <ISIN>` → the one `INTEREST` or `DIVIDEND` on the asset of
  that ISIN dated `<date>` (the date after `DEL`, never the fee's booking date). A maturity premium
  (`maturity_premium`) is no coupon. A paired coupon is dated by the securities operation date.
- **Capital gain**, `ADDEBITO CAPITAL GAIN … DATA:<date>` → the one `SELL` of `<date>`: a trade sale, a maturity, a
  fund redemption. Linked, the charge takes the sale's asset and its `ca_account_charge_unallocated` todo is
  dropped.
- An inflow of that day booked as an unresolved `DEPOSIT` (a fund redemption by transfer, an unresolved sale) is no
  parent but competes: the capital gain stays free.
- The commissions and the accrued interest inside a trade stay in its total: the file gives no split.

---

## 🔁 Trades on the account

A `COMPRAVENDITA TITOLI/FONDI/OPZIONI` row carries the money, not the instrument or the quantity. With no
securities row to pair with, `try_account_trade` books a real `BUY` or `SELL` only when the file proves it:

1. **Direction** — buy words (`NOTA INF. ACQ`, `ACQUIST`, `SOTTOSC`…) or sell words (`NOTA INF. VEND`, `VENDIT`,
   `VEND.`, `DISINVEST`, `RIMBORS`), exactly one family, confirmed by the sign: a buy spends, a sale cashes in.
   Otherwise the reason is `no_keyword` or `sign_mismatch`.
2. **Name** — after `TIT:` (bonds) or after the order reference `ORD.:<ref>` (funds), cut before `DOSSIER:`,
   `RUB:`, `DATA:` or `MOV:`. Otherwise `no_name`.
3. **Quantity** — the `NOMINALE` stated by the coupons of that security among the account rows of the file,
   indexed by a prepass (`build_identity_indexes`) and matched by name prefix in either direction, on at least 6
   characters. No such coupon → `no_quantity`; several securities → `ambiguous_name`; several nominals →
   `ambiguous_nominal`.

A resolved trade takes the nominal as its quantity, the coupon's ISIN as its asset key and the tag
`account_trade`. It always gets a `ca_account_trade_bundled_amount` warning todo on `cash` with
`split_hint: "trade_charges"`, because this layout never separates the price from the charges:

- `compare_nominal` is set on buys only;
- the `split_suggestions` name the securities charges booked within ±3 days;
- a sale also gets `ca_account_trade_sell_quantity_presumed` on `quantity`, because the coupon nominal is the whole
  position.

An unresolved row stays cash (tier 2) with a `ca_account_trade_unresolved` blocker on `asset_id`, whose message and
evidence comment depend on the reason (`trade_fallback_message`). It keeps the `split_hint`, so the split zone
opens as soon as the user types the row into a `BUY` or `SELL`. In a set such a row is `standalone`,
`no_counterpart` ([Outcomes](pairing_and_balances.md#outcomes)).

---

## 🏦 Fund redemptions paid by transfer {: #fund-redemptions }

A fund pays a redemption by wire, so it arrives as a `GIROCONTO/BONIFICO` credit, like a salary.
`sct_fund_redemption_name` calls it a redemption only when three signals agree:

1. the ordering party (`ORD:<party> DT.ORD:`) has at least 8 letters and digits;
2. the operation text after it contains `RIMBORS`, `DISINVEST` or `LIQUIDAZ`;
3. the party is named again inside that text — compared on letters and digits only, so a name wrapped across the
   column width (`AMUNDI PRIMO INVES TIMENTO`) still matches.

The third signal keeps a tax refund (`RIMBORSO IRPEF`) or a utility refund out. In a set such a credit is class
`redemption` and pairs with the `FONDI: RIMBORSO` row of the securities export. Alone, it becomes a tier-2
`DEPOSIT` whose blocker has the reason `fund_redemption`: the user turns it into a `SELL` and enters the units,
which the file does not state.

---

## 🪦 Matured securities {: #matured-securities }

An account row `TITOLI SCADUTI O ESTRATTI` reads `RIMB.TIT. <name> (<code>)`. When it has no securities row, the
digits of `<code>` are matched against the ISIN digits of the coupons paid **the same day** that state a
`NOMINALE`:

- **found** → `model_bond_maturity(ctv, held_qty=nominal)`: a `SELL` of the nominal at par (tag
  `account_maturity`) and an `INTEREST` for the surplus (tag `maturity_premium`), on the `isin:<ISIN>` asset;
- **not found** → a `ca_account_maturity_unlinked` warning, and the whole amount as one `SELL` at par 100
  (nominal = cash) on an asset keyed `maturity:<code or name>` — never a `DEPOSIT`, so the proceeds close a
  position instead of inflating paid-in capital.

A paired maturity ([What the parse writes](parse.md#parse)) uses the securities row instead. Both arms call
`attach_maturity_notices`, which puts the amber maturity banner on the asset-create modal.
