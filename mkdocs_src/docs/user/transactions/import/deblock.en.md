# <img src="https://www.deblock.com/favicon.ico" alt=""> Deblock

!!! warning "Alpha — built with a user, being refined"

    This plugin is a **first version**, built with a user who shared the real export's structure and is helping us refine it. Check every imported row; any report helps us improve it or the guide on how to obtain the export.

Deblock gives you an account with an IBAN and, beside it, a self-custody crypto wallet. In LibreFolio the two are **one broker**: create a single Deblock broker and import its files there.

## 📥 How to Export {: #export }

LibreFolio reads Deblock's **crypto transactions** export: a **CSV** file covering one month, available once that month is closed. Download the file of each month you want and upload it in LibreFolio. For the step-by-step import flow, see the **[Import Guide](how-to/index.md)**.

LibreFolio recognises the file by its columns (`External ID`, `Transaction Timestamp`, `Timezone`, `Transaction Type`, `Transaction Description`, `Amount Sent`, `Currency Sent`, `Amount Received`, `Currency Received`, `Processing Fee Amount`…), not by its name.

## 📝 What is imported {: #imported }

| Row in the file (`Transaction Type` / `Transaction Description`) | In LibreFolio |
|---|---|
| `Deposit` / `crypto transfer in` — coins received from another wallet | An incoming **Adjustment** of the coin: the quantity received, with no cash. |
| `Trade` / `onramp` — euros (or another currency) sent, a coin received | A **Buy** of the coin: the quantity is `Amount Received`, the cash is `Amount Sent`, both as written in the file. |
| The `Processing Fee` and the `Gas Fee` of an `onramp`, in the currency paid | A **Fee** each, linked to the buy of the same row. |

Each transaction's description ends with the row's `External ID`, so you can find it in the file.

The rows name the coin by its ticker only (`BTC`, `ETH`, `SOL`…): LibreFolio matches it to an asset of your library when exactly one fits; otherwise you pick it in the **Resolve Assets** panel (see [Asset Mapping](index.md#asset-mapping)).

## 🚧 Not imported yet {: #not-yet }

The plugin reads only what has been seen in a real Deblock export so far. These rows are **left out**:

- withdrawals (for example `Withdrawal` / `crypto transfer out`: coins sent to another wallet);
- sales of a coin back to euros;
- staking through Kamino;
- precious metals, or a currency received instead of a coin;
- a fee paid in another currency than the buy (in a coin, for example), or a fee on a deposit: here the **whole row** is left out, the buy included;
- any other type of row.

They are listed in the import warnings, in an amber warning with the rows from the file and a link to open an issue on GitHub. Please do: with a real (anonymised) file we can add them. Meanwhile, add them by hand.

## 🕛 Dates {: #dates }

The file writes each moment in UTC (for example `2026-10-01T22:05:00Z`), and its `Timezone` column names the time zone of the export. LibreFolio books the row on the **day of that moment in that time zone**: with `Europe/Paris`, the example above is 2 October; with `UTC`, it is 1 October.

A row whose `Timezone` is empty or unknown to LibreFolio (it never guesses one), or whose day is after today, is not imported: it is listed in the second amber warning, the one for rows that cannot be read.

## 🔢 Numbers {: #numbers }

The file's decimal separator has not been confirmed yet: LibreFolio supposes a **dot** (`100.00`). An amount with a comma, a space or a currency sign in it is not guessed: the row is listed among the rows that cannot be read, with the same link to open an issue. If your file writes `100,00`, please report it.

## 📝 Notes {: #notes }

- The plugin was built from the columns and the row types of one real monthly export, without its numbers: the first real file may show something new, and unusual rows may not be covered yet.
- Something is off? Please [open an issue](https://github.com/Librefolio/LibreFolio/issues) with an anonymised example file.

## 🔗 Developer Reference {: #developer-reference }

→ [Deblock Provider — Implementation Details](../../../developer/backend/brim/providers_list.md)
