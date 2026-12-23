# 📤 Exporter depuis la banque {: #export-from-the-bank }

Crédit Agricole affiche vos opérations dans deux listes, et LibreFolio a besoin des deux : les **mouvements du compte**, aussi loin que la banque le permet, et les **mouvements de titres**, depuis le jour de l'ouverture de votre dossier. Téléchargez-les comme indiqué ci-dessous, puis [téléversez-les ensemble](index.md#upload-the-set).

## 💳 Exporter les mouvements du compte

Il s'agit de la liste de vos liquidités réelles — salaire ou pension, virements, factures, impôts, frais, coupons et dividendes — sur les **deux dernières années**.

!!! tip "Préférez le fichier Excel"

    **SCARICA EXCEL** ajoute, au-dessus du tableau, votre **Saldo Iniziale** et votre **Saldo Finale** (le solde au début et à la fin de la période). LibreFolio les utilise pour initialiser vos liquidités au bon montant et les comparer à celles de la banque. Le CSV ne contient pas de soldes.

### 📄 Étape 1 — Ouvrir la liste des opérations

Dans la banque en ligne, ouvrez **Conti** dans le menu principal et choisissez **Lista movimenti**. Si vous avez plusieurs comptes, sélectionnez le vôtre dans **Seleziona rapporto**.

![Crédit Agricole — page d'accueil, section des mouvements du compte courant](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/01C_CA_HomeContiMovimenti.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 🗓️ Étape 2 — Choisir la période

Cliquez sur **Ricerca avanzata**, réglez **Data contabile (Dal)** et **Data contabile (Al)** sur la plage la plus large autorisée par la banque (deux ans), puis cliquez sur **CERCA**.

![Crédit Agricole — liste des mouvements du compte](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/02C_CA_ListaMovimentiConti.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 💾 Étape 3 — Télécharger le fichier

En bas de la liste, cliquez sur **SCARICA EXCEL** (recommandé) ou **SCARICA CSV**, puis importez le fichier sans l'ouvrir ni le modifier.

![Crédit Agricole — export des mouvements du compte avec avertissement sur la période](../../../../static/broker-guides/CreditAgricole/MovimentiContiTotali/03C_CA_ExportMovimentiContiConWarning.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

??? warning "✂️ Export par blocs — lorsque la banque n'affiche que les premiers résultats"

    Lorsque la liste indique **Stai visualizzando i primi … risultati**, elle a été tronquée et les mouvements les plus anciens manquent. Exportez la période par blocs :

    1. Téléchargez le bloc tel quel.
    2. Notez la date de son mouvement le plus **ancien**.
    3. Réglez **Data contabile (Al)** sur cette date, cliquez sur **CERCA** et téléchargez à nouveau.
    4. Répétez jusqu'à ce qu'un bloc atteigne le début de votre période.

    Téléversez tous les blocs avec le fichier de titres. Vous pouvez télécharger plusieurs fois la même période, et les blocs peuvent se chevaucher : une ligne présente dans deux fichiers ne compte qu'une fois, et lorsque deux fichiers couvrent le même jour, celui qui contient le plus de lignes est utilisé.

## 📂 Exporter les mouvements de titres

La liste de ce qui s'est produit sur votre compte-titres : coupons, achats, rachats de fonds, obligations arrivées à échéance et titres transférés depuis un autre dossier.

### 📂 Étape 1 — Ouvrir les mouvements de titres

Ouvrez **Portafoglio** dans le menu principal et choisissez **Lista Movimenti**.

![Crédit Agricole — page d'accueil, sélection de la section Compte-titres](../../../../static/broker-guides/CreditAgricole/MovimentiSoloTitoli/01_CA_HOME_selezionePagina.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 🗓️ Étape 2 — Choisir la période

Réglez **Data Operazione (Dal)** sur le **début de votre dossier** et **Data Operazione (Al)** sur aujourd'hui : vos positions et vos coupons sont alors complets.

Les opérations antérieures au début de l'export du compte sont importées avec [leurs propres liquidités](before-your-account-export.md), car les liquidités de cette époque ne figurent pas dans la liste du compte.

![Crédit Agricole — liste des opérations sur titres avec sélecteur de période](../../../../static/broker-guides/CreditAgricole/MovimentiSoloTitoli/02_CA_ListaMobimentiPeriodo.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### 💾 Étape 3 — Télécharger le fichier

Cliquez sur **CERCA**, puis sur **SCARICA EXCEL** ou **SCARICA CSV**, et importez le fichier tel quel.

![Crédit Agricole — zone d'export des opérations sur titres](../../../../static/broker-guides/CreditAgricole/MovimentiSoloTitoli/03_CA_ExportZone.jpeg){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

<nav class="lf-step-nav" markdown>
[← Crédit Agricole](index.md){ .lf-step-nav__prev }
[Avant l'export du compte →](before-your-account-export.md){ .lf-step-nav__next }
</nav>
