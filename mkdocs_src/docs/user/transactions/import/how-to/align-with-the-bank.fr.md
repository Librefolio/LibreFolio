# ⚖️ S'aligner sur la banque {: #align-with-the-bank }

Après la **Vérification**, **Importer N transactions** peut ouvrir **S'aligner sur la banque** : il compare ce que LibreFolio détiendra avec ce que la banque déclare, et propose ce qui comble l'écart — un **Dépôt** ou un **Retrait** qui amène la trésorerie au solde du relevé du compte espèces, et un **Ajustement** pour chaque position que vos fichiers prouvent.

LibreFolio enregistre une transaction au jour où vous l'avez réalisée, tandis que le solde de la banque ne change qu'au règlement de la transaction, quelques jours ouvrés plus tard. Chaque comparaison compte donc les transactions importées déjà réalisées mais pas encore réglées ce jour-là, et les deux côtés parlent de la même chose.

1. Les cartes en haut montrent chaque point — le **Point de départ**, un point **Après la lacune** pour chaque [lacune](../danske-bank/align-with-the-bank.md#gaps), la [Vérification de fin de période](../danske-bank/align-with-the-bank.md#end-of-period-check). Cliquez sur l'une pour voir sa comparaison et seulement ses corrections ; cliquez à nouveau dessus pour les voir toutes.
2. Les corrections, étiquetées `gap_fix`, sont **sélectionnées par défaut** : décochez celles que vous ne voulez pas (ou utilisez **Tout sélectionner**, **Sélectionner les visibles**, **Tout désélectionner**), puis cliquez sur **Continuer**.
3. Dans l'éditeur, saisissez le **coût par action** de chaque position marquée *coût à saisir* — le site web de la banque indique le prix d'achat moyen de chaque position. **Tout enregistrer** l'attend.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-wizard-gapfix-step" alt="S'aligner sur la banque : les cartes Point de départ, Après la lacune et Vérification de fin de période au-dessus des corrections proposées étiquetées gap_fix" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

L'étape ne s'ouvre **que s'il y a quelque chose à montrer** — généralement pas après un import annuel qui chevauche le précédent. L'historique saisi à la main compte : seule la différence est proposée. Si la comparaison avec la banque échoue, vous pouvez **Continuer** sans corrections.
