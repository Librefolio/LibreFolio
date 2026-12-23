# 📤 Export from the bank {: #export-from-the-bank }

Crédit Agricole shows your operations in two lists, and LibreFolio needs both: the **account movements**, as far back as the bank allows, and the **securities movements**, from the day your dossier opened. Download them as below, then [upload them together](index.md#upload-the-set).

## 💳 Export the account movements

This is the list of your real cash — salary or pension, transfers, bills, taxes, fees, coupons and dividends — for the last **two years**.

!!! tip "Prefer the Excel file"

    **SCARICA EXCEL** adds, above the table, your **Saldo Iniziale** and **Saldo Finale** (the balance at the start and at the end of the period). LibreFolio uses them to start your cash from the right amount and to check it against the bank. The CSV has no balances.

### 📄 Step 1 — Open the movement list

In online banking, open **Conti** in the top menu and choose **Lista movimenti**. If you have several accounts, pick yours in **Seleziona rapporto**.

![Crédit Agricole — home, checking account activity section](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/01C_CA_HomeContiMovimenti.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 🗓️ Step 2 — Choose the period

Click **Ricerca avanzata**, set **Data contabile (Dal)** and **Data contabile (Al)** to the widest window the bank allows (two years), then click **CERCA**.

![Crédit Agricole — account activity list](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/02C_CA_ListaMovimentiConti.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 💾 Step 3 — Download the file

Below the list, click **SCARICA EXCEL** (better) or **SCARICA CSV**, and import the file without opening or editing it.

![Crédit Agricole — account activity export with period warning](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/03C_CA_ExportMovimentiContiConWarning.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

??? warning "✂️ Export in blocks — when the bank shows only the first results"

    When the list says **Stai visualizzando i primi … risultati**, it has been cut and the oldest movements are missing. Export the period in blocks:

    1. Download the block as it is.
    2. Note the date of its **oldest** movement.
    3. Set **Data contabile (Al)** to that date, click **CERCA** and download again.
    4. Repeat until a block reaches the start of your period.

    Upload all the blocks together with the securities file. You can download the same period more than once, and blocks may overlap: a row that is in two files counts once, and when two files cover the same day the one with more rows is used.

## 📂 Export the securities movements

The list of what happened in your securities account: coupons, purchases, fund redemptions, matured bonds and securities transferred in from another dossier.

### 📂 Step 1 — Open the securities movements

Open **Portafoglio** in the top menu and choose **Lista Movimenti**.

![Crédit Agricole — home, selecting the Securities Account section](../../../../static/broker-guides/CreditAgricole/MovimentiSoloTitoli/01_CA_HOME_selezionePagina.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 🗓️ Step 2 — Choose the period

Set **Data Operazione (Dal)** to the **start of your dossier**, and **Data Operazione (Al)** to today: your positions and coupons are then complete.

Operations older than the start of the account export are imported with [their own cash](before-your-account-export.md), since the cash of that time is not in the account list.

![Crédit Agricole — securities activity list with period selector](../../../../static/broker-guides/CreditAgricole/MovimentiSoloTitoli/02_CA_ListaMobimentiPeriodo.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 💾 Step 3 — Download the file

Click **CERCA**, then **SCARICA EXCEL** or **SCARICA CSV**, and import the file as it is.

![Crédit Agricole — securities activity export area](../../../../static/broker-guides/CreditAgricole/MovimentiSoloTitoli/03_CA_ExportZone.jpeg){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

<nav class="lf-step-nav" markdown>
[← Crédit Agricole](index.md){ .lf-step-nav__prev }
[Before your account export →](before-your-account-export.md){ .lf-step-nav__next }
</nav>
