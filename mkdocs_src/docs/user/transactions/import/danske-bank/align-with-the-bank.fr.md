# 🏦 S'aligner sur la banque {: #align-with-the-bank }

Votre export sur titres couvre au plus un an, donc le lot ne peut pas reconstituer ce qui s'est passé avant. LibreFolio le résume dans un **point de départ** à la fin de la veille du premier jour de l'export ; ensuite, chaque mouvement est importé un par un. La carte du lot vous indique la date. Si LibreFolio détient déjà cet historique, issu d'un import précédent ou saisi à la main, la comparaison ne trouve aucun écart et ne propose rien.

Après la **Vérification**, **Importer N transactions** peut ouvrir **S'aligner sur la banque** : il compare ce que LibreFolio détiendra avec ce que la banque déclare, et propose ce qui comble l'écart — un **Dépôt** ou un **Retrait** qui amène la trésorerie au solde du relevé du compte espèces, et un **Ajustement** pour chaque position que vos fichiers prouvent.

LibreFolio enregistre une transaction au jour où vous l'avez réalisée, tandis que le solde de la banque ne change qu'au règlement de la transaction, quelques jours ouvrés plus tard. Chaque comparaison compte donc les transactions importées déjà réalisées mais pas encore réglées ce jour-là, et les deux côtés parlent de la même chose.

1. Les cartes en haut montrent chaque point — le **Point de départ**, un point **Après la lacune** pour chaque [lacune](#gaps), la [Vérification de fin de période](#end-of-period-check). Cliquez sur l'une pour voir sa comparaison et seulement ses corrections ; cliquez à nouveau dessus pour les voir toutes.
2. Les corrections, étiquetées `gap_fix`, sont **sélectionnées par défaut** : décochez celles que vous ne voulez pas (ou utilisez **Tout sélectionner**, **Sélectionner les visibles**, **Tout désélectionner**), puis cliquez sur **Continuer**.
3. Dans l'éditeur, saisissez le **coût par action** de chaque position marquée *coût à saisir* — le site web de la banque indique le prix d'achat moyen de chaque position. **Tout enregistrer** l'attend.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="S'aligner sur la banque : les cartes Point de départ, Après la lacune et Vérification de fin de période au-dessus des corrections proposées étiquetées gap_fix" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

L'étape ne s'ouvre **que s'il y a quelque chose à montrer** — généralement pas après un import annuel qui chevauche le précédent. L'historique saisi à la main compte : seule la différence est proposée. Si la comparaison avec la banque échoue, vous pouvez **Continuer** sans corrections.

## 📅 Si votre relevé du compte espèces commence plus tard {: #cash-statement-starts-later }

Si votre relevé du compte espèces commence **après** le premier jour de votre export sur titres, le point de départ tombe tout de même la veille de l'export sur titres, et reprend le solde à partir duquel votre relevé du compte espèces commence.

- Une transaction réalisée avant le début du relevé du compte espèces et réglée à l'intérieur de celui-ci est importée comme d'habitude, au jour où vous l'avez réalisée.
- Une transaction déjà réglée avant le début du relevé du compte espèces ne figure pas dans le relevé et ne peut donc pas être importée individuellement : un avis la liste, et le détail du lot la compte comme *réglée avant le début du relevé du compte espèces*. Son argent est déjà dans le solde à partir duquel le relevé commence ; elle aboutit donc dans le point de départ, quelques jours avant le jour où vous l'avez réalisée. Ses actions aussi, lorsque vos fichiers prouvent la position — un dividende, par exemple ; sinon, vérifiez ce titre sur le site web de la banque (voir [Limites](#limits)).

Pour que chaque transaction soit importée à son propre jour, exportez le relevé du compte espèces à partir de la veille de l'export sur titres, comme l'indique [Ce qu'il faut exporter](index.md#what-to-export).

## ✅ Vérification de fin de période {: #end-of-period-check }

La dernière carte compare votre trésorerie avec le solde du relevé du compte espèces à la fin de la dernière période de titres — en comptant, comme les autres points, les transactions importées réalisées mais pas encore réglées ce jour-là : **Correspond** ou **Ne correspond pas**. Elle n'est **jamais corrigée** : votre prochain import apportera les transactions des derniers jours, absentes de votre trésorerie jusque-là. Si elle ne correspond pas, ajoutez à la main le mouvement que l'import a omis (voir le détail du lot dans **Analyser**).

---

## 🕳️ Lacunes entre les exports sur titres {: #gaps }

Une **lacune** est une période qu'aucun export sur titres ne couvre alors que le relevé du compte espèces y montre des transactions — vous avez sauté plus d'un an, ou laissé un trou entre deux exports sur titres. Sans quantités, ces transactions ne peuvent pas être reconstituées :

- les dépôts, retraits, impôts, frais et intérêts de la lacune sont importés avec leur propre date ;
- ses transactions sont résumées dans les corrections **Après la lacune** ;
- les titres achetés ou vendus pendant la lacune doivent être vérifiés sur le site web de la banque et corrigés à la main.

La carte du lot vous avertit d'un tel trou : si la banque possède encore cette période, exportez-la et téléversez-la avec les autres.

---

## ⚠️ Limites {: #limits }

- **Titres qui n'apparaissent jamais** : les positions ne sont prouvées que par un dividende, l'ancienne ligne d'une scission ou une vente de plus d'actions que vous n'en avez acheté (*au moins N*). Un titre qui n'a pas bougé et n'a versé aucun dividende reste invisible : vérifiez vos positions sur le site web de la banque et ajoutez les manquantes à la main.
- **Capital investi** : une correction de position négative, ou l'ancienne ligne d'une scission, retire des actions sans réduire votre capital investi.
- **Pas de retour en arrière** : un export sur titres antérieur à l'historique que LibreFolio détient pour le courtier n'est pas importé ; la carte du lot le signale.
- **Corrections antérieures** : si un nouveau lot couvre la date d'une correction `gap_fix` importée auparavant, supprimez cette correction après l'import, comme la carte le demande — sinon la trésorerie compte deux fois.
