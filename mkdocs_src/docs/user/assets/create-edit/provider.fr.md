# 🔌 Fournisseur de prix

## 🔌 Connecter un fournisseur de prix

Choisir un résultat de **Recherche en ligne** connecte son fournisseur pour vous. Pour en configurer un à la main,
dépliez **Affectation du fournisseur** (décochez d'abord **Aucun fournisseur** s'il est coché) :

1. Choisissez le **Fournisseur**, puis saisissez l'**Identifiant**, son **Type d'identifiant** et les éventuels
   paramètres demandés par le fournisseur.
2. Cliquez sur **Tester la configuration** : LibreFolio récupère un **Prix actuel** et quelques jours
   d'**Historique**. ⚠️ signifie que le fournisseur ne propose pas ces données ou n'en a aucune pour l'instant (CSS Scraper
   n'a pas d'historique, par exemple) ; le test réussit tout de même. ❌ est une erreur : vérifiez l'identifiant et
   les paramètres. Lorsque l'**Historique** répond, ⚠️ compris, une note rappelle que le test ne lit que
   les derniers jours : un nouvel actif obtient tout son historique de prix à sa création.

⚠️ *En pause pour trop de requêtes jusqu'à …* signifie que le fournisseur a refusé les requêtes de LibreFolio
parce qu'elles étaient trop nombreuses : LibreFolio ne l'interroge plus jusqu'à l'heure indiquée, en heure locale,
avec la date lorsque la pause se termine un autre jour. Vos paramètres peuvent très bien être corrects, et le test
réussit donc quand même. Lorsque la fin de la pause n'est pas connue, vous voyez *Trop de requêtes : réessayez plus tard*.
Pendant ce temps, la liste des Actifs et la page de l'actif continuent d'afficher le dernier prix enregistré.

Un actif a au plus un fournisseur ; cochez **Aucun fournisseur** si vous saisirez vous-même ses prix. Voir
[Fournisseurs](../providers/index.md) pour ce que propose chacun.

## ⚖️ Vérifier les données du fournisseur {: #provider-data-comparison }

LibreFolio compare les informations du fournisseur avec votre formulaire après que vous avez choisi un résultat de
**Recherche en ligne**, et lorsque vous cliquez sur **Interroger le fournisseur** : en haut de **Détails de l'actif**
pour tout, ou à côté d'**Identifiants** pour les codes uniquement. Il faut un fournisseur et un identifiant.

- Les champs vides sont remplis, et les codes supplémentaires du fournisseur rejoignent **Autres identifiants**.
- *Toutes les données correspondent au fournisseur* signifie qu'il n'y a rien à vérifier.
- Tout élément différent ouvre la fenêtre **Comparaison des données du fournisseur**.

La description, les secteurs et les pays ne sont pas comparés ici : ils font partie du profil de l'actif, que ses
enrichisseurs remplissent (voir [Définir la description, les secteurs et les pays](profile-data.md)).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="create-provider-compare" alt="La fenêtre de comparaison des données du fournisseur par-dessus le formulaire d'ajout d'actif : la ligne TICKER demandant quel code est le principal, avec le code du fournisseur choisi à la place de celui déjà enregistré, conservé comme alternatif ; la ligne Type avec ses valeurs actuelle et fournisseur sous forme de badges d'icônes ; et Tout sélectionner, Tout désélectionner, Annuler et Appliquer la sélection">
</div>

Chaque ligne de la fenêtre affiche votre **Valeur actuelle** à côté de la **Valeur du fournisseur**, et est cochée
au départ :

1. Décochez les lignes dont vous voulez conserver votre valeur (**Tout sélectionner** et **Tout désélectionner** aident).
2. Sur une ligne d'identifiant, choisissez le code principal ; l'autre est conservé sous **Autres identifiants** (voir
   [Modifier les identifiants](edit.md#one-instrument-several-codes)). Le code du fournisseur est proposé, car c'est
   normalement celui qui est coté.
3. Cliquez sur **Appliquer la sélection**, qui compte les lignes retenues (par exemple *Appliquer la sélection (2/3)*),
   ou sur **Annuler** pour ne rien changer.

Les valeurs acceptées ne font que remplir le formulaire : elles sont enregistrées lorsque vous sauvegardez l'actif.

- **Votre type affiné est conservé.** Borsa Italiana, par exemple, déclare chaque instrument ETFplus comme un
  simple **ETF** : si vous avez choisi **ETF actions**, cela compte comme un accord et aucune ligne n'apparaît (idem
  pour **Crowdfunding**). Un type *plus spécifique* que le vôtre est tout de même proposé.
- **Chaque question n'est posée qu'une fois.** Lorsqu'un résultat de recherche apporte un ISIN (ou un autre code)
  différent de celui du formulaire, LibreFolio demande d'abord lequel est le principal, et la comparaison ne le
  redemande pas.
- **Les unités par prix unitaire sont proposées, jamais remplies.** Une vérification complète (après le choix
  d'un résultat de recherche, ou avec **Interroger le fournisseur** en haut de **Détails de l'actif**) les compare
  à la suggestion du fournisseur ou, à défaut, à 100 pour une obligation et à 1 pour tout autre type (le type que
  propose le fournisseur, s'il en propose un autre). Une différence donne une ligne cochée sous **Détails de
  l'actif**, avec une note en donnant la raison : la suggestion du fournisseur, ou le fait que les obligations sont
  généralement cotées par 100 (une ligne proposant le 1 habituel n'en a pas). Décochez-la pour conserver votre
  valeur. Si une vérification revient sans la suggestion du fournisseur (elle a mis trop de temps, par exemple),
  celle qu'il a donnée auparavant pour le même fournisseur et le même identifiant, dans le résultat de recherche ou
  lors d'une vérification antérieure, compte toujours : LibreFolio ne propose pas de l'annuler.

## 🔄 Changer ou retirer le fournisseur {: #changing-or-removing-the-provider }

Certains changements de fournisseur suppriment des données que LibreFolio avait stockées. Avant d'enregistrer, le
formulaire demande au serveur ce qui serait supprimé et, si quelque chose le serait, il affiche **une** confirmation qui
en donne les chiffres. Rien n'est supprimé avant votre confirmation ; **Annuler** laisse l'actif tel qu'il était.

| Ce que vous changez | Ce qui est supprimé |
|-----------------|-----------------|
| De nouveaux paramètres pour un plan d'[investissement programmé](../providers/scheduled-investment.md) | Tous les prix de l'actif, et les événements générés par le plan : ils sont générés à nouveau à partir des nouveaux paramètres |
| Un autre fournisseur, alors que l'actif suivait un plan d'investissement programmé | La même chose : tous les prix et les événements générés par le plan ; le nouveau fournisseur fournit ensuite l'historique |
| **Aucun fournisseur** | Les événements générés par le fournisseur (ses dividendes, divisions ou coupons). Les prix que vous avez déjà sont **conservés** |
| Un autre fournisseur en ligne, ou de nouveaux paramètres pour un fournisseur en ligne (Yahoo Finance, justETF…) ; un premier fournisseur pour un actif qui n'en avait pas | Rien, et aucune question n'est posée |

Par exemple, passer d'un plan à Yahoo Finance demande :

> L'historique de cet actif a été généré par le plan d'investissement programmé. Passer à Yahoo Finance
> supprime 1 240 points de prix et 6 événements générés par le fournisseur. 3 transactions perdent leur
> lien avec un événement supprimé (les transactions elles-mêmes sont conservées). […] Les événements manuels sont conservés.
> Cette action est irréversible. Continuer ?

Ce que signifie la fenêtre :

- Les **points de prix et les événements** sont comptés tels que stockés à l'instant présent. Les prix incluent ceux
  que vous avez saisis vous-même lorsque les paramètres ou le fournisseur d'un plan changent ; avec **Aucun fournisseur**,
  ils restent.
- **Les transactions ne sont jamais supprimées.** Une transaction que vous avez enregistrée sur un événement supprimé,
  comme un dividende ou un coupon, reste dans votre portefeuille mais perd son lien : son champ **Événement lié**
  est vide. La fenêtre compte toutes ces transactions, y compris celles de courtiers
  que vous ne voyez pas, et ne les nomme pas.
- **Les événements que vous avez ajoutés vous-même restent**, avec leurs liens.
- Si rien ne serait perdu, ou si le décompte n'a pas pu être obtenu, le formulaire enregistre sans fenêtre.

⚠️ **Un cas est refusé.** Si une division générée par le fournisseur comporte des ajustements liés sans
[coût d'achat](../../transactions/form.md), le changement ou le retrait n'est pas effectué : une fois la division supprimée,
ces unités compteraient comme achetées à un prix inconnu. Le formulaire affiche le message au lieu de la
fenêtre, nomme la division par sa date, et le reste de votre modification est enregistré. Attribuez un coût d'achat
à ces ajustements, puis changez à nouveau le fournisseur.
