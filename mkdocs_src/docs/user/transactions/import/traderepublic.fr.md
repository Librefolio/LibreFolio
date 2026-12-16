# <img src="https://traderepublic.com/favicon.ico" alt=""> Trade Republic

LibreFolio importe l'**Export des transactions** (*Esportazione transazioni*) de Trade Republic, le fichier CSV que Trade Republic propose depuis avril 2026 aux outils de suivi de portefeuille. Ce guide est issu d'un export réel partagé par [valeriomicacchi-cpu](https://github.com/valeriomicacchi-cpu) : merci !

## 📥 Comment exporter

Les captures d'écran ci-dessous proviennent du site web de Trade Republic, en italien. Les données personnelles sont masquées.

### Étape 1 — Ouvrir votre profil

Connectez-vous au site web de Trade Republic et cliquez sur le bouton rond portant votre initiale, en haut à droite (la flèche).

![Trade Republic — la barre supérieure du site web, le bouton rond de profil en haut à droite indiqué par une flèche](../../../static/broker-guides/traderepublic/TradeRepublic_1.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### Étape 2 — Ouvrir les relevés de compte

Dans le panneau de profil, sous **Servizi**, cliquez sur **Estratti conto** (*Relevés de compte*).

![Trade Republic — panneau de profil, l'entrée Estratti conto entourée](../../../static/broker-guides/traderepublic/TradeRepublic_2.png){ style="max-height: 520px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### Étape 3 — Choisir l'export des transactions

Dans la liste, cliquez sur **Esportazione transazioni** (*Export des transactions*, « export CSV pour les outils de suivi »).

![Trade Republic — liste des Estratti conto, l'entrée Esportazione transazioni entourée](../../../static/broker-guides/traderepublic/TradeRepublic_3.png){ style="max-height: 460px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### Étape 4 — Choisir la période et créer le fichier

Définissez **Inizio periodo** (*début*) et **Fine periodo** (*fin*), puis cliquez sur **Crea** (*Créer*). Trade Republic télécharge le fichier CSV : importez-le dans LibreFolio tel quel, en suivant le **[Guide d'importation](how-to/index.md)**.

![Trade Republic — boîte de dialogue Esportazione transazioni, le début et la fin de la période ainsi que le bouton Crea indiqués](../../../static/broker-guides/traderepublic/TradeRepublic_4.png){ style="max-height: 360px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

!!! tip "Ouvert dans Excel ? Cela fonctionne quand même"

    Si vous avez ouvert le fichier dans Excel et l'avez enregistré à nouveau, chaque ligne peut se retrouver dans une seule cellule entre guillemets.
    LibreFolio reconnaît aussi cette forme et lit les mêmes lignes.

## 📝 Ce que LibreFolio importe

Chaque ligne du fichier indique son **montant**, ses **frais** et son **impôt** dans des colonnes distinctes. LibreFolio transforme chacun d'eux en une transaction distincte, avec la valeur inscrite dans le fichier :

| Dans le fichier | Dans LibreFolio |
|---|---|
| Un achat ou une vente (fonds, actions, crypto) | **Achat** ou **Vente**, plus des **Frais** et un **Impôt** sur le même actif lorsque la ligne en comporte |
| Un paiement d'intérêts | **Intérêt** (brut), plus un **Impôt** au titre de la retenue à la source |
| Un dividende ou une distribution | **Dividende** (brut), plus un **Impôt** au titre de la retenue à la source |
| Droit de timbre (*TAX_OPTIMIZATION*) | **Impôt** |
| Un impôt restitué (un impôt positif) | **Intérêt** nommé « Tax refund » : cela fait partie du rendement de votre investissement |
| Des cryptomonnaies reçues gratuitement (une récompense de staking) | **Récompense** : les cryptomonnaies que vous avez reçues, sans liquidités, valorisées au prix écrit dans le fichier. Son impôt (la ligne *Staking Reward for*) y est [lié](../form.md#linked-charges), quand c'est la seule récompense de ce jour |
| Un virement entrant, un virement sortant, un paiement par carte | **Dépôt**, **Retrait** |

- **Les frais et l'impôt d'une ligne** sont [liés](../form.md#linked-charges) à la transaction de cette ligne : un achat, une vente, un intérêt, un dividende, un dépôt ou un retrait. Une ligne qui ne contient que des frais ou un impôt, tout comme le droit de timbre (*TAX_OPTIMIZATION*), reste une transaction de **Frais** ou d'**Impôt** à part. Les frais déjà enregistrés sans lien : [Frais issus d'un import](../linked-charges/index.md#import).
- **La date** de chaque transaction est le jour indiqué dans la colonne `date` du fichier, le jour de l'opération.
- **La devise** est celle de chaque ligne ; LibreFolio ne convertit jamais les montants.
- **Les cryptos** conservent leur ticker (par exemple `ETH`) ; les autres titres conservent leur ISIN.
- **Les lignes datées d'après aujourd'hui** ne sont pas encore réglées : elles sont écartées, listées dans une note bleue et figureront dans le prochain export.
- **Les lignes que LibreFolio n'importe pas encore** — opérations sur titres (divisions, fusions), échéances d'obligations, Saveback, cadeaux, un dividende inversé, des frais positifs — sont listées dans un avertissement orange lors de l'import, avec un lien pour ouvrir un ticket sur GitHub. Ajoutez-les manuellement si vous en avez besoin.
- **Les lignes d'un autre compte**, comme un compte *JUNIOR* d'un enfant, sont ignorées et listées dans une note bleue : exportez ce compte depuis sa propre connexion et importez-le dans un courtier qui lui est propre.

## 🗂️ L'ancien CSV néerlandais

LibreFolio lit encore un ancien CSV séparé par des points-virgules, avec des colonnes néerlandaises (`Datum`, `Transactietype`, `Waarde (netto)`, `Kosten`, `Belasting`…). Trade Republic ne l'a jamais proposé : il est produit par l'outil communautaire **pytr**, et la prise en charge dans LibreFolio a été construite à partir d'un échantillon trouvé en ligne, jamais vérifié sur un export réel. Préférez l'export des transactions ci-dessus.

- **Les colonnes de frais et d'impôt (*Kosten*, *Belasting*) ne sont pas importées** : la ligne elle-même est importée, et un avertissement orange liste les lignes qui comportent des frais ou un impôt, avec un lien pour ouvrir un ticket sur GitHub.
- **Vous n'êtes pas sûr que la valeur nette soit vraiment nette** : consultez [Vérifier le montant net](#check-the-net-amount) ci-dessous.

### 🔍 Vérifier le montant net {: #check-the-net-amount }

!!! warning "Nous ne savons pas si la valeur nette inclut déjà les frais et l'impôt"

    Dans le CSV néerlandais, LibreFolio importe chaque Achat ou Vente avec la colonne **`Waarde (netto)`** (« valeur nette ») comme trésorerie. Nous **ne savons pas** si cette valeur contient déjà les frais (**`Kosten`**) et l'impôt (**`Belasting`**) de la ligne.

    Un exemple simple : vous achetez des actions et Trade Republic prélève des frais de 1,00 EUR.

    - **Si la valeur nette inclut déjà les frais** (par exemple 101,00 EUR, dont 1,00 de frais),
      l'Achat est déjà correct. Ajouter manuellement les 1,00 de frais, comme le suggère l'avertissement orange, les
      compterait **deux fois**.
    - **Si la valeur nette n'inclut pas les frais** (elle affiche 100,00 EUR), la trésorerie de l'Achat est trop
      faible de 1,00 EUR, et les frais doivent être ajoutés manuellement.

    Le même raisonnement s'applique à une Vente et à l'impôt.

**Ce qu'il faut vérifier avant d'ajouter quoi que ce soit :**

1. Choisissez un Achat ou une Vente comportant des frais ou un impôt (l'avertissement orange liste ces lignes).
2. Comparez-le avec votre **relevé de compte** ou avec le total affiché par l'application Trade Republic :
   la trésorerie qui a quitté votre compte (ou qui y est entrée, pour une vente) correspond-elle à ce que LibreFolio affiche pour
   cette ligne ?
3. Si les deux **correspondent**, les frais sont déjà inclus : ne les ajoutez **pas**. Si LibreFolio affiche **moins**
   que le mouvement de trésorerie réel, ajoutez manuellement les **Kosten** et **Belasting** en tant que transactions de Frais et d'Impôt
   distinctes.

Un problème ? [Ouvrir un rapport](../../../community/contribute.md) — les contributions sont les bienvenues !
