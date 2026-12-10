# <img src="../../../../../static/cssscraper.png" alt=""> CSS Scraper

Le CSS Scraper lit le prix d'un actif sur n'importe quelle page web publique, à l'aide d'un sélecteur CSS qui pointe vers le nombre. Utilisez-le lorsqu'aucun autre fournisseur ne couvre l'instrument. Dans la liste **Fournisseur**, il s'appelle **CSS Web Scraper**.

## 🔍 Ce qu'il propose

- ✅ **Prix actuel** : lu sur la page à chaque synchronisation, dans la devise de votre choix.
- ❌ **Historique** : aucun. Chaque synchronisation enregistre le prix du jour, l'historique se construit donc à partir du jour où vous commencez.
- ❌ **Recherche** et **détails** : non disponibles — vous saisissez vous-même l'adresse de la page et les paramètres.

## 🧩 Configuration

### 1️⃣ Copier le sélecteur CSS du prix

Le sélecteur indique à LibreFolio quel élément de la page contient le prix.

=== "Chrome"

    1. Ouvrez la page et faites un clic droit sur le prix.
    2. Choisissez **Inspecter** (ou appuyez sur `F12`) : les DevTools mettent en évidence l'élément du prix.
    3. Faites un clic droit sur l'élément mis en évidence, puis **Copier** → **Copier le sélecteur**.

=== "Firefox"

    1. Ouvrez la page et faites un clic droit sur le prix.
    2. Choisissez **Inspecter** (ou appuyez sur `F12`) : l'Inspecteur met en évidence l'élément du prix.
    3. Faites un clic droit sur l'élément mis en évidence, puis **Copier** → **Sélecteur CSS**.

### 2️⃣ Renseigner les paramètres du fournisseur

Dans **Affectation du fournisseur**, choisissez **CSS Web Scraper** et collez l'adresse de la page dans **URL**. Les paramètres apparaissent sous ces libellés :

| Paramètre | Requis | Ce qu'il faut saisir |
|---|:---:|---|
| **Sélecteur CSS du prix** | ✅ | Le sélecteur que vous avez copié, par ex. `.summary-value strong` |
| **Devise** | ✅ | La devise du prix, par ex. `EUR` |
| **Format des nombres** | — | `us` pour `1,234.56` (par défaut) ou `eu` pour `1.234,56` |
| **Timeout (secondes)** | — | Nombre de secondes d'attente pour la page (par défaut `30`) |
| **User-Agent** | — | La façon dont LibreFolio se présente au site (par défaut `LibreFolio/1.0`) |

### 3️⃣ Tester

Cliquez sur **Tester la configuration** : **Prix actuel** doit afficher le nombre que vous voyez sur la page. Le ⚠️ sur **Historique** est normal, car ce fournisseur n'en fournit aucun.

!!! example "Un BTP sur Borsa Italiana"

    - **URL** : `https://www.borsaitaliana.it/borsa/obbligazioni/mot/btp/scheda/IT0005634800.html?lang=en`
    - **Sélecteur CSS du prix** : `.summary-value strong`
    - **Devise** : `EUR`
    - **Format des nombres** : `us` — la page anglaise affiche `100.39`. La page italienne (`lang=it`)
      affiche `100,39`, utilisez donc `eu` dans ce cas.

    Pour les instruments cotés sur Borsa Italiana, le fournisseur [Borsa Italiana](borsa-italiana.md)
    fournit également leur historique.

## 🛠️ Dépannage

**Tester la configuration** indique ce qui s'est mal passé :

| Ce que vous voyez | Que faire |
|---|---|
| **Instrument introuvable chez le fournisseur.** | La mise en page a peut-être changé : copiez à nouveau le sélecteur. |
| **La réponse du fournisseur n'a pas pu être analysée.** | Vérifiez le **Format des nombres**. L'élément ne doit contenir que le nombre : les espaces, €, $, £, ¥ et % sont ignorés, les lettres comme `EUR` ne le sont pas. |
| **Erreur HTTP** ou **Échec de la requête** | Vérifiez l'URL ; augmentez le **Timeout (secondes)** pour un site lent. L'erreur 403 signifie que le site refuse les visites automatisées. |
| **Suspendu pour trop de requêtes jusqu'à …** | Le site a refusé parce que LibreFolio l'a visité trop souvent : LibreFolio ne le sollicite plus jusqu'à cette date. Vos autres sites ne sont pas affectés. |
| Un nombre erroné | Le sélecteur correspond à un autre élément (LibreFolio utilise la première correspondance) : rendez-le plus précis. |

## ⚠️ Limites

- LibreFolio lit la page telle que le site l'envoie, sans exécuter les scripts de la page : un prix rempli par JavaScript ne peut pas être lu, pas plus que les pages nécessitant une connexion.
- Lorsque le site modifie sa mise en page, le sélecteur peut cesser de correspondre : testez à nouveau et copiez un nouveau sélecteur.

## 🔗 Voir aussi

- ✏️ **[Éditeur de données](../detail/data-editor.md)** — Saisir ou corriger les prix à la main
- 🛠️ **Pour les développeurs : [Fournisseur CSS Scraper](../../../developer/backend/assets/provider_cssscraper.md)** — Requête, analyse et codes d'erreur
