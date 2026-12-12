# ⚖️ Aligner avec la banque {: #align-with-the-bank }

LibreFolio détient-il les mêmes liquidités et les mêmes actions que la banque ? Certaines banques indiquent leurs soldes dans les fichiers que vous importez,
comme un lot de rapports de [Danske Bank](../danske-bank/index.md) ou de [Crédit Agricole](../credit_agricole/index.md). Après
**Révision**, **Importer N transactions** peut alors ouvrir **Aligner avec la banque**. Il compare ce que LibreFolio détiendra avec
ce que la banque indique, et propose ce qui comble l'écart.

---

## 🎯 Les points comparés {: #points }

Chaque point est un jour où la banque indique vos liquidités, et parfois atteste les actions de certaines positions.

| Carte | Le jour | Corrigé ? |
|---|---|---|
| **Point de départ** | Le jour précédant l'historique que vos fichiers peuvent reconstituer ; ce qui s'est passé avant y est récapitulé | Oui |
| **Après la période manquante** | La fin d'une période que vos fichiers ne couvrent pas entièrement, lorsqu'ils montrent que quelque chose y a bougé | Oui |
| **Contrôle de fin de période** | Tout autre solde indiqué par les fichiers | Jamais : il affiche **Concorde** ou **Ne concorde pas** |

Si LibreFolio détient déjà l'historique d'un point, à la suite d'un import antérieur ou d'une saisie manuelle, la comparaison ne trouve aucune
différence et ne propose rien.

!!! example "Un point de départ"

    Vos fichiers commencent le 1er mars. La banque indique 2 000 € le soir du 28 février, et vos fichiers prouvent que vous déteniez
    40 actions d'un fonds. Si LibreFolio ne détient encore rien pour ce courtier, il propose un **Dépôt** de 2 000 € et un
    **Ajustement** de 40 actions, tous deux au 28 février.

## 🃏 Vérifier les corrections {: #review-the-corrections }

Les corrections proposées sont de deux sortes :

- un **Dépôt** ou un **Retrait** qui porte les liquidités au solde de la banque ;
- un **Ajustement** pour chaque position que vos fichiers prouvent.

1. Les cartes du haut montrent chaque point. Cliquez sur l'une pour voir sa comparaison et ses corrections ; cliquez à nouveau pour les voir
   toutes.
2. Les corrections, marquées `gap_fix`, sont **sélectionnées par défaut** : décochez celles que vous ne voulez pas, puis cliquez sur
   **Continuer**.
3. Dans l'éditeur, saisissez le **coût par action** de chaque position marquée *coût à saisir* : le site web de la banque indique le
   prix d'achat moyen de chaque position. **Enregistrer Tout** attend cette valeur.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="Aligner avec la banque, avec les cartes de points au-dessus des corrections gap_fix" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Cette étape ne s'ouvre **que lorsqu'il y a quelque chose à afficher**, donc généralement pas après un import annuel qui chevauche le
précédent. Si la comparaison échoue, vous pouvez **Continuer** sans corrections.

??? info "Transactions effectuées mais pas encore réglées"

    LibreFolio enregistre une transaction le jour où vous l'avez effectuée, tandis que le solde de la banque ne change qu'au règlement de la transaction.
    Ainsi, chaque comparaison compte les transactions importées déjà effectuées mais pas encore réglées ce jour-là.

## 🏦 Où tombe chaque point {: #per-bank }

Les fichiers de chaque banque indiquent des soldes différents, aussi les points tombent-ils à des jours différents :

| | [Danske Bank](../danske-bank/index.md) | [Crédit Agricole](../credit_agricole/index.md) |
|---|---|---|
| **Point de départ** | Le jour précédant le premier jour de l'export titres, qui couvre au plus un an | Le début de l'export de compte |
| **Après la période manquante** | Une période qu'aucun export titres ne couvre, tandis que le relevé du compte espèces y montre des transactions | Un [mois sans fichier de compte](../credit_agricole/index.md#month-without-account-file) |
| **Contrôle de fin de période** | Le plus tôt des deux jours : la fin de la dernière période titres, et le dernier jour couvert par le relevé du compte espèces | Chaque solde de clôture (`Saldo Finale`), et les liquidités dans l'en-tête du fichier titres |
| **Actions attestées par** | Un dividende, l'ancienne ligne d'une scission, ou une vente d'un plus grand nombre d'actions que vous n'en avez acheté | Un transfert depuis un autre dossier, au point de départ |

## ✅ Contrôle de fin de période {: #end-of-period-check }

Un contrôle n'est **jamais corrigé** : votre prochain import apporte les transactions des derniers jours. S'il ne correspond pas, ajoutez
à la main le mouvement omis par l'import (le détail du lot dans **Analyser** indique ce qu'il a lu).

## 🕳️ Écarts {: #gaps }

Un **écart** est une période que vos fichiers ne couvrent pas, tandis que les soldes de part et d'autre montrent que quelque chose y a bougé : vous
avez sauté plus d'un an, ou laissé un trou entre deux exports. La carte du lot vous en avertit.

- Si la banque dispose encore de cette période, **exportez-la et téléversez-la avec les autres** : les soldes s'additionnent alors, et la
  correction disparaît.
- Si vous ne pouvez pas, conservez la correction **Après la période manquante** : vos liquidités correspondent alors à la banque. Les titres achetés ou vendus dans
  l'écart doivent être vérifiés sur le site web de la banque et corrigés à la main.

## 🔁 Corrections importées auparavant {: #earlier-corrections }

Si un nouveau lot couvre la date d'une correction `gap_fix` importée auparavant, supprimez cette correction après l'import, comme
le demande la carte du lot, sinon les liquidités sont comptées deux fois.

## ⚠️ Limites {: #limits }

- **Titres qui n'apparaissent jamais** : un titre qui n'a pas bougé dans vos fichiers et n'a versé aucun dividende ne peut être détecté.
  Vérifiez vos positions sur le site web de la banque et ajoutez les titres manquants à la main.
- **Capital investi** : une correction négative de position retire des actions sans réduire votre capital investi.
- **Pas de retour en arrière** : un export antérieur à l'historique que LibreFolio détient pour le courtier n'est pas importé ; la
  carte du lot le signale.

<nav class="lf-step-nav" markdown>
[← Étape 4 : Vérification](review.md){ .lf-step-nav__prev }
[L'espace de travail groupé →](../../bulk-workspace.md){ .lf-step-nav__next }
</nav>
