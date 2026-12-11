# ![](../../../static/icons/transactions/reward.png){: width="32" style="vertical-align: middle;" } Récompense

Une **Récompense** enregistre des unités d'un actif que vous recevez en paiement en nature : du staking de cryptomonnaies, un airdrop, une action gratuite accordée par une plateforme. Aucun flux de liquidités n'est généré. Les unités arrivent, et leur valeur le jour de leur arrivée est un **revenu**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-reward" alt="Le formulaire de transaction avec le type REWARD sélectionné"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🔑 Propriétés clés

| Propriété | Valeur |
|----------|-------|
| **Code** | `REWARD` |
| **Effet sur les liquidités** | Aucun : une récompense n'entraîne aucun mouvement de liquidités |
| **Effet sur l'actif** | Requis, une quantité positive : les unités reçues |
| **Valeur à la réception** | Requise : la valeur d'**une** unité le jour où elle a été reçue, dans la devise de votre choix |
| **Revenu** | Oui : quantité × valeur à la réception |

---

## 📊 Quand l'utiliser

Utilisez une Récompense lorsque des unités d'un actif vous parviennent sans que vous ayez à les payer :

- **Récompenses de staking** : un réseau de preuve d'enjeu (proof-of-stake) ou une plateforme d'échange vous verse de nouveaux jetons pour ceux que vous mettez en staking.
- **Airdrops** : un projet envoie des jetons sur votre wallet.
- **Actions offertes** : un courtier vous donne une action gratuite lorsque vous ouvrez un compte.
- **Cashback de carte payé en jetons** : le cashback arrive sous forme d'unités, et non de liquidités.

Un paiement en **liquidités** pour un actif que vous détenez est un [Dividende ou intérêt](dividend-interest.md), et non une Récompense. Les unités qui arrivent sans valeur propre — une division d'actions, un transfert depuis un autre courtier — constituent un [Ajustement](adjustment.md) ou un [Transfert d'actif](transfer.md).

---

## 💰 Ce que signifie une Récompense

Une récompense de $q$ unités valorisées $v$ par unité se lit comme **deux choses qui se produisent le même jour** : un dividende d'une valeur $V$, immédiatement réinvesti dans un achat des mêmes unités à la même valeur.

$$
V = q \times v
$$

| Effet | Valeur |
|--------|-------|
| **Revenu** | $+V$, comme un dividende : il compte dans le revenu et le rendement de la période |
| **Nouveau lot** | $q$ unités pour un coût de $V$, daté du jour de la récompense |
| **Liquidités** | Inchangées : le « dividende » et l'« achat » s'annulent |
| **Capital investi** | Inchangé : vous n'avez apporté aucun argent nouveau |

Ainsi, une récompense augmente la valeur de votre portefeuille **de son revenu**, et non d'un dépôt : le rendement de la période l'inclut. Lorsque vous vendez les unités plus tard, la plus-value ou la moins-value est mesurée par rapport à $v$, la valeur à la réception, qui devient leur coût.

!!! note "Le revenu est une mesure du rendement, pas un montant fiscal"

    LibreFolio enregistre la valeur à la réception comme un revenu, car c'est ce que la récompense vous a rapporté. Le fait qu'elle soit imposée et la manière dont elle l'est dépendent de votre pays : dans certains pays, une récompense est imposée à sa réception ; dans d'autres, seulement lors de la vente des unités, ou avec un coût nul. Vérifiez les règles qui s'appliquent à vous.

---

## 🧾 La valeur à la réception {: #the-value-on-receipt }

La valeur est celle d'une **unité**, et non du total : LibreFolio la multiplie par la quantité.

- **Dans le formulaire de transaction**, LibreFolio la propose à partir de l'historique des prix enregistré pour l'actif : la clôture du jour même de la récompense, par unité, dans la devise du prix. Ce n'est jamais la clôture d'un autre jour : tant que vous laissez la suggestion telle quelle, elle suit la date et l'actif, et un jour sans prix enregistré vide le champ. Vous pouvez la modifier chaque fois que la plateforme affiche une autre valeur : votre valeur est conservée, et le lien **Utiliser la clôture du …** sous le champ rétablit la clôture de ce jour.
- **À partir d'un import**, la valeur provient du fichier lorsque la plateforme l'y écrit (par exemple le `Subtotal` de Coinbase, le `Native Amount` de Crypto.com, le prix par action de Freetrade). Lorsque le fichier n'a pas de valeur (Bitvavo, CoinTracking, le Generic CSV), chaque récompense en attend une : dans l'espace de travail groupé, **Remplir depuis l'historique des prix** écrit en une seule fois, pour chacune, la clôture de son propre jour, et les jours sans prix enregistré restent à compléter manuellement.

Une valeur de `0` est une valeur : un airdrop qui n'a pas encore de marché est reçu à zéro, et sa vente ultérieure est entièrement une plus-value.

---

## 🔬 Les récompenses dans l'analyse des lots

Par défaut, chaque récompense ouvre **son propre lot**, daté du jour de la récompense, à sa valeur à la réception. Le revenu est attribué aux lots que vous déteniez déjà la veille, comme pour un dividende.

Le panneau des lots propose aussi une seconde vue, **Récompenses dans les lots** (dans le sélecteur **Récompenses à part** / **Récompenses dans les lots**, affiché lorsque le périmètre contient une Récompense). Elle répond à une autre question : « combien les unités que j'ai achetées m'ont-elles réellement coûté, en tenant compte des récompenses qu'elles ont produites ? »

- Les unités de chaque récompense **rejoignent les lots que le courtier détenait à la clôture de la veille**, au prorata de leur taille, sans coût et sans date propre.
- Chaque lot grossit et son coût moyen par unité diminue ; rien n'est enregistré comme revenu.
- Lorsque le courtier ne détenait aucun lot de cet actif la veille (un airdrop d'un nouveau jeton), la récompense conserve un lot distinct à un coût nul, et une note d'information le signale.

Les deux vues ne modifient jamais vos transactions : le sélecteur ne fait que changer la façon dont le panneau les interprète, et il revient à la première vue lorsque vous ouvrez un autre actif ou changez de courtiers.

---

## 🔗 Voir aussi

- 💰 **[Dividende & intérêt](dividend-interest.md)** — Revenu reçu en liquidités
- 🧮 **[Ajustement](adjustment.md)** — Unités ajoutées ou retirées sans revenu
- 🪙 **[Crypto](../asset-types/crypto.md)** — Le type d'actif où les récompenses de staking sont les plus courantes
- 💰 **[Fiscalité](../../fundamentals/taxation.md)** — Implications fiscales des transactions
