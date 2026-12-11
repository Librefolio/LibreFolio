# <img src="https://www.centralbank.go.ke/wp-content/uploads/2016/09/NewLogoCBK-150x150.png" alt="" width="32"> Banca Centrale del Kenya (CBK)

Il provider **Banca Centrale del Kenya (CBK)** recupera i tassi di cambio giornalieri pubblicati dalla banca centrale keniota, quotati contro lo scellino keniota (KES), con uno storico che risale al 2004. Oltre alle valute principali, fornisce gli scellini di Uganda e Tanzania e i franchi di Ruanda e Burundi.

## 📊 Funzionalità

- ✅ **Prezzo corrente**: tasso giornaliero, giorni lavorativi kenioti
- ✅ **Storico**: giornaliero dal 2 novembre 2004
- ❌ **Ricerca**: nessuna ricerca di asset (solo tassi di cambio)

## 🔧 Specifiche

- **Valuta di base**: KES 🇰🇪
- **Frequenza di aggiornamento**: ogni giorno lavorativo keniota
- **Chiave API**: non richiesta

## 💰 Valute supportate

Un elenco fisso di 21 valute, tutte contro KES:

- **Principali**: USD 🇺🇸, EUR 🇪🇺, GBP 🇬🇧, JPY 🇯🇵, CHF 🇨🇭, CAD 🇨🇦, AUD 🇦🇺
- **Nordiche**: SEK 🇸🇪, NOK 🇳🇴, DKK 🇩🇰
- **Asia e Medio Oriente**: CNY 🇨🇳, HKD 🇭🇰, SGD 🇸🇬, INR 🇮🇳, SAR 🇸🇦, AED 🇦🇪
- **Africa**: ZAR 🇿🇦, UGX 🇺🇬, TZS 🇹🇿, RWF 🇷🇼, BIF 🇧🇮

## 📝 Note importanti

- **Formato delle quotazioni**: la maggior parte dei tassi è espressa in scellini per un’unità di valuta estera (ad es. 1 USD = 129,99 KES il 19 novembre 2026); lo yen è quotato per 100 yen; gli scellini ugandesi e tanzaniani e i franchi ruandesi e burundesi sono quotati al contrario, in unità per uno scellino keniota (1 KES = 32,27 UGX). LibreFolio normalizza il tasso dietro le quinte.
- **Il metodo è cambiato a gennaio 2024**: dal 5 gennaio 2024 il tasso è una media ponderata delle contrattazioni tra le banche; prima era la media dei tassi di acquisto e vendita dei principali dealer all'apertura. Un grafico su quella data può mostrare un piccolo salto.
- **Due decimali**: dal 2026 la banca pubblica due decimali. Per una valuta di scarso valore rispetto allo scellino questo è grossolano: la rupia indiana vale 1,39 KES, quindi ogni passo è di circa lo 0,7%.
- **Fonte non documentata**: i tassi provengono dai dati alla base delle pagine web della banca, che non sono documentati e possono cambiare senza preavviso. Se cambiano, l'aggiornamento fallisce con un errore chiaro invece di memorizzare valori errati. I percorsi che utilizzano CBK lo segnalano con una nota ⚠️.
- **Dati irregolari**: in alcuni giorni la banca elenca una valuta due volte con due tassi diversi. LibreFolio esclude quel giorno per quella valuta invece di indovinare. Alcune righe vecchie riportano i tassi di un altro giorno (due risalenti a prima del novembre 2004 e una datata domenica del 2015): anche queste vengono escluse da LibreFolio.
- **Fonte e condizioni**: sul sito della banca non sono state trovate condizioni d'uso. LibreFolio scarica i tassi solo per la tua istanza. La descrizione del provider indica la fonte: «Fonte: Central Bank of Kenya».
