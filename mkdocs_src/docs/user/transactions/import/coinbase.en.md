# <img src="https://www.coinbase.com/favicon.ico" alt=""> Coinbase

!!! info "Beta"

    This plugin is in **Beta** — tested with sample files but edge cases may exist.

## 📥 How to Export

To export your transaction statement from Coinbase:

1. Log in to your [Coinbase account](https://www.coinbase.com).
2. Click on your profile picture in the top-right corner, then select **Taxes** or **Statements**.
3. Under the **Reports** section, locate **Transaction History**.
4. Click **Generate Report**, select **CSV** as the file type, and choose the desired date range.
5. Once the report is ready, download the CSV file to your computer.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <!-- [Screenshot Placeholder: Coinbase Taxes/Reports - Generate Transaction History CSV report] -->
</div>

## ⚠️ Common Pitfalls

!!! warning "Incorrect Report Type"

    Make sure you download the **Transaction History** report. Other reports (like Tax Statements, Balance Summaries, or specific Asset Ledger reports) are structured differently and will not be parsed correctly.

!!! warning "USD/EUR Conversions"

    The Coinbase parser processes crypto trades, buys, sells, and fees. Ensure your account display currency matches your main LibreFolio portfolio currency to avoid FX discrepancies.

## 📝 Notes

- Imports buys, sells, conversions (as a buy of the target asset) and rewards. **Send** and **Receive** rows are skipped:
  they are transfers between wallets, not trades. A fee in the `Fees and/or Spread` column becomes a separate **Fee**
  transaction next to its row.
- **Staking income, rewards income and learning rewards** are imported as **Reward** transactions: the units you received,
  with no cash, at the value Coinbase gives them in the `Subtotal` column (the value of one unit is `Subtotal` ÷ quantity).
  That value is both their purchase cost and your income.
- The currency of each row is the one in the `Price Currency` column (EUR if it is empty); the symbols €, $ and £ are
  removed from the amounts.

??? info "Data from an earlier version"

    Rewards imported by an earlier version are **Adjustment** transactions. Importing their file again marks each
    reward as a likely duplicate of that row, and leaves it unselected: nothing is counted twice.

## ⚠️ Limits {: #limits }

- **The fee counts twice.** The amount of a buy or a sell is the `Total (inclusive of fees and/or spread)` column, which already includes the fee, and the `Fees and/or Spread` column is also imported as a separate **Fee** row. The importer does not link the two, so your cash ends up lower than Coinbase's by the sum of those fees. After the import, either delete the **Fee** rows, or set each trade's amount to its `Subtotal` and keep the fee, [linked to the trade](../form.md#linked-charges).

## 🔗 Developer Reference

→ [Coinbase Provider — Implementation Details](../../../developer/backend/brim/providers_list.md)
