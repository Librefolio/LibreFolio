# 🔌 Fournisseurs FX

LibreFolio télécharge gratuitement les taux de change auprès des banques centrales. La plupart ne nécessitent pas de clé API ; Banxico et la Banque de Corée en demandent une gratuite, qu'un administrateur définit dans les paramètres du plugin. Une paire de devises peut avoir plusieurs sources par ordre de priorité : si la première échoue lors d'une synchronisation, la suivante prend le relais.

<div class="grid cards" style="margin-top: 1.5rem; margin-bottom: 2rem;">
    <a href="ecb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.ecb.europa.eu/favicon-32.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône ECB">
            <span class="card-title" style="margin: 0;">Banque centrale européenne (ECB)</span>
        </div>
        <span class="card-desc">Taux de change de référence quotidiens de la Banque centrale européenne, devise de base EUR.</span>
    </a>
    <a href="fed/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://fred.stlouisfed.org/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône FED">
            <span class="card-title" style="margin: 0;">Réserve fédérale (FED)</span>
        </div>
        <span class="card-desc">Taux de change de la base de données FRED, devise de base USD.</span>
    </a>
    <a href="boe/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bankofengland.co.uk/favicon.svg?ver=2c06d" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône BOE">
            <span class="card-title" style="margin: 0;">Banque d'Angleterre (BOE)</span>
        </div>
        <span class="card-desc">Taux de référence quotidiens de la Banque d'Angleterre, devise de base GBP.</span>
    </a>
    <a href="snb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://data.snb.ch/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône SNB">
            <span class="card-title" style="margin: 0;">Banque nationale suisse (SNB)</span>
        </div>
        <span class="card-desc">Taux moyens mensuels stables du franc suisse provenant de la Banque nationale suisse, devise de base CHF.</span>
    </a>
    <a href="bdi/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="../../../../static/icons/fx/bdi.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône BDI">
            <span class="card-title" style="margin: 0;">Banca d'Italia (BDI)</span>
        </div>
        <span class="card-desc">Environ 150 devises contre EUR : presque toutes les devises du monde en une seule étape vers l'euro.</span>
    </a>
    <a href="bcb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bcb.gov.br/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône BCB">
            <span class="card-title" style="margin: 0;">Banque centrale du Brésil (BCB)</span>
        </div>
        <span class="card-desc">Environ 150 devises contre USD, ainsi que le real brésilien, d'après le bulletin de clôture PTAX.</span>
    </a>
    <a href="norges/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.norges-bank.no/Static/Favicons/favicon-32x32.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône NORGES">
            <span class="card-title" style="margin: 0;">Norges Bank (NORGES)</span>
        </div>
        <span class="card-desc">Environ 35 devises contre NOK, dont BDT, PKR, VND et MMK.</span>
    </a>
    <a href="nbu/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://bank.gov.ua/frontend/icon/favicon-32x32.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône NBU">
            <span class="card-title" style="margin: 0;">Banque nationale d'Ukraine (NBU)</span>
        </div>
        <span class="card-desc">Taux officiels d'environ 40 devises contre UAH, dont KZT, GEL, AZN et EGP.</span>
    </a>
    <a href="boc/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bankofcanada.ca/wp-content/themes/ews-build-2024/img/favicon/favicon-32x32.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône BOC">
            <span class="card-title" style="margin: 0;">Banque du Canada (BOC)</span>
        </div>
        <span class="card-desc">Moyennes quotidiennes d'environ 24 devises contre CAD, dont PEN, depuis 2017.</span>
    </a>
    <a href="banxico/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.banxico.org.mx/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône BANXICO">
            <span class="card-title" style="margin: 0;">Banco de México (BANXICO)</span>
        </div>
        <span class="card-desc">Le FIX officiel du dollar américain contre MXN depuis 1991, ainsi que EUR, JPY, GBP, CNY et le SDR. Nécessite un jeton API gratuit.</span>
    </a>
    <a href="cnb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.cnb.cz/export/system/modules/org.opencms.apollo/resources/img/favicon_120.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône CNB">
            <span class="card-title" style="margin: 0;">Banque nationale tchèque (CNB)</span>
        </div>
        <span class="card-desc">Le fixing de la CNB de 30 devises contre CZK, depuis 1991.</span>
    </a>
    <a href="sarb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.resbank.co.za/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône SARB">
            <span class="card-title" style="margin: 0;">Banque de réserve sud-africaine (SARB)</span>
        </div>
        <span class="card-desc">25 devises contre ZAR depuis 2010, dont BWP, KES, MWK, MZN et ZMW.</span>
    </a>
    <a href="bok/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://ecos.bok.or.kr/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône BOK">
            <span class="card-title" style="margin: 0;">Banque de Corée (BOK)</span>
        </div>
        <span class="card-desc">43 devises contre KRW, dont TWD, KZT, MNT, VND, PKR et BDT. Nécessite une clé API gratuite.</span>
    </a>
    <a href="bcrp/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://estadisticas.bcrp.gob.pe/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône BCRP">
            <span class="card-title" style="margin: 0;">Banque centrale de réserve du Pérou (BCRP)</span>
        </div>
        <span class="card-desc">Le taux interbancaire du dollar américain contre PEN, depuis 1997.</span>
    </a>
    <a href="trm/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.superfinanciera.gov.co/info/superfinancierav8/web/portal/img/favicon.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône TRM">
            <span class="card-title" style="margin: 0;">TRM Colombie (TRM)</span>
        </div>
        <span class="card-desc">Le taux officiel du dollar américain en Colombie contre COP, une valeur pour chaque jour, depuis 1991.</span>
    </a>
    <a href="cbc/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://cpx.cbc.gov.tw/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône CBC">
            <span class="card-title" style="margin: 0;">Banque centrale de la République de Chine (Taïwan) (CBC)</span>
        </div>
        <span class="card-desc">Le taux de clôture interbancaire du dollar américain contre TWD, le jour même, depuis 2008.</span>
    </a>
    <a href="cbn/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.cbn.gov.ng/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône CBN">
            <span class="card-title" style="margin: 0;">Banque centrale du Nigeria (CBN)</span>
        </div>
        <span class="card-desc">Le taux central de 12 devises contre NGN, dont le franc CFA ouest-africain, depuis 2001.</span>
    </a>
    <a href="cbk/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.centralbank.go.ke/wp-content/uploads/2016/09/NewLogoCBK-150x150.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône CBK">
            <span class="card-title" style="margin: 0;">Banque centrale du Kenya (CBK)</span>
        </div>
        <span class="card-desc">21 devises contre KES, dont UGX, TZS, RWF et BIF, depuis 2004.</span>
    </a>
    <a href="rbi/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.rbi.org.in/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône RBI">
            <span class="card-title" style="margin: 0;">Banque de réserve de l'Inde (RBI)</span>
        </div>
        <span class="card-desc">Le taux de référence FBIL de 7 devises contre INR, depuis 1998, avec une interruption de 2018 à 2022.</span>
    </a>
    <a href="bog/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bog.gov.gh/wp-content/uploads/2020/08/logo-150x150.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône BOG">
            <span class="card-title" style="margin: 0;">Banque du Ghana (BOG)</span>
        </div>
        <span class="card-desc">Le taux moyen interbancaire de 17 devises contre GHS, dont NGN, XOF, GMD et SLE, depuis 2020.</span>
    </a>
    <a href="bnr/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bnr.ro/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône BNR">
            <span class="card-title" style="margin: 0;">Banque nationale de Roumanie (BNR)</span>
        </div>
        <span class="card-desc">Taux de référence de 39 devises contre RON depuis 2005, dont MDL, UAH, RSD, EGP et AED.</span>
    </a>
    <a href="boi/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.boi.org.il/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône BOI">
            <span class="card-title" style="margin: 0;">Banque d'Israël (BOI)</span>
        </div>
        <span class="card-desc">Les taux représentatifs de 13 devises contre ILS depuis 1986, dont JOD et EGP.</span>
    </a>
    <a href="nbp/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://nbp.pl/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône NBP">
            <span class="card-title" style="margin: 0;">Banque nationale de Pologne (NBP)</span>
        </div>
        <span class="card-desc">148 devises contre PLN depuis 2002 : 32 quotidiennes et 116 hebdomadaires, la plupart des devises d'Afrique, d'Asie et d'Amérique latine.</span>
    </a>
    <a href="bcra/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bcra.gob.ar/wp-content/uploads/cropped-favicon-bcra-192x192.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="icône BCRA">
            <span class="card-title" style="margin: 0;">Banque centrale de la République argentine (BCRA)</span>
        </div>
        <span class="card-desc">33 devises contre ARS depuis 2002 ; le dollar américain est le taux de référence officiel (Com. A 3500).</span>
    </a>
    <a href="../../../community/contribute/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
     <div style="display: flex; align-items: center; gap: 0.75rem;">
     <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="color: var(--md-accent-fg-color);"><path d="M15.39 4.39a1 1 0 0 0 1.68-.474 2.5 2.5 0 1 1 3.014 3.015 1 1 0 0 0-.474 1.68l1.683 1.682a2.414 2.414 0 0 1 0 3.414L19.61 15.39a1 1 0 0 1-1.68-.474 2.5 2.5 0 1 0-3.014 3.015 1 1 0 0 1 .474 1.68l-1.683 1.682a2.414 2.414 0 0 1-3.414 0L8.61 19.61a1 1 0 0 0-1.68.474 2.5 2.5 0 1 1-3.014-3.015 1 1 0 0 0 .474-1.68l-1.683-1.682a2.414 2.414 0 0 1 0-3.414L4.39 8.61a1 1 0 0 1 1.68.474 2.5 2.5 0 1 0 3.014-3.015 1 1 0 0 1-.474-1.68l1.683-1.682a2.414 2.414 0 0 1 3.414 0z"/></svg>
     <span class="card-title" style="margin: 0;">Demander un nouveau plugin</span>
     </div>
     <span class="card-desc">Votre source de taux de change est absente ? Demandez un nouveau plugin ou contribuez au code !</span>
    </a>
    </div>

## 📊 Comparaison des fournisseurs

Chaque banque centrale cote les autres devises contre la sienne, la **devise de base**.

| <span style="min-width: 320px;">Fournisseur</span> | Devise de base | <span style="min-width: 220px;">Fréquence de mise à jour</span> | Idéal pour |
|:---|:---:|:---|:---|
| <img src="https://www.ecb.europa.eu/favicon-32.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **ECB** (Banque centrale européenne) | EUR 🇪🇺 | Quotidien, vers 16:00 CET, les jours ouvrés de la Banque centrale européenne | Paires avec l'euro et les principales devises mondiales |
| <img src="https://fred.stlouisfed.org/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **FED** (Réserve fédérale FRED) | USD 🇺🇸 | Quotidien, les jours ouvrés américains | Paires en dollar américain |
| <img src="https://www.bankofengland.co.uk/favicon.svg?ver=2c06d" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOE** (Banque d'Angleterre) | GBP 🇬🇧 | Quotidien, les jours ouvrés britanniques | Paires en livre sterling |
| <img src="https://data.snb.ch/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **SNB** (Banque nationale suisse) | CHF 🇨🇭 | Moyennes mensuelles, une valeur par mois | Paires en franc suisse, lorsqu'un taux mensuel suffit |
| <img src="../../../../static/icons/fx/bdi.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BDI** (Banca d'Italia) | EUR 🇪🇺 | Quotidien, les jours ouvrés italiens | Presque toutes les devises vers l'euro en une seule étape |
| <img src="https://www.bcb.gov.br/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BCB** (Banque centrale du Brésil) | USD 🇺🇸 | Quotidien, les jours ouvrés brésiliens | Presque toutes les devises vers le dollar américain, et BRL |
| <img src="https://www.norges-bank.no/Static/Favicons/favicon-32x32.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **NORGES** (Norges Bank) | NOK 🇳🇴 | Quotidien, vers 16:00 CET, les jours ouvrés norvégiens | Devises asiatiques non publiées par la Banque centrale européenne (BDT, PKR, VND, MMK) |
| <img src="https://bank.gov.ua/frontend/icon/favicon-32x32.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **NBU** (Banque nationale d'Ukraine) | UAH 🇺🇦 | Chaque jour, week-ends inclus (chaque taux valable à partir du lendemain de sa fixation) | Asie centrale, Caucase, Europe de l'Est, Afrique du Nord |
| <img src="https://www.bankofcanada.ca/wp-content/themes/ews-build-2024/img/favicon/favicon-32x32.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOC** (Banque du Canada) | CAD 🇨🇦 | Quotidien, avant 16:30 ET, les jours ouvrés canadiens | Paires en dollar canadien, une seconde source pour les Amériques (PEN) |
| <img src="https://www.banxico.org.mx/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BANXICO** (Banco de México) | MXN 🇲🇽 | Quotidien, le FIX à 12:00, heure de Mexico, les jours bancaires mexicains | Le taux officiel du dollar américain au Mexique (nécessite un jeton gratuit) |
| <img src="https://www.cnb.cz/export/system/modules/org.opencms.apollo/resources/img/favicon_120.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **CNB** (Banque nationale tchèque) | CZK 🇨🇿 | Quotidien, vers 14:30, les jours ouvrés tchèques | Paires en couronne tchèque, un long historique depuis 1991 |
| <img src="https://www.resbank.co.za/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **SARB** (Banque de réserve sud-africaine) | ZAR 🇿🇦 | Quotidien, après 10:30 SAST, les jours ouvrés sud-africains | Afrique australe et orientale (BWP, MWK, MZN, ZMW) |
| <img src="https://ecos.bok.or.kr/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOK** (Banque de Corée) | KRW 🇰🇷 | Quotidien, les jours ouvrés coréens | L'Asie et le Moyen-Orient vers le won (nécessite une clé gratuite) |
| <img src="https://estadisticas.bcrp.gob.pe/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BCRP** (Banque centrale de réserve du Pérou) | PEN 🇵🇪 | Jours ouvrés péruviens, taux publiés avec un à trois jours de retard | Le taux officiel du dollar américain au Pérou |
| <img src="https://www.superfinanciera.gov.co/info/superfinancierav8/web/portal/img/favicon.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **TRM** (TRM Colombie) | COP 🇨🇴 | Chaque jour bancaire colombien, la veille de sa date de validité ; une valeur pour chaque jour | Le taux officiel du dollar américain en Colombie |
| <img src="https://cpx.cbc.gov.tw/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **CBC** (Banque centrale de la République de Chine (Taïwan)) | TWD 🇹🇼 | Chaque jour ouvré taïwanais, entre 16:00 et 17:00, heure de Taïwan | Le dollar taïwanais le jour même |
| <img src="https://www.cbn.gov.ng/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **CBN** (Banque centrale du Nigeria) | NGN 🇳🇬 | Jours ouvrés nigérians | Le taux officiel du naira |
| <img src="https://www.centralbank.go.ke/wp-content/uploads/2016/09/NewLogoCBK-150x150.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **CBK** (Banque centrale du Kenya) | KES 🇰🇪 | Jours ouvrés kényans | Afrique de l'Est (UGX, TZS, RWF, BIF) |
| <img src="https://www.rbi.org.in/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **RBI** (Banque de réserve de l'Inde) | INR 🇮🇳 | Jours ouvrés de Mumbai, vers 13:30, heure indienne | Le taux de référence de la roupie (FBIL) |
| <img src="https://www.bog.gov.gh/wp-content/uploads/2020/08/logo-150x150.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOG** (Banque du Ghana) | GHS 🇬🇭 | Jours ouvrés ghanéens | Afrique de l'Ouest (NGN, XOF, GMD, SLE) |
| <img src="https://www.bnr.ro/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BNR** (Banque nationale de Roumanie) | RON 🇷🇴 | Quotidien, les jours ouvrés roumains | Europe de l'Est et Moyen-Orient (MDL, UAH, RSD, EGP) |
| <img src="https://www.boi.org.il/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOI** (Banque d'Israël) | ILS 🇮🇱 | Quotidien, les jours ouvrés israéliens | Paires en shekel, le dinar jordanien |
| <img src="https://nbp.pl/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **NBP** (Banque nationale de Pologne) | PLN 🇵🇱 | Quotidien pour 32 devises ; hebdomadaire (généralement le mercredi) pour 116 | Devises rares du monde, une fois par semaine |
| <img src="https://www.bcra.gob.ar/wp-content/uploads/cropped-favicon-bcra-192x192.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BCRA** (Banque centrale de la République argentine) | ARS 🇦🇷 | Quotidien, les jours ouvrés argentins | Le taux de référence officiel du peso, Amérique latine |

## 🎯 Fonctionnement du routage et du fallback

1. 🛤️ **Route directe** : une banque centrale cote la paire — par ex. EUR/USD auprès de la Banque centrale européenne.
2. 🔀 **Route en chaîne** : aucune banque ne cote la paire, LibreFolio combine donc des étapes — par ex. RON/USD comme RON → EUR → USD, les deux étapes provenant de la Banque centrale européenne. Une chaîne n'obtient un taux que les jours où chaque étape en possède un.
3. 🔄 **Fallback** : avec plusieurs routes, une synchronisation les essaie par ordre de priorité et utilise la première qui fonctionne.
4. ✍️ **Manuel** : aucune route pour votre paire ? Enregistrez-la sans fournisseur et saisissez vous-même les taux dans l'[éditeur de données](../detail/data-editor.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="add-pair-chain" alt="La fenêtre Ajouter une nouvelle paire de devises pour NOK → CHF : la route choisie NOK → EUR → CHF en première place, puis les routes disponibles, directes et en chaîne, chacune avec ses fournisseurs, et la note indiquant qu’une chaîne exige que chaque étape réussisse" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Vous choisissez les routes lorsque vous [ajoutez une paire](../add-pair.md), et les modifiez plus tard avec le bouton [Fournisseurs](../detail/provider.md) de la paire.

!!! warning "SNB : un taux par mois"

    La SNB publie des moyennes mensuelles, datées du 1er de chaque mois. Une paire qui l'utilise obtient un
    taux par mois, et une chaîne passant par la SNB n'a de taux que ces jours-là.

## 🔗 Voir aussi

- 🛠️ **Pour les développeurs : [Fournisseurs FX](../../../developer/backend/fx/providers/index.md)** — API, séries et formats de cotation
