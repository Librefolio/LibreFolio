# 🕰️ Before your account export {: #before-your-account-export }

Your securities list can reach back further than your account list: the bank gives about two years of account movements, but the securities list goes back to the day your dossier opened. LibreFolio imports those older securities rows too, so your positions and your coupons are complete.

## 📥 What you get

A securities row with money in a period no account file covers (a purchase, a coupon, a redemption, a matured bond) is imported **with its own cash**, and its description ends with **[senza estratto conto]**.

- A **purchase** gets a **Deposit** of the same amount, on the same day, placed before the **Buy**.
- A **redemption** or a **matured bond** gets a **Withdrawal** of the same amount, after the **Sell**.
- A **coupon** is imported net, as the file shows it, with no extra row.

An info notice tells you how many rows were imported this way. The starting balance of your account export then corrects the rest.

!!! example "A purchase before the account export"

    Your securities list starts on 10/03/2023 with the purchase of BTP Demo 2030 for 5,000.00 EUR. Your account list starts on 01/01/2025. LibreFolio imports a **Deposit** of 5,000.00 EUR and a **Buy** of 5,000.00 EUR on 10/03/2023: the cash never goes below zero, and your position exists from that day.

!!! warning "Those Deposits and Withdrawals are not your real cash"

    They only make each trade balance. Your salary, bills and transfers of those years are not in the list, so the cash of that period is not the one of your bank.

## 📂 Only the securities file

The account file is optional. With the securities file alone, every row with money is imported this way, and a notice says that no account export was uploaded. You can add the account file later: see [A second import](#second-import).

## 🧮 A starting balance worked out for you {: #a-starting-balance-worked-out-for-you }

The Excel export states your **Saldo Iniziale**; the CSV does not. When a CSV starts **before** the first balance of your Excel file, LibreFolio works out the balance of the day before the CSV starts: the Excel balance, less what the account rows in between moved. A warning shows the figure and the two dates, so you can compare it with your bank statement.

Days that no account file covers between the two (a weekend, a month you did not download) count as days with no movement. The warning names them. If the bank moved money on those days, the figure is wrong: download the missing period.

## 🔁 A second import {: #second-import }

- **Rows already imported with the account** are shown in the review table but never selected: they fall on days an earlier import already holds. A notice counts them.
- **An older account file added later** can cover days whose rows were imported without an account. A warning says how many and for which period: delete this broker's transactions and import all its files again together.

??? info "Data from an earlier version"

    If you imported Crédit Agricole with an earlier version and want the history before your account export, delete this broker's Crédit Agricole transactions and import again.

<nav class="lf-step-nav" markdown>
[← Export from the bank](export-from-the-bank.md){ .lf-step-nav__prev }
[Upload the set →](index.md#upload-the-set){ .lf-step-nav__next }
</nav>
