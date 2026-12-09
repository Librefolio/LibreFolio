# 📥 <img src="https://danskebank.fi/favicon.ico" alt=""> Danske Bank

This guide comes from the exports of a single account, shared in
[issue #26](https://github.com/Librefolio/LibreFolio/issues/26). If your files look different, or a row is imported
in a way that looks wrong, please open a new issue and mention #26.

LibreFolio imports the **equity savings account** (*osakesäästötili*) of **Danske Bank Finland**. The bank splits it
into **two exports**, and neither is enough on its own:

- the **securities transactions** (XLSX): trades, dividends and demergers, with quantities and prices, but no
  deposits, withdrawals or balance;
- the **cash statement** (CSV): every cash movement and the balance, but no quantities.

So you upload them **together**: LibreFolio reads them as one **report set**, matches each trade with its payment and
checks its balances against the bank's.

---

## 📤 What to export {: #what-to-export }

| Export (name in LibreFolio) | Where in eBanking | Format | How far back |
|:--|:--|:--|:--|
| **Securities transactions** (`Transactions.xlsx`) | **Sijoitukset → Tapahtumat** | XLSX | at most **one year** per export |
| **Cash statement** | the account transactions of your equity savings account's cash account | CSV | up to **five years** |

- Securities transactions: the **whole year** the bank allows.
- Cash statement: the same period, starting the day before it, and ideally **a few days past** its end: trades are
  paid a few business days after they are made.
- The cash statement must be the **CSV** of the account's movements, with the columns `Pvm`, `Saaja/Maksaja`,
  `Määrä`, `Saldo` and `Tila` (and `Tarkastus`), separated by `;`. Keep `Saldo`: LibreFolio compares it with its own
  cash.
- Import the files **as downloaded**, without re-saving them in Excel.

---

## 🧺 Upload both files together

1. Open the **[Import Wizard](how-to.md)**, drop **both** files in **Upload**, assign them to your Danske Bank broker
   and click **Next: Select Files**.
2. In **Select Files**, the two files form **one card**, already ticked: check that it reads **Complete**.
3. Click **Parse**: LibreFolio merges the two files into one **combined file**. Its detail, **Matching securities ↔
   cash**, shows how the trades were matched with their payments, and why any row was left out.
4. Go on as usual up to **Import N transactions**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-card" alt="Danske Bank set card in Select Files" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-pairing" alt="Matching securities ↔ cash, in the Parse detail of the set" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Files uploaded together from the [Files](../../files/index.md#broker-reports) page or a broker's **Uploaded Reports**
form a set too.

### 🧩 If one file is missing

- **Dropped only one file?** **Next: Select Files** keeps you on **Upload**, naming the missing export and its
  period. Drop it there: it joins the **same set**.
- **Going on without it?** The card shows **A file is missing** and offers **Upload the missing file**. Meanwhile the
  ticked set blocks **Parse**: untick it to import your other files first.
- **Files uploaded at different times never join.** Upload the missing one again with **Upload the missing file** on
  the right card, then delete the earlier, lone copy.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-missing" alt="Set card showing A file is missing, with Upload the missing file" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔀 How the set is read {: #how-the-set-is-read }

Normally there is nothing to change: **Read as**, in the card's header, shows **Danske Bank (detected)**.

- **A file that does not belong**, such as a statement of another account: choose **Remove from the set** in its
  **⋮** menu. It moves under **Other files of this broker**; to put it back, choose *Danske Bank* in its **Plugin**
  column there.
- **A set ticked only in part** (its checkbox shows a dash) blocks **Parse**: click the checkbox to tick it whole or
  untick it.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-read-as" alt="Set card with the Read as list open" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-file-menu" alt="Set card with a file's ⋮ menu open" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🗓️ Import at least once a year

The securities export only goes back one year, so import **at least once a year**, each new securities export
reaching back to where the previous one ended. Skipped more than a year? See [Gaps](#gaps).

Overlaps are fine: what LibreFolio already holds is hidden in the **Review** (*N already in LibreFolio (hidden)*) or
arrives deselected as a [duplicate](index.md#duplicate-detection).

??? info "Data from an earlier version"

    - **Exports in no set.** An export uploaded with a LibreFolio version before 1.2 cannot be read on its own: the
      wizard keeps **Parse** disabled while it is selected. Upload all the exports of the set again together, then
      select that set; the old copies can be deleted.
    - **Trades imported with LibreFolio 1.2** carry the day the money moved, not the day you traded, and imported
      again they would count twice. Once, delete the Danske Bank transactions those imports created, the `gap_fix`
      corrections too, and import the whole set again. Or import only from the day after the last day you imported.
    - **Trades imported before the commissions were separated** arrive now with a different amount and would count
      twice. Once, delete the Danske Bank transactions imported from those files, then import the files again.
      Deposits, withdrawals, dividends and taxes are recognised as before.

---

## 📝 What is imported

| In your files | Imported as |
|:--|:--|
| A purchase (positive `Määrä`) and its `Osto …` payment | **Buy** |
| A sale (negative `Määrä`) and its `Myynti …` payment | **Sell** |
| `Tuotto` and its credit | **Dividend** |
| A label whose first word is `Nosto` (e.g. `Nosto osakesäästötililtä`) | **Withdrawal** |
| A label whose first word is `Vero` (e.g. `Vero osakesäästötililtä`) | **Tax**, [linked](../linked-charges/index.md) to the withdrawal of its day when there is exactly one |
| `Palvelumaksu…` (service fees) | **Fee** |
| A label whose first word is `Korko` or `Hyvityskorko` | **Interest** |
| Any other credit (only your own money can be paid in) | **Deposit**, listed in a notice |
| Any other debit, or a known label with the opposite sign | **Not imported**, left out as *unknown type* with a notice |
| `Jakautuminen, vanha` / `uusi` (a demerger) | **Adjustments** without cash: see [Demergers](#demergers) |

- Each trade is recorded on the **day you made it** (`Kauppapäivä`), not the day the bank moves the money. Cash
  movements keep their date in the cash statement.
- Amounts are in **euro**, as the bank wrote them.
- The files give no ISIN or ticker: confirm each security in the wizard's [asset mapping](index.md#asset-mapping).
- Check the matched trades a notice flags because their names differ.

### 🧾 Rows left out and warnings

**Every row is accounted for.** A row left out, such as a trade paid after the statement ends, is counted in the
set's detail with its reason. The importer's notices list it, in **Finnish** like the files.

A row with a status LibreFolio does not know comes with a **warning** and a link to open an issue on GitHub: please
open one. If the row is a real movement, add it by hand meanwhile. The
[developer reference](../../../developer/backend/brim/danske_bank.md) lists every reason and notice.

### 💶 Fees are included in the trade amounts

The files give **one total per trade**, commission included. LibreFolio compares that total with the trade's quantity
× price:

- **The difference can be a commission** (not negative, and at most 15 € or 1 % of the trade, whichever is larger):
  the trade is recorded at quantity × price, and the difference becomes a **Fee**
  [linked to the trade](../linked-charges/index.md). A blue note lists these trades.
- **No difference**: the trade is recorded as it is.
- **Quantity × price does not explain the total** (the price is in another currency, or it is 0): the
  **Corrections** step asks about that trade.

!!! example "A purchase with its commission"

    10 shares at 50.00 € paid 509.00 € become a **Buy** of −500.00 and a **Fee** of −9.00. Together they are the
    total the bank moved, so your cash does not change.

In the **Corrections** step, choose **Separate the price from the charges?**, then **Apply correction**, with the
figures of the trade confirmation in eBanking. Or **Keep as recorded**: the trade keeps its whole amount, and your cash
is right either way. **Keep the remaining N rows as read** settles the rest in one click.

### ✂️ Demergers {: #demergers }

A demerger (`Jakautuminen`) arrives as **adjustments without cash**: the old line (`vanha`) removes your old shares,
each new line (`uusi`) adds new ones. In the editor, each new line needs its **cost per share**; **Save All** waits for
it.

!!! example "The cost of a new line"

    Your old shares cost 1,000 €. The Finnish Tax Administration ([vero.fi](https://www.vero.fi/)) assigns 20 % of
    that cost to the new company, and you receive 50 new shares: each costs 1,000 × 20 % ÷ 50 = 4.00 €.

---

## 🏁 First import: align with the bank {: #first-import-align-with-the-bank }

On the first import, everything before the first day of your securities export is summarised in a **starting point**
at the end of the previous day; from then on, every movement is imported one by one. The set's card tells you the
date.

After the **Review**, **Import N transactions** may open **Align with the bank**. It compares what LibreFolio will
hold with what the bank states, and proposes what closes the difference:

- a **Deposit** or a **Withdrawal** that brings the cash to the balance of the cash statement;
- an **Adjustment** for each position your files prove.

1. Cards at the top show each point: the **Starting point**, an **After the gap** point per [gap](#gaps), the
   [End-of-period check](#end-of-period-check). Click one to see its comparison and its corrections; click again to
   see them all.
2. The corrections, tagged `gap_fix`, are **selected by default**: untick those you don't want, then click
   **Continue**.
3. In the editor, enter the **cost per share** of each position marked *cost to enter*: the bank's website shows each
   holding's average purchase price. **Save All** waits for it.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="Align with the bank, with the point cards above the gap_fix corrections" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

The step opens **only when there is something to show**, usually not after a yearly import that overlaps the previous
one. History you entered by hand counts: only the difference is proposed. If the comparison fails, you can
**Continue** without corrections.

??? info "Trades made but not yet paid"

    LibreFolio records a trade on the day you made it, while the bank's balance changes only when the trade is paid.
    So each comparison counts the imported trades already made but not yet paid on that day.

### 📅 If your cash statement starts later {: #cash-statement-starts-later }

The starting point still falls on the day before the securities export, and takes the balance your cash statement
starts from.

- A trade made before the cash statement starts, and paid inside it, is imported as usual, on the day you made it.
- A trade already paid before the cash statement starts cannot be imported one by one: a notice lists it, and its
  money is already in the starting balance. Its shares too, when your files prove the holding; otherwise check that
  security on the bank's website ([Limits](#limits)).

To have every trade imported on its own day, export the cash statement from the day before the securities export.

### ✅ End-of-period check {: #end-of-period-check }

The last card compares your cash with the statement's balance at the end of the **earlier** of two days: the end of
the last securities period, and the last day the cash statement covers. It reads **Matches** or **Does not match**.

It is **never corrected**: your next import brings the trades of the last days. If it does not match, add by hand the
movement the import left out (see the set's detail in **Parse**).

---

## 🕳️ Gaps between securities exports {: #gaps }

A **gap** is a period that no securities export covers while the cash statement shows trades in it: you skipped more
than a year, or left a hole between two exports. Without quantities, those trades cannot be rebuilt:

- the gap's deposits, withdrawals, taxes, fees and interest are imported with their own date;
- its trades are summarised in the **After the gap** corrections;
- securities bought or sold in the gap must be checked on the bank's website and fixed by hand.

The set's card warns you about such a hole: if the bank still has that period, export it and upload it with the
others.

---

## ⚠️ Limits {: #limits }

- **Securities that never show up**: a position is proven only by a dividend, a demerger's old line, or a sale of more
  shares than you bought. A security that did not move and paid nothing cannot be seen: check your positions on the
  bank's website and add the missing ones by hand.
- **Invested capital**: a negative position correction, or a demerger's old line, removes shares without lowering
  your invested capital.
- **No going back in time**: a securities export older than the history LibreFolio holds for the broker is not
  imported; the set's card says so.
- **A foreign price close to the euro**: when the two currencies are close, quantity × price can look like a euro
  amount, and the trade is split with a wrong fee. Check the fee of such trades.
- **A withdrawal with its tax does not merge into a transfer**: unlink the tax first, then merge
  ([Linked charges in the workspace](../bulk-workspace.md#bulk-linked-charges)).
- **Earlier corrections**: if a new set covers the date of a `gap_fix` correction imported before, delete that
  correction after the import, as the card asks, or the cash counts twice.

## 🔗 Developer Reference

→ [Danske Bank Importer (developer reference)](../../../developer/backend/brim/danske_bank.md)
