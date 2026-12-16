# 🔌 Fournisseur de prix

Un fournisseur de prix télécharge les prix d'un actif, et souvent ses informations. Un actif a au plus un fournisseur ;
voir [Fournisseurs](../providers/index.md) pour ce que propose chacun.

---

## 🔌 Connecter un fournisseur de prix

Choisir un résultat de **Recherche en ligne** connecte son fournisseur pour vous. Pour en configurer un à la main :

1. Dans le formulaire de l'actif, dépliez **Affectation du fournisseur** (décochez d'abord **Aucun fournisseur** s'il est coché).
2. Choisissez le **Fournisseur**, puis saisissez l'**Identifiant**, son **Type d'identifiant** et les éventuels
   paramètres demandés par le fournisseur.
3. Cliquez sur **Tester la configuration** : LibreFolio récupère un **Prix actuel** et quelques jours d'**Historique**.

| Résultat | Ce que cela signifie |
|---|---|
| ✅ | Le fournisseur a répondu |
| ⚠️ | Le fournisseur ne propose pas ces données ou n'en a aucune pour l'instant (CSS Scraper n'a pas d'historique, par exemple). Le test réussit tout de même |
| ❌ | Une erreur : vérifiez l'identifiant et les paramètres |

Le test ne lit que les derniers jours : un nouvel actif obtient tout son historique de prix à sa création. Cochez
**Aucun fournisseur** si vous saisirez vous-même les prix.

Pour un fournisseur enregistré, **Historique mis à jour** sous ces réglages indique quand LibreFolio a téléchargé son historique de prix pour la dernière fois. Le prix affiché peut être plus récent.

??? info "⚠️ En pause pour trop de requêtes"

    *En pause pour trop de requêtes jusqu'à …* signifie que le fournisseur a refusé les requêtes de LibreFolio parce
    qu'elles étaient trop nombreuses. LibreFolio ne l'interroge plus jusqu'à l'heure indiquée, en heure locale. Vos
    paramètres peuvent très bien être corrects, et le test réussit donc quand même.

    Lorsque la fin de la pause n'est pas connue, vous voyez *Trop de requêtes : réessayez plus tard*. Pendant ce
    temps, la liste des Actifs et la page de l'actif continuent d'afficher le dernier prix enregistré.

---

## ⚖️ Vérifier les données du fournisseur {: #provider-data-comparison }

LibreFolio compare les informations du fournisseur avec votre formulaire après que vous avez choisi un résultat de
**Recherche en ligne**, et lorsque vous cliquez sur **Interroger le fournisseur** : en haut de **Détails de l'actif**
pour tout, ou à côté d'**Identifiants** pour les codes uniquement.

- Les champs vides sont remplis, et les codes supplémentaires du fournisseur rejoignent **Autres identifiants**.
- *Toutes les données correspondent au fournisseur* signifie qu'il n'y a rien à vérifier.
- Tout élément différent ouvre la fenêtre **Comparaison des données du fournisseur**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-provider-compare" alt="La fenêtre de comparaison des données du fournisseur par-dessus le formulaire d'ajout d'actif : la ligne TICKER demandant quel code est le principal, avec le code du fournisseur choisi à la place de celui déjà enregistré, conservé comme alternatif ; la ligne Type avec ses valeurs actuelle et fournisseur sous forme de badges d'icônes ; et Tout sélectionner, Tout désélectionner, Annuler et Appliquer la sélection">
</div>

Chaque ligne affiche votre **Valeur actuelle** à côté de la **Valeur du fournisseur**, et est cochée au départ :

1. Décochez les lignes dont vous voulez conserver votre valeur (**Tout sélectionner** et **Tout désélectionner** aident).
2. Sur une ligne d'identifiant, choisissez le code principal ; l'autre est conservé sous **Autres identifiants**. Le code
   du fournisseur est proposé, car c'est normalement celui qui est coté.
3. Cliquez sur **Appliquer la sélection**, qui compte les lignes retenues (par exemple *Appliquer la sélection (2/3)*),
   ou sur **Annuler**.

Les valeurs acceptées ne font que remplir le formulaire : elles sont enregistrées lorsque vous sauvegardez l'actif. La
description, les secteurs et les pays ne sont pas comparés ici : ils font partie du [profil de l'actif](profile-data.md).

!!! example "Un type affiné est conservé"

    Borsa Italiana déclare chaque instrument ETFplus comme un simple **ETF**. Si vous avez choisi **ETF actions**, cela
    compte comme un accord et aucune ligne n'apparaît. Un type *plus spécifique* que le vôtre est tout de même proposé.

??? info "Codes et unités dans la comparaison"

    - **Chaque question n'est posée qu'une fois.** Lorsqu'un résultat de recherche apporte un ISIN différent de celui
      du formulaire, LibreFolio demande d'abord lequel est le principal, et la comparaison ne le redemande pas.
    - **Les unités par prix unitaire sont proposées, jamais remplies.** Une différence avec la suggestion du
      fournisseur (ou, à défaut, 100 pour une obligation et 1 sinon) donne une ligne cochée avec une note en indiquant
      la raison. Décochez-la pour conserver votre valeur.

---

## 🔄 Changer ou retirer le fournisseur {: #changing-or-removing-the-provider }

Certains changements de fournisseur suppriment des données que LibreFolio avait stockées. Avant d'enregistrer, le
formulaire demande au serveur ce qui serait supprimé. Si quelque chose le serait, **une** confirmation en donne les
chiffres. Rien n'est supprimé avant votre confirmation ; **Annuler** laisse l'actif tel qu'il était.

| Ce que vous changez | Ce qui est supprimé |
|-----------------|-----------------|
| De nouveaux paramètres pour un plan d'[investissement programmé](../providers/scheduled-investment.md) | Tous les prix de l'actif, et les événements générés par le plan : ils sont générés à nouveau |
| Un autre fournisseur, alors que l'actif suivait un plan d'investissement programmé | Tous les prix et les événements générés par le plan ; le nouveau fournisseur fournit l'historique |
| **Aucun fournisseur** | Les événements générés par le fournisseur (ses dividendes, divisions ou coupons). Les prix sont **conservés** |
| Un autre fournisseur en ligne, ou de nouveaux paramètres pour un fournisseur en ligne ; un premier fournisseur | Rien, et aucune question n'est posée |

!!! example "D'un plan à Yahoo Finance"

    > L'historique de cet actif a été généré par le plan d'investissement programmé. Passer à Yahoo Finance
    > supprime 1 240 points de prix et 6 événements générés par le fournisseur. 3 transactions perdent leur
    > lien avec un événement supprimé (les transactions elles-mêmes sont conservées). […] Cette action est
    > irréversible. Continuer ?

- **Les transactions ne sont jamais supprimées.** Une transaction enregistrée sur un événement supprimé, comme un
  dividende, reste mais perd son lien : son champ **Événement lié** est vide. Reliez-la avec
  [Relier les événements](../../transactions/relink-events.md).
- **Les événements que vous avez ajoutés vous-même restent**, avec leurs liens.
- Si rien ne serait perdu, ou si le décompte n'a pas pu être obtenu, le formulaire enregistre sans fenêtre.

!!! warning "Une division avec des ajustements sans coût d'achat"

    Si une division générée par le fournisseur comporte des ajustements liés sans [coût d'achat](../../transactions/form.md),
    le changement est refusé : une fois la division supprimée, ces unités compteraient comme achetées à un prix inconnu.

    Le message nomme la division par sa date, et le reste de votre modification est enregistré. Attribuez un coût
    d'achat à ces ajustements, puis changez à nouveau le fournisseur.

---

## 🔗 Voir aussi

- 🔌 **[Fournisseurs](../providers/index.md)** — ce que propose chaque fournisseur
- 🛠️ **[Modifier un actif](edit.md)** — la devise, les identifiants, la fusion des doublons
