# 🔌 Provider FX

LibreFolio scarica i tassi di cambio dalle banche centrali, gratuitamente. La maggior parte non richiede una chiave API; Banxico e la Banca di Corea ne richiedono una gratuita, che un amministratore imposta nelle impostazioni del plugin. Una coppia di valute può avere più sorgenti in ordine di priorità: se la prima fallisce durante una sincronizzazione, subentra la successiva.

<div class="grid cards" style="margin-top: 1.5rem; margin-bottom: 2rem;">
    <a href="ecb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.ecb.europa.eu/favicon-32.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon ECB">
            <span class="card-title" style="margin: 0;">Banca centrale europea (ECB)</span>
        </div>
        <span class="card-desc">Tassi di cambio di riferimento giornalieri della Banca centrale europea, valuta di base EUR.</span>
    </a>
    <a href="fed/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://fred.stlouisfed.org/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon FED">
            <span class="card-title" style="margin: 0;">Federal Reserve (FED)</span>
        </div>
        <span class="card-desc">Tassi di cambio del database FRED, valuta di base USD.</span>
    </a>
    <a href="boe/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bankofengland.co.uk/favicon.svg?ver=2c06d" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon BOE">
            <span class="card-title" style="margin: 0;">Banca d'Inghilterra (BOE)</span>
        </div>
        <span class="card-desc">Tassi di riferimento giornalieri della Banca d'Inghilterra, valuta di base GBP.</span>
    </a>
    <a href="snb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://data.snb.ch/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon SNB">
            <span class="card-title" style="margin: 0;">Banca nazionale svizzera (SNB)</span>
        </div>
        <span class="card-desc">Tassi medi mensili stabili del franco svizzero dalla Banca nazionale svizzera, valuta di base CHF.</span>
    </a>
    <a href="bdi/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="../../../../static/icons/fx/bdi.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon BDI">
            <span class="card-title" style="margin: 0;">Banca d'Italia (BDI)</span>
        </div>
        <span class="card-desc">Circa 150 valute contro EUR: quasi ogni valuta del mondo in un solo passaggio all'euro.</span>
    </a>
    <a href="bcb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bcb.gov.br/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon BCB">
            <span class="card-title" style="margin: 0;">Banca centrale del Brasile (BCB)</span>
        </div>
        <span class="card-desc">Circa 150 valute contro l'USD, oltre al real brasiliano, dal bollettino di chiusura PTAX.</span>
    </a>
    <a href="norges/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.norges-bank.no/Static/Favicons/favicon-32x32.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon NORGES">
            <span class="card-title" style="margin: 0;">Norges Bank (NORGES)</span>
        </div>
        <span class="card-desc">Circa 35 valute contro NOK, tra cui BDT, PKR, VND e MMK.</span>
    </a>
    <a href="nbu/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://bank.gov.ua/frontend/icon/favicon-32x32.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon NBU">
            <span class="card-title" style="margin: 0;">Banca nazionale dell'Ucraina (NBU)</span>
        </div>
        <span class="card-desc">Tassi ufficiali di circa 40 valute contro UAH, tra cui KZT, GEL, AZN ed EGP.</span>
    </a>
    <a href="boc/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bankofcanada.ca/wp-content/themes/ews-build-2024/img/favicon/favicon-32x32.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon BOC">
            <span class="card-title" style="margin: 0;">Banca del Canada (BOC)</span>
        </div>
        <span class="card-desc">Medie giornaliere di circa 24 valute contro CAD, tra cui PEN, dal 2017.</span>
    </a>
    <a href="banxico/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.banxico.org.mx/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon BANXICO">
            <span class="card-title" style="margin: 0;">Banca del Messico (BANXICO)</span>
        </div>
        <span class="card-desc">Il FIX ufficiale del dollaro statunitense contro MXN dal 1991, oltre a EUR, JPY, GBP, CNY e SDR. Richiede un token API gratuito.</span>
    </a>
    <a href="cnb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.cnb.cz/export/system/modules/org.opencms.apollo/resources/img/favicon_120.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon CNB">
            <span class="card-title" style="margin: 0;">Banca nazionale ceca (CNB)</span>
        </div>
        <span class="card-desc">Il fixing della Banca nazionale ceca di 30 valute contro CZK, dal 1991.</span>
    </a>
    <a href="sarb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.resbank.co.za/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon SARB">
            <span class="card-title" style="margin: 0;">Banca centrale sudafricana (SARB)</span>
        </div>
        <span class="card-desc">25 valute contro ZAR dal 2010, tra cui BWP, KES, MWK, MZN e ZMW.</span>
    </a>
    <a href="bok/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://ecos.bok.or.kr/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon BOK">
            <span class="card-title" style="margin: 0;">Banca di Corea (BOK)</span>
        </div>
        <span class="card-desc">43 valute contro KRW, tra cui TWD, KZT, MNT, VND, PKR e BDT. Richiede una chiave API gratuita.</span>
    </a>
    <a href="bcrp/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://estadisticas.bcrp.gob.pe/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon BCRP">
            <span class="card-title" style="margin: 0;">Banca centrale di riserva del Perù (BCRP)</span>
        </div>
        <span class="card-desc">Il tasso interbancario del dollaro statunitense contro PEN, dal 1997.</span>
    </a>
    <a href="trm/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.superfinanciera.gov.co/info/superfinancierav8/web/portal/img/favicon.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon TRM">
            <span class="card-title" style="margin: 0;">TRM Colombia (TRM)</span>
        </div>
        <span class="card-desc">Il tasso ufficiale del dollaro della Colombia contro COP, un valore per ogni giorno, dal 1991.</span>
    </a>
    <a href="cbc/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://cpx.cbc.gov.tw/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon CBC">
            <span class="card-title" style="margin: 0;">Banca centrale della Repubblica di Cina (Taiwan) (CBC)</span>
        </div>
        <span class="card-desc">Il tasso interbancario di chiusura del dollaro statunitense contro TWD, nello stesso giorno, dal 2008.</span>
    </a>
    <a href="cbn/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.cbn.gov.ng/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon CBN">
            <span class="card-title" style="margin: 0;">Banca centrale della Nigeria (CBN)</span>
        </div>
        <span class="card-desc">Il tasso centrale di 12 valute contro NGN, tra cui il franco CFA dell'Africa occidentale, dal 2001.</span>
    </a>
    <a href="cbk/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.centralbank.go.ke/wp-content/uploads/2016/09/NewLogoCBK-150x150.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon CBK">
            <span class="card-title" style="margin: 0;">Banca centrale del Kenya (CBK)</span>
        </div>
        <span class="card-desc">21 valute contro KES, tra cui UGX, TZS, RWF e BIF, dal 2004.</span>
    </a>
    <a href="rbi/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.rbi.org.in/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon RBI">
            <span class="card-title" style="margin: 0;">Banca di riserva dell'India (RBI)</span>
        </div>
        <span class="card-desc">Il tasso di riferimento FBIL di 7 valute contro INR, dal 1998, con un'interruzione dal 2018 al 2022.</span>
    </a>
    <a href="bog/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bog.gov.gh/wp-content/uploads/2020/08/logo-150x150.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon BOG">
            <span class="card-title" style="margin: 0;">Banca del Ghana (BOG)</span>
        </div>
        <span class="card-desc">Il tasso medio interbancario di 17 valute contro GHS, tra cui NGN, XOF, GMD e SLE, dal 2020.</span>
    </a>
    <a href="bnr/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bnr.ro/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon BNR">
            <span class="card-title" style="margin: 0;">Banca nazionale della Romania (BNR)</span>
        </div>
        <span class="card-desc">Tassi di riferimento di 39 valute contro RON dal 2005, tra cui MDL, UAH, RSD, EGP e AED.</span>
    </a>
    <a href="boi/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.boi.org.il/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon BOI">
            <span class="card-title" style="margin: 0;">Banca d'Israele (BOI)</span>
        </div>
        <span class="card-desc">I tassi rappresentativi di 13 valute contro ILS dal 1986, tra cui JOD ed EGP.</span>
    </a>
    <a href="nbp/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://nbp.pl/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon NBP">
            <span class="card-title" style="margin: 0;">Banca nazionale polacca (NBP)</span>
        </div>
        <span class="card-desc">148 valute contro PLN dal 2002: 32 giornaliere e 116 settimanali, la maggior parte delle valute dell'Africa, dell'Asia e dell'America Latina.</span>
    </a>
    <a href="bcra/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bcra.gob.ar/wp-content/uploads/cropped-favicon-bcra-192x192.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="favicon BCRA">
            <span class="card-title" style="margin: 0;">Banca centrale della Repubblica Argentina (BCRA)</span>
        </div>
        <span class="card-desc">33 valute contro ARS dal 2002; il dollaro statunitense è il tasso di riferimento ufficiale (Com. A 3500).</span>
    </a>
    <a href="../../../community/contribute/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
     <div style="display: flex; align-items: center; gap: 0.75rem;">
     <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="color: var(--md-accent-fg-color);"><path d="M15.39 4.39a1 1 0 0 0 1.68-.474 2.5 2.5 0 1 1 3.014 3.015 1 1 0 0 0-.474 1.68l1.683 1.682a2.414 2.414 0 0 1 0 3.414L19.61 15.39a1 1 0 0 1-1.68-.474 2.5 2.5 0 1 0-3.014 3.015 1 1 0 0 1 .474 1.68l-1.683 1.682a2.414 2.414 0 0 1-3.414 0L8.61 19.61a1 1 0 0 0-1.68.474 2.5 2.5 0 1 1-3.014-3.015 1 1 0 0 0 .474-1.68l-1.683-1.682a2.414 2.414 0 0 1 0-3.414L4.39 8.61a1 1 0 0 1 1.68.474 2.5 2.5 0 1 0 3.014-3.015 1 1 0 0 1-.474-1.68l1.683-1.682a2.414 2.414 0 0 1 3.414 0z"/></svg>
     <span class="card-title" style="margin: 0;">Richiedi un nuovo plugin</span>
     </div>
     <span class="card-desc">Manca la tua fonte di tassi di cambio? Richiedi un nuovo plugin o contribuisci al codice!</span>
    </a>
    </div>

## 📊 Confronto tra provider

Ogni banca centrale quota le altre valute rispetto alla propria, la **valuta di base**.

| <span style="min-width: 320px;">Provider</span> | Valuta di base | <span style="min-width: 220px;">Frequenza di aggiornamento</span> | Utile per |
|:---|:---:|:---|:---|
| <img src="https://www.ecb.europa.eu/favicon-32.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **ECB** (Banca centrale europea) | EUR 🇪🇺 | Giornaliero, intorno alle 16:00 CET nei giorni lavorativi della Banca centrale europea | Coppie con l'euro e principali valute mondiali |
| <img src="https://fred.stlouisfed.org/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **FED** (Federal Reserve FRED) | USD 🇺🇸 | Giornaliero, nei giorni lavorativi statunitensi | Coppie con il dollaro statunitense |
| <img src="https://www.bankofengland.co.uk/favicon.svg?ver=2c06d" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOE** (Banca d'Inghilterra) | GBP 🇬🇧 | Giornaliero, nei giorni lavorativi del Regno Unito | Coppie con la sterlina |
| <img src="https://data.snb.ch/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **SNB** (Banca nazionale svizzera) | CHF 🇨🇭 | Medie mensili, un valore al mese | Coppie con il franco svizzero, quando basta un tasso mensile |
| <img src="../../../../static/icons/fx/bdi.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BDI** (Banca d'Italia) | EUR 🇪🇺 | Giornaliero, nei giorni lavorativi italiani | Quasi qualsiasi valuta verso l'euro in un solo passaggio |
| <img src="https://www.bcb.gov.br/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BCB** (Banca centrale del Brasile) | USD 🇺🇸 | Giornaliero, nei giorni lavorativi brasiliani | Quasi qualsiasi valuta verso il dollaro statunitense, e BRL |
| <img src="https://www.norges-bank.no/Static/Favicons/favicon-32x32.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **NORGES** (Norges Bank) | NOK 🇳🇴 | Giornaliero, intorno alle 16:00 CET nei giorni lavorativi norvegesi | Valute asiatiche che la Banca centrale europea non pubblica (BDT, PKR, VND, MMK) |
| <img src="https://bank.gov.ua/frontend/icon/favicon-32x32.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **NBU** (Banca nazionale dell'Ucraina) | UAH 🇺🇦 | Ogni giorno, fine settimana inclusi (ogni tasso valido dal giorno successivo alla sua fissazione) | Asia centrale, Caucaso, Europa orientale, Nord Africa |
| <img src="https://www.bankofcanada.ca/wp-content/themes/ews-build-2024/img/favicon/favicon-32x32.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOC** (Banca del Canada) | CAD 🇨🇦 | Giornaliero, entro le 16:30 ET nei giorni lavorativi canadesi | Coppie con il dollaro canadese, una seconda fonte per le Americhe (PEN) |
| <img src="https://www.banxico.org.mx/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BANXICO** (Banca del Messico) | MXN 🇲🇽 | Giornaliero, il FIX alle 12:00 ora di Città del Messico nei giorni bancari messicani | Il tasso ufficiale del dollaro del Messico (richiede un token gratuito) |
| <img src="https://www.cnb.cz/export/system/modules/org.opencms.apollo/resources/img/favicon_120.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **CNB** (Banca nazionale ceca) | CZK 🇨🇿 | Giornaliero, intorno alle 14:30 nei giorni lavorativi cechi | Coppie con la corona, una lunga storia dal 1991 |
| <img src="https://www.resbank.co.za/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **SARB** (Banca centrale sudafricana) | ZAR 🇿🇦 | Giornaliero, dopo le 10:30 SAST nei giorni lavorativi sudafricani | Africa meridionale e orientale (BWP, MWK, MZN, ZMW) |
| <img src="https://ecos.bok.or.kr/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOK** (Banca di Corea) | KRW 🇰🇷 | Giornaliero, nei giorni lavorativi coreani | Asia e Medio Oriente verso il won (richiede una chiave gratuita) |
| <img src="https://estadisticas.bcrp.gob.pe/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BCRP** (Banca centrale di riserva del Perù) | PEN 🇵🇪 | Pubblicato nei giorni lavorativi peruviani, con un ritardo da uno a tre giorni | Il tasso ufficiale del dollaro del Perù |
| <img src="https://www.superfinanciera.gov.co/info/superfinancierav8/web/portal/img/favicon.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **TRM** (TRM Colombia) | COP 🇨🇴 | Ogni giorno bancario colombiano, il giorno precedente alla validità; un valore per ogni giorno | Il tasso ufficiale del dollaro della Colombia |
| <img src="https://cpx.cbc.gov.tw/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **CBC** (Banca centrale della Repubblica di Cina (Taiwan)) | TWD 🇹🇼 | Ogni giorno lavorativo taiwanese, tra le 16:00 e le 17:00 ora di Taiwan | Il dollaro taiwanese nello stesso giorno |
| <img src="https://www.cbn.gov.ng/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **CBN** (Banca centrale della Nigeria) | NGN 🇳🇬 | Giorni lavorativi nigeriani | Il tasso ufficiale della naira |
| <img src="https://www.centralbank.go.ke/wp-content/uploads/2016/09/NewLogoCBK-150x150.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **CBK** (Banca centrale del Kenya) | KES 🇰🇪 | Giorni lavorativi kenioti | Africa orientale (UGX, TZS, RWF, BIF) |
| <img src="https://www.rbi.org.in/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **RBI** (Banca di riserva dell'India) | INR 🇮🇳 | Giorni lavorativi di Mumbai, intorno alle 13:30 ora dell'India | Il tasso di riferimento della rupia (FBIL) |
| <img src="https://www.bog.gov.gh/wp-content/uploads/2020/08/logo-150x150.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOG** (Banca del Ghana) | GHS 🇬🇭 | Giorni lavorativi ghanesi | Africa occidentale (NGN, XOF, GMD, SLE) |
| <img src="https://www.bnr.ro/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BNR** (Banca nazionale della Romania) | RON 🇷🇴 | Giornaliero, nei giorni lavorativi rumeni | Europa orientale e Medio Oriente (MDL, UAH, RSD, EGP) |
| <img src="https://www.boi.org.il/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOI** (Banca d'Israele) | ILS 🇮🇱 | Giornaliero, nei giorni lavorativi israeliani | Coppie con lo shekel, il dinaro giordano |
| <img src="https://nbp.pl/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **NBP** (Banca nazionale polacca) | PLN 🇵🇱 | Giornaliero per 32 valute; settimanale (di solito il mercoledì) per 116 | Valute rare del mondo, una volta a settimana |
| <img src="https://www.bcra.gob.ar/wp-content/uploads/cropped-favicon-bcra-192x192.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BCRA** (Banca centrale della Repubblica Argentina) | ARS 🇦🇷 | Giornaliero, nei giorni lavorativi argentini | Il tasso di riferimento ufficiale del peso, America Latina |

## 🎯 Come funzionano il routing e il fallback

1. 🛤️ **Percorso diretto**: una banca centrale quota la coppia — ad es. EUR/USD dalla Banca centrale europea.
2. 🔀 **Percorso a catena**: nessuna banca quota la coppia, quindi LibreFolio combina più passaggi — ad es. RON/USD come RON → EUR → USD, entrambi i passaggi dalla Banca centrale europea. Una catena ottiene un tasso solo nei giorni in cui ogni passaggio ne ha uno.
3. 🔄 **Fallback**: con più percorsi, una sincronizzazione li prova in ordine di priorità e usa il primo che funziona.
4. ✍️ **Manuale**: nessun percorso per la tua coppia? Salvala senza un provider e inserisci i tassi manualmente nell'[editor dati](../detail/data-editor.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="add-pair-chain" alt="La finestra Aggiungi nuova coppia di valute per NOK → CHF: il percorso scelto NOK → EUR → CHF al primo posto, poi i percorsi disponibili, diretti e a catena, ciascuno con i suoi provider, e la nota che una catena richiede che ogni passaggio riesca" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Scegli i percorsi quando [aggiungi una coppia](../add-pair.md) e li modifichi in seguito con il pulsante [Provider](../detail/provider.md) della coppia.

!!! warning "SNB: un tasso al mese"

    La SNB pubblica medie mensili, datate al primo giorno di ogni mese. Una coppia che la usa riceve un tasso al mese, e una catena che passa attraverso la SNB ha tassi solo in quei giorni.

## 🔗 Correlati

- 🛠️ **Per gli sviluppatori: [Provider FX](../../../developer/backend/fx/providers/index.md)** — API, serie e formati di quotazione
