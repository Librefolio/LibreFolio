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

    The BRIM parser skips a row with an empty **Action** without a message, and leaves out a row with an unknown **Action** or an invalid date, listing it in a warning with a link to open an issue on GitHub. Do not manually edit the export.

## 📝 Notes

- Supports US-formatted CSV parameters (MM/DD/YYYY date structures and USD currency listings).
- Parses buy/sell transactions, dividend payments, reinvestments (the cash and the shares rows of a reinvested dividend), and credit interest.
- **Wire Funds**, **MoneyLink Transfer** and **Internal Transfer** become a deposit or a withdrawal depending on the sign of the **Amount**; **Wire Sent** is a withdrawal.
- **Advisor Fee** and **ADR Mgmt Fee** become fees; **Foreign Tax Paid** becomes a tax.
- A dividend row with no ticker (for example from a money-market fund) is imported as interest, with a warning.
- Corporate actions (Stock Split, Reverse Split, Stock Merger, Name Change, Spin-Off, Journaled Shares, Conversion, Stock Div Dist) are imported as adjustments tagged `corporate-action`; a row with quantity 0 is left out and listed in the same kind of warning.
- A non-zero **Fees & Comm** value is a **Fee** row [linked to its operation](../form.md#linked-charges). The amount
  of the operation is without it: with the fee it gives the **Amount** of the file.

??? info "Data from an earlier version"

    A buy or a sell may include its commission in the amount and also have a **Fee** row for it, so the commission
    counts twice. Delete those transactions and import the file again.

## 🔗 Developer Reference

→ [Charles Schwab Provider — Implementation Details](../../../developer/backend/brim/providers_list.md)
