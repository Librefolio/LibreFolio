# 🇮🇹 Borsa Italiana

**Borsa Italiana** est la bourse de Milan, exploitée par Euronext. Ce fournisseur lit les prix,
l'historique des prix et les détails des instruments depuis son site web public — aucun compte ni
clé API n'est nécessaire.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="provider-borsa-italiana" alt="La section Fournisseur de la fenêtre de l'actif avec Borsa Italiana choisi"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

## 🔍 Ce qu'il propose

- **Prix actuel** : le dernier prix du marché. Pour un fonds commun de placement, sa NAV —
  uniquement lorsqu'elle est datée du jour.
- **Historique** : cours d'ouverture, plus haut, plus bas, cours de clôture et volume, en données
  quotidiennes. Les fonds communs de placement n'ont pas de série passée : chaque NAV est
  enregistrée à sa propre date, l'historique se construit donc à partir du jour où vous ajoutez le
  fonds.
- **Recherche** : par nom ou par ISIN. Chaque instrument apparaît deux fois, 🇮🇹 et 🇬🇧 — ou
  uniquement dans votre [langue préférée](#preferred-language) : le drapeau définit la langue de son
  nom et de sa description. Les indices sont exclus, car vous ne pouvez pas les acheter. Aucun
  résultat ? LibreFolio recherche aussi une page Borsa Italiana correspondante sur le web, sauf si
  votre administrateur a désactivé cette option.
- **Détails** : nom, type et devise ; le ticker pour les actions ; l'ISIN pour les fonds. La
  description, le secteur et le pays, ainsi que les coupons et l'échéance d'une obligation, sont les
  [données de profil](../detail/profile/index.md) de l'actif, que l'enrichisseur Borsa Italiana
  lit sur les mêmes pages.

Il couvre ce que Borsa Italiana référence — actions italiennes, ETF et ETC (ETFplus), obligations
(MOT, ExtraMOT, EuroTLX) et fonds à capital fixe (MIV) — ainsi que les fonds communs de placement et
les SICAV.

## 💱 Devise et type

- La **devise** est celle dans laquelle Borsa Italiana cote les prix : EUR pour les ETF et ETC sur
  ETFplus, même lorsque le fonds lui-même est libellé en USD ; USD pour une obligation négociée en
  dollars sur EuroTLX. Si LibreFolio ne parvient pas à la lire, il laisse votre devise telle
  quelle — vérifiez-la avant d'enregistrer.
- **Type** : les ETF sont importés comme **ETF**, tandis que les ETC et les ETN (l'unique libellé
  « ETC/ETN » du site) sont importés comme **Commodity ETF**, une approximation pour un ETN sur un
  indice ou une devise. Si vous savez ce que détient le fonds, affinez ce type (par exemple
  **Equity ETF**) : une
  [vérification ultérieure avec les données du fournisseur](../create-edit/provider.md#provider-data-comparison)
  conserve votre choix.

## ✏️ Configuration

**Rechercher en ligne** remplit tous les champs. Pour configurer le fournisseur à la main, ouvrez
l'actif avec **Modifier** (✏️) — ou **+ Ajouter un actif** pour un nouvel actif — et dépliez
**Attribution du fournisseur** :

1. Choisissez **Borsa Italiana** comme **Fournisseur**.
2. Saisissez l'**ISIN** de l'instrument, par exemple `IT0003128367` (ENEL). Chaque page d'instrument
   sur [borsaitaliana.it](https://www.borsaitaliana.it) l'affiche.
3. Choisissez la **Langue** : 🇬🇧 anglais ou 🇮🇹 italien.
4. Cliquez sur **Tester la configuration**, puis enregistrez.

**Rechercher en ligne** remplit aussi les trois autres paramètres ; ne les définissez à la main que
dans les cas suivants.

??? note "🧾 Code interne du fonds — pour un fonds commun de placement ou une SICAV"

    Les fonds communs de placement sont valorisés par le code de fonds propre à Borsa Italiana, et
    non par l'ISIN. Trouvez le fonds sur
    [borsaitaliana.it](https://www.borsaitaliana.it/borsa/fondi/ricerca.html) et copiez le code
    depuis l'adresse de sa page : dans `…/borsa/fondi/dettaglio/2FADB602822.html`, le code est
    `2FADB602822`. Laissez le champ vide pour tout autre cas.

??? note "🧭 MIC du marché et plateforme — lorsque la page de l'instrument ne s'ouvre pas"

    Certains marchés doivent être nommés explicitement. Ouvrez l'instrument sur borsaitaliana.it : le
    code qui suit l'ISIN dans l'adresse de la page est le **MIC du marché** — dans
    `…/scheda/US912810TU25-ETLX.html`, c'est `ETLX`. La **plateforme** n'est nécessaire que sur
    EuroTLX, où elle vaut `TLX`.

    | Marché | MIC du marché | Plateforme |
    |--------|:---:|:---:|
    | MTA (actions italiennes) | `MTAA` | — |
    | MOT (obligations) | `MOTX` | — |
    | ExtraMOT (obligations) | `XMOT` | — |
    | ETFplus (ETF, ETC) | `ETFP` | — |
    | MIV (fonds à capital fixe) | `MIVX` | — |
    | EuroTLX (obligations) | `ETLX` | `TLX` |

    Par exemple, l'obligation du Trésor américain `US912810TU25` sur EuroTLX fonctionne une fois que
    le **MIC du marché** est `ETLX` et que la **plateforme** est `TLX` ; ses prix sont en USD.

### 🌐 Votre langue préférée {: #preferred-language }

Vous choisissez toujours la même langue dans la recherche ? Définissez-la une fois comme **Langue
préférée**, sous **Borsa Italiana** dans **Paramètres › Plugins**, ou avec **Configurer** à côté du
fournisseur dans la boîte de dialogue de l'actif. Vos recherches n'affichent alors chaque instrument
qu'une fois, en 🇮🇹 italien ou en 🇬🇧 anglais. L'option par défaut, **Les deux langues**, affiche
les deux, l'italien en premier. Le site web est interrogé de la même manière quel que soit votre
choix.

Il s'agit d'un paramètre personnel : il ne modifie que vos propres recherches, jamais un prix ou un
actif que vous possédez déjà, et la **Langue** d'un actif que vous configurez à la main reste à
votre choix. Voir
[Paramètres des plugins](../../settings/plugins/search-preferences.md#search-preferences).

## 🧾 Fonds communs de placement et NAV

La NAV d'un fonds est publiée une fois par jour, avec un certain délai. LibreFolio enregistre chaque
NAV à la date à laquelle elle se rapporte, jamais comme prix du jour : jusqu'à l'arrivée de la
suivante, le fonds est valorisé au dernier prix connu — cette NAV, ou votre propre opération si elle
est plus récente.

Le code du fonds est conservé sous **Autres identifiants** ; le véritable ISIN reste l'identifiant
principal lorsque la page du fonds l'affiche.

## ⚠️ Limites

- LibreFolio espace ses requêtes vers le site web ; la synchronisation de nombreux actifs Borsa
  Italiana peut donc prendre quelques minutes.
- Un marché que LibreFolio ne sait pas encore lire renvoie une erreur vous invitant à signaler
  l'ISIN sur [GitHub](https://github.com/Librefolio/LibreFolio/issues).

## 🔗 Voir aussi

- 📋 **[Vue d'ensemble des actifs](../index.md)** — Gérez votre bibliothèque d'actifs
- 🏦 **[Fournisseurs d'actifs](./index.md)** — Autres sources de données
- 📡 **[justETF](./justetf.md)** — Source alternative pour les données ETF
- 🧩 **[Paramètres des plugins](../../settings/plugins/index.md)** — Votre langue préférée dans la recherche
- 🛠️ **Pour les développeurs : [Fournisseur Borsa Italiana](../../../developer/backend/assets/provider_borsa_italiana.md)** — Requêtes, analyse des pages et correspondance des champs
