# 🔌 Proveedores de FX

LibreFolio descarga tipos de cambio de bancos centrales de forma gratuita. La mayoría no necesita clave de API; Banxico y el Banco de Corea piden una clave de API gratuita, que un administrador establece en la configuración del plugin. Un par de divisas puede tener varias fuentes en orden de prioridad: si la primera falla durante una sincronización, la siguiente toma el relevo.

<div class="grid cards" style="margin-top: 1.5rem; margin-bottom: 2rem;">
    <a href="ecb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.ecb.europa.eu/favicon-32.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de ECB">
            <span class="card-title" style="margin: 0;">Banco Central Europeo (ECB)</span>
        </div>
        <span class="card-desc">Tipos de cambio de referencia diarios del ECB, moneda base EUR.</span>
    </a>
    <a href="fed/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://fred.stlouisfed.org/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de FED">
            <span class="card-title" style="margin: 0;">Reserva Federal (FED)</span>
        </div>
        <span class="card-desc">Tipos de cambio de la base de datos FRED, moneda base USD.</span>
    </a>
    <a href="boe/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bankofengland.co.uk/favicon.svg?ver=2c06d" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de BOE">
            <span class="card-title" style="margin: 0;">Banco de Inglaterra (BOE)</span>
        </div>
        <span class="card-desc">Tipos de referencia diarios del BOE, moneda base GBP.</span>
    </a>
    <a href="snb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://data.snb.ch/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de SNB">
            <span class="card-title" style="margin: 0;">Banco Nacional Suizo (SNB)</span>
        </div>
        <span class="card-desc">Tipos del franco suizo del SNB, con un promedio mensual estable, moneda base CHF.</span>
    </a>
    <a href="bdi/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="../../../../static/icons/fx/bdi.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de BDI">
            <span class="card-title" style="margin: 0;">Banca d'Italia (BDI)</span>
        </div>
        <span class="card-desc">Unas 150 divisas frente al EUR: casi todas las divisas del mundo en un solo paso al euro.</span>
    </a>
    <a href="bcb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bcb.gov.br/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de BCB">
            <span class="card-title" style="margin: 0;">Banco Central de Brasil (BCB)</span>
        </div>
        <span class="card-desc">Unas 150 divisas frente al USD, y el real brasileño, del boletín de cierre PTAX.</span>
    </a>
    <a href="norges/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.norges-bank.no/Static/Favicons/favicon-32x32.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de NORGES">
            <span class="card-title" style="margin: 0;">Norges Bank (NORGES)</span>
        </div>
        <span class="card-desc">Unas 35 divisas frente al NOK, entre ellas BDT, PKR, VND y MMK.</span>
    </a>
    <a href="nbu/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://bank.gov.ua/frontend/icon/favicon-32x32.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de NBU">
            <span class="card-title" style="margin: 0;">Banco Nacional de Ucrania (NBU)</span>
        </div>
        <span class="card-desc">Tipos oficiales de unas 40 divisas frente al UAH, entre ellas KZT, GEL, AZN y EGP.</span>
    </a>
    <a href="boc/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bankofcanada.ca/wp-content/themes/ews-build-2024/img/favicon/favicon-32x32.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de BOC">
            <span class="card-title" style="margin: 0;">Banco de Canadá (BOC)</span>
        </div>
        <span class="card-desc">Promedios diarios de unas 24 divisas frente al CAD, entre ellas PEN, desde 2017.</span>
    </a>
    <a href="banxico/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.banxico.org.mx/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de BANXICO">
            <span class="card-title" style="margin: 0;">Banco de México (BANXICO)</span>
        </div>
        <span class="card-desc">El FIX oficial del dólar estadounidense frente al MXN desde 1991, y EUR, JPY, GBP, CNY y el SDR. Requiere un token de API gratuito.</span>
    </a>
    <a href="cnb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.cnb.cz/export/system/modules/org.opencms.apollo/resources/img/favicon_120.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de CNB">
            <span class="card-title" style="margin: 0;">Banco Nacional Checo (CNB)</span>
        </div>
        <span class="card-desc">El fixing del CNB de 30 divisas frente al CZK, desde 1991.</span>
    </a>
    <a href="sarb/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.resbank.co.za/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de SARB">
            <span class="card-title" style="margin: 0;">Banco de Reserva de Sudáfrica (SARB)</span>
        </div>
        <span class="card-desc">25 divisas frente al ZAR desde 2010, entre ellas BWP, KES, MWK, MZN y ZMW.</span>
    </a>
    <a href="bok/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://ecos.bok.or.kr/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de BOK">
            <span class="card-title" style="margin: 0;">Banco de Corea (BOK)</span>
        </div>
        <span class="card-desc">43 divisas frente al KRW, entre ellas TWD, KZT, MNT, VND, PKR y BDT. Requiere una clave de API gratuita.</span>
    </a>
    <a href="bcrp/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://estadisticas.bcrp.gob.pe/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de BCRP">
            <span class="card-title" style="margin: 0;">Banco Central de Reserva del Perú (BCRP)</span>
        </div>
        <span class="card-desc">El tipo interbancario del dólar estadounidense frente al PEN, desde 1997.</span>
    </a>
    <a href="trm/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.superfinanciera.gov.co/info/superfinancierav8/web/portal/img/favicon.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de TRM">
            <span class="card-title" style="margin: 0;">TRM Colombia (TRM)</span>
        </div>
        <span class="card-desc">El tipo oficial del dólar de Colombia frente al COP, un valor para cada día, desde 1991.</span>
    </a>
    <a href="cbc/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://cpx.cbc.gov.tw/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de CBC">
            <span class="card-title" style="margin: 0;">Banco Central de la República de China (Taiwán) (CBC)</span>
        </div>
        <span class="card-desc">El tipo de cierre interbancario del dólar estadounidense frente al TWD, el mismo día, desde 2008.</span>
    </a>
    <a href="cbn/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.cbn.gov.ng/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de CBN">
            <span class="card-title" style="margin: 0;">Banco Central de Nigeria (CBN)</span>
        </div>
        <span class="card-desc">El tipo central de 12 divisas frente al NGN, entre ellas el franco CFA de África Occidental, desde 2001.</span>
    </a>
    <a href="cbk/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.centralbank.go.ke/wp-content/uploads/2016/09/NewLogoCBK-150x150.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de CBK">
            <span class="card-title" style="margin: 0;">Banco Central de Kenia (CBK)</span>
        </div>
        <span class="card-desc">21 divisas frente al KES, entre ellas UGX, TZS, RWF y BIF, desde 2004.</span>
    </a>
    <a href="rbi/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.rbi.org.in/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de RBI">
            <span class="card-title" style="margin: 0;">Banco de Reserva de la India (RBI)</span>
        </div>
        <span class="card-desc">El tipo de referencia FBIL de 7 divisas frente al INR, desde 1998, con un vacío de 2018 a 2022.</span>
    </a>
    <a href="bog/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bog.gov.gh/wp-content/uploads/2020/08/logo-150x150.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de BOG">
            <span class="card-title" style="margin: 0;">Banco de Ghana (BOG)</span>
        </div>
        <span class="card-desc">El tipo medio interbancario de 17 divisas frente al GHS, entre ellas NGN, XOF, GMD y SLE, desde 2020.</span>
    </a>
    <a href="bnr/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bnr.ro/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de BNR">
            <span class="card-title" style="margin: 0;">Banco Nacional de Rumanía (BNR)</span>
        </div>
        <span class="card-desc">Tipos de referencia de 39 divisas frente al RON desde 2005, entre ellas MDL, UAH, RSD, EGP y AED.</span>
    </a>
    <a href="boi/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.boi.org.il/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de BOI">
            <span class="card-title" style="margin: 0;">Banco de Israel (BOI)</span>
        </div>
        <span class="card-desc">Los tipos representativos de 13 divisas frente al ILS desde 1986, entre ellas JOD y EGP.</span>
    </a>
    <a href="nbp/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://nbp.pl/favicon.ico" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de NBP">
            <span class="card-title" style="margin: 0;">Banco Nacional de Polonia (NBP)</span>
        </div>
        <span class="card-desc">148 divisas frente al PLN desde 2002: 32 diarias y 116 semanales, la mayoría de las divisas de África, Asia y América Latina.</span>
    </a>
    <a href="bcra/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <img src="https://www.bcra.gob.ar/wp-content/uploads/cropped-favicon-bcra-192x192.png" width="24" height="24" style="object-fit: contain; border-radius: 4px;" alt="Favicon de BCRA">
            <span class="card-title" style="margin: 0;">Banco Central de la República Argentina (BCRA)</span>
        </div>
        <span class="card-desc">33 divisas frente al ARS desde 2002; el dólar estadounidense es el tipo de referencia oficial (Com. A 3500).</span>
    </a>
    <a href="../../../community/contribute/" class="card-link" style="flex-direction: column; align-items: stretch; gap: 0.5rem;">
     <div style="display: flex; align-items: center; gap: 0.75rem;">
     <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="color: var(--md-accent-fg-color);"><path d="M15.39 4.39a1 1 0 0 0 1.68-.474 2.5 2.5 0 1 1 3.014 3.015 1 1 0 0 0-.474 1.68l1.683 1.682a2.414 2.414 0 0 1 0 3.414L19.61 15.39a1 1 0 0 1-1.68-.474 2.5 2.5 0 1 0-3.014 3.015 1 1 0 0 1 .474 1.68l-1.683 1.682a2.414 2.414 0 0 1-3.414 0L8.61 19.61a1 1 0 0 0-1.68.474 2.5 2.5 0 1 1-3.014-3.015 1 1 0 0 0 .474-1.68l-1.683-1.682a2.414 2.414 0 0 1 0-3.414L4.39 8.61a1 1 0 0 1 1.68.474 2.5 2.5 0 1 0 3.014-3.015 1 1 0 0 1-.474-1.68l1.683-1.682a2.414 2.414 0 0 1 3.414 0z"/></svg>
     <span class="card-title" style="margin: 0;">Solicitar un plugin nuevo</span>
     </div>
     <span class="card-desc">¿Falta tu fuente de tipos de cambio? ¡Solicita un plugin nuevo o contribuye con código!</span>
    </a>
    </div>

## 📊 Comparación de proveedores

Cada banco central cotiza otras divisas frente a la suya, la **moneda base**.

| <span style="min-width: 320px;">Proveedor</span> | Moneda base | <span style="min-width: 220px;">Frecuencia de actualización</span> | Adecuado para |
|:---|:---:|:---|:---|
| <img src="https://www.ecb.europa.eu/favicon-32.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **ECB** (Banco Central Europeo) | EUR 🇪🇺 | Diario, alrededor de las 16:00 CET en días hábiles del ECB | Pares del euro y las principales divisas mundiales |
| <img src="https://fred.stlouisfed.org/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **FED** (Reserva Federal FRED) | USD 🇺🇸 | Diario, en días hábiles de EE. UU. | Pares del dólar estadounidense |
| <img src="https://www.bankofengland.co.uk/favicon.svg?ver=2c06d" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOE** (Banco de Inglaterra) | GBP 🇬🇧 | Diario, en días hábiles del Reino Unido | Pares de la libra esterlina |
| <img src="https://data.snb.ch/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **SNB** (Banco Nacional Suizo) | CHF 🇨🇭 | Promedios mensuales, un valor por mes | Pares del franco suizo, cuando basta un tipo mensual |
| <img src="../../../../static/icons/fx/bdi.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BDI** (Banca d'Italia) | EUR 🇪🇺 | Diario, en días hábiles italianos | Casi cualquier divisa al euro en un solo paso |
| <img src="https://www.bcb.gov.br/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BCB** (Banco Central de Brasil) | USD 🇺🇸 | Diario, en días hábiles brasileños | Casi cualquier divisa al dólar estadounidense, y BRL |
| <img src="https://www.norges-bank.no/Static/Favicons/favicon-32x32.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **NORGES** (Norges Bank) | NOK 🇳🇴 | Diario, alrededor de las 16:00 CET en días hábiles noruegos | Divisas asiáticas que el ECB no publica (BDT, PKR, VND, MMK) |
| <img src="https://bank.gov.ua/frontend/icon/favicon-32x32.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **NBU** (Banco Nacional de Ucrania) | UAH 🇺🇦 | Todos los días, incluidos los fines de semana (cada tipo es válido desde el día siguiente a su fijación) | Asia Central, el Cáucaso, Europa del Este, África del Norte |
| <img src="https://www.bankofcanada.ca/wp-content/themes/ews-build-2024/img/favicon/favicon-32x32.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOC** (Banco de Canadá) | CAD 🇨🇦 | Diario, a más tardar a las 16:30 ET en días hábiles canadienses | Pares del dólar canadiense, una segunda fuente para las Américas (PEN) |
| <img src="https://www.banxico.org.mx/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BANXICO** (Banco de México) | MXN 🇲🇽 | Diario, el FIX a las 12:00 hora de Ciudad de México en días bancarios mexicanos | El tipo oficial del dólar de México (requiere un token gratuito) |
| <img src="https://www.cnb.cz/export/system/modules/org.opencms.apollo/resources/img/favicon_120.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **CNB** (Banco Nacional Checo) | CZK 🇨🇿 | Diario, alrededor de las 14:30 en días hábiles checos | Pares de la corona checa, un historial largo desde 1991 |
| <img src="https://www.resbank.co.za/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **SARB** (Banco de Reserva de Sudáfrica) | ZAR 🇿🇦 | Diario, después de las 10:30 SAST en días hábiles sudafricanos | África meridional y oriental (BWP, MWK, MZN, ZMW) |
| <img src="https://ecos.bok.or.kr/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOK** (Banco de Corea) | KRW 🇰🇷 | Diario, en días hábiles coreanos | Asia y Oriente Medio al won (requiere una clave gratuita) |
| <img src="https://estadisticas.bcrp.gob.pe/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BCRP** (Banco Central de Reserva del Perú) | PEN 🇵🇪 | Días hábiles peruanos; se publica con uno a tres días de retraso | El tipo oficial del dólar de Perú |
| <img src="https://www.superfinanciera.gov.co/info/superfinancierav8/web/portal/img/favicon.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **TRM** (TRM Colombia) | COP 🇨🇴 | Cada día bancario colombiano, el día anterior a su validez; un valor para cada día | El tipo oficial del dólar de Colombia |
| <img src="https://cpx.cbc.gov.tw/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **CBC** (Banco Central de la República de China (Taiwán)) | TWD 🇹🇼 | Cada día hábil taiwanés, entre las 16:00 y las 17:00 hora de Taiwán | El dólar taiwanés el mismo día |
| <img src="https://www.cbn.gov.ng/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **CBN** (Banco Central de Nigeria) | NGN 🇳🇬 | Días hábiles nigerianos | El tipo oficial del naira |
| <img src="https://www.centralbank.go.ke/wp-content/uploads/2016/09/NewLogoCBK-150x150.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **CBK** (Banco Central de Kenia) | KES 🇰🇪 | Días hábiles kenianos | África Oriental (UGX, TZS, RWF, BIF) |
| <img src="https://www.rbi.org.in/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **RBI** (Banco de Reserva de la India) | INR 🇮🇳 | Días hábiles en Mumbai, alrededor de las 13:30 hora de la India | El tipo de referencia de la rupia (FBIL) |
| <img src="https://www.bog.gov.gh/wp-content/uploads/2020/08/logo-150x150.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOG** (Banco de Ghana) | GHS 🇬🇭 | Días hábiles ghaneses | África Occidental (NGN, XOF, GMD, SLE) |
| <img src="https://www.bnr.ro/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BNR** (Banco Nacional de Rumanía) | RON 🇷🇴 | Diario, en días hábiles rumanos | Europa del Este y Oriente Medio (MDL, UAH, RSD, EGP) |
| <img src="https://www.boi.org.il/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BOI** (Banco de Israel) | ILS 🇮🇱 | Diario, en días hábiles israelíes | Pares del séquel, el dinar jordano |
| <img src="https://nbp.pl/favicon.ico" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **NBP** (Banco Nacional de Polonia) | PLN 🇵🇱 | Diario para 32 divisas; semanal (normalmente los miércoles) para 116 | Divisas poco comunes del mundo, una vez por semana |
| <img src="https://www.bcra.gob.ar/wp-content/uploads/cropped-favicon-bcra-192x192.png" width="16" height="16" style="vertical-align: middle; margin-right: 6px; border-radius: 2px;"> **BCRA** (Banco Central de la República Argentina) | ARS 🇦🇷 | Diario, en días hábiles argentinos | El tipo de referencia oficial del peso, América Latina |

## 🎯 Cómo funcionan el enrutamiento y el fallback

1. 🛤️ **Ruta directa**: un banco central cotiza el par —p. ej., EUR/USD del ECB.
2. 🔀 **Ruta en cadena**: ningún banco cotiza el par, así que LibreFolio combina pasos —p. ej., RON/USD como
   RON → EUR → USD, ambos pasos del ECB. Una cadena obtiene un tipo solo en los días en que cada paso tiene
   uno.
3. 🔄 **Fallback**: con varias rutas, una sincronización las prueba en orden de prioridad y usa la primera
   que funcione.
4. ✍️ **Manual**: ¿no hay ruta para tu par? Guárdalo sin proveedor e introduce tú mismo los tipos en el
   [Editor de datos](../detail/data-editor.md).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="fx" data-name="add-pair-chain" alt="La ventana Añadir nuevo par de divisas para NOK → CHF: la ruta elegida NOK → EUR → CHF en primer lugar, luego las rutas disponibles, directas y en cadena, cada una con sus proveedores, y la nota de que una cadena necesita que cada paso tenga éxito" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Eliges las rutas cuando [añades un par](../add-pair.md) y las cambias más tarde con el botón
[Proveedores](../detail/provider.md) del par.

!!! warning "SNB: un tipo al mes"

    El SNB publica promedios mensuales, fechados el día 1 de cada mes. Un par que lo usa recibe un
    tipo al mes, y una cadena que pasa por el SNB tiene tipos solo en esos días.

## 🔗 Enlaces relacionados

- 🛠️ **Para desarrolladores: [Proveedores de FX](../../../developer/backend/fx/providers/index.md)** — API, series y formatos de cotización
