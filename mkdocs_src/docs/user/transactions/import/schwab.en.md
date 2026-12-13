# <img src="https://www.schwab.com/favicon.ico" alt=""> Charles Schwab

!!! info "Beta"

    This plugin is in **Beta** — tested with sample files but edge cases may exist.

## 📥 How to Export

To export your transaction history from Charles Schwab:

1. Log in to your [Charles Schwab Client Portal](https://www.schwab.com).
2. Go to the **Accounts** tab and select **History**.
3. Select the account you want to export (if you have multiple accounts).
4. Select the desired date range.
5. Click the **Export** link (usually located in the top-right corner of the transaction table) and select **CSV**.
6. Save the file to your computer.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <!-- [Screenshot Placeholder: Charles Schwab Portal - History tab and Export link] -->
</div>

## ⚠️ Common Pitfalls

!!! warning "Do Not Modify Headers"

    The BRIM parser skips a row with an empty **Action** without a message, and skips a row with an unknown **Action** or an invalid date with a warning. Do not manually edit the export.

## 📝 Notes

- Supports US-formatted CSV parameters (MM/DD/YYYY date structures and USD currency listings).
- Parses buy/sell transactions, dividend payments, reinvestments (the cash and the shares rows of a reinvested dividend), and credit interest.
- **Wire Funds**, **MoneyLink Transfer** and **Internal Transfer** become a deposit or a withdrawal depending on the sign of the **Amount**; **Wire Sent** is a withdrawal.
- **Advisor Fee** and **ADR Mgmt Fee** become fees; **Foreign Tax Paid** becomes a tax.
- A dividend row with no ticker (for example from a money-market fund) is imported as interest, with a warning.
- Corporate actions (Stock Split, Reverse Split, Stock Merger, Name Change, Spin-Off, Journaled Shares, Conversion, Stock Div Dist) are imported as adjustments tagged `corporate-action`; a row with quantity 0 is skipped with a warning.
- A non-zero **Fees & Comm** value is imported as a separate fee row.

## ⚠️ Limits {: #limits }

- **The commission counts twice.** The **Amount** of a buy or a sell already includes the **Fees & Comm** value, and that value is also imported as a separate **Fee** row. Until LibreFolio links the two, your cash ends up lower than Schwab's by the sum of those commissions. After the import, either delete the **Fee** rows, or take the commission out of each trade's amount and keep the fee, [linked to the trade](../form.md#linked-charges).

## 🔗 Developer Reference

→ [Charles Schwab Provider — Implementation Details](../../../developer/backend/brim/providers_list.md)
