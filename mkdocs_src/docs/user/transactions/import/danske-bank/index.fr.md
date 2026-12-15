# 📥 <img src="https://danskebank.fi/favicon.ico" alt=""> Danske Bank

!!! warning "Alpha — élaboré avec un utilisateur, en cours d'amélioration"

    Ce plugin est une **première version**, construite à partir des exports d'un seul compte, partagés dans
    [l'issue #26](https://github.com/Librefolio/LibreFolio/issues/26). Vérifiez chaque ligne importée. Si vos
    fichiers diffèrent, ou si une ligne est importée d'une manière qui semble incorrecte, veuillez ouvrir une nouvelle
    issue et mentionner #26.

LibreFolio importe le **compte d'épargne en actions** (*osakesäästötili*) de **Danske Bank Finlande**. La banque le divise en **deux exports**, et aucun ne suffit à lui seul :

- les **opérations sur titres** (XLSX) : les transactions, les dividendes et les scissions, avec les quantités et les prix — mais pas les dépôts, les retraits ni le solde ;
- le **relevé du compte espèces** (CSV) : chaque mouvement d'espèces et le solde — mais pas les quantités.

Vous les téléversez donc **ensemble** : LibreFolio les lit comme un seul **lot de rapports**, associe chaque transaction à son paiement et vérifie ses soldes par rapport à ceux de la banque.

---

## 📤 Ce qu'il faut exporter {: #what-to-export }

| Export (nom dans LibreFolio) | Où dans l'eBanking | Format | Jusqu'où remonter |
|:--|:--|:--|:--|
| **Opérations sur titres** (`Transactions.xlsx`) | **Sijoitukset → Tapahtumat** | XLSX | au plus **un an** par export |
| **Relevé du compte espèces** | les transactions du compte espèces de votre compte d'épargne en actions | CSV | jusqu'à **cinq ans** |

- Opérations sur titres : **toute l'année** que la banque autorise.
- Relevé du compte espèces : la même période, à partir de la veille, et idéalement **quelques jours au-delà** de sa fin — les transactions sont réglées quelques jours ouvrés après leur réalisation.
- Le relevé du compte espèces doit être le **CSV** des mouvements du compte, avec les colonnes `Pvm`, `Saaja/Maksaja`, `Määrä`, `Saldo` et `Tila` (et `Tarkastus`), séparées par `;`. Conservez `Saldo` : LibreFolio le compare à ses propres liquidités.
- Importez les fichiers **tels que téléchargés**, sans les réenregistrer dans Excel.

---

## 🧺 Téléversez les deux fichiers ensemble

1. Ouvrez l'**[assistant d'importation](../how-to/index.md)**, déposez **les deux** fichiers dans **Téléverser**, affectez-les à votre courtier Danske Bank et cliquez sur **Suivant : Sélectionner les fichiers**.
2. Dans **Sélectionner les fichiers**, les deux fichiers forment **une seule carte**, déjà cochée : vérifiez qu'elle indique **Complet**.
3. Cliquez sur **Analyser** : LibreFolio fusionne les deux fichiers en un **fichier combiné**. Son détail, **Correspondance titres ↔ espèces**, montre comment les transactions ont été associées à leurs paiements, et pourquoi une ligne a été écartée.
4. Poursuivez comme d'habitude jusqu'à **Importer N transactions**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-card" alt="Carte du lot Danske Bank dans Sélectionner les fichiers" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-pairing" alt="Correspondance titres ↔ espèces, dans le détail d'analyse du lot" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Les fichiers téléversés ensemble depuis la page [Fichiers](../../../files/index.md#broker-reports) ou via le formulaire **Rapports téléversés** d'un courtier forment eux aussi un lot.

### 🧩 Si un fichier manque

- **Vous n'avez déposé qu'un seul fichier ?** **Suivant : Sélectionner les fichiers** vous maintient sur **Téléverser**, en nommant l'export manquant et sa période. Déposez-le ici : il rejoint le **même lot**.
- **Vous continuez sans lui ?** La carte affiche **Un fichier manque** et propose **Téléverser le fichier manquant**. Pendant ce temps, le lot coché bloque **Analyser** : décochez-le pour importer d'abord vos autres fichiers.
- **Les fichiers téléversés à des moments différents ne rejoignent jamais le même lot.** Téléversez à nouveau le fichier manquant avec **Téléverser le fichier manquant** sur la bonne carte, puis supprimez l'ancienne copie isolée.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-missing" alt="Carte du lot affichant Un fichier manque, avec Téléverser le fichier manquant" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔀 Comment le lot est lu {: #how-the-set-is-read }

Normalement, il n'y a rien à modifier : **Lire comme**, dans l'en-tête de la carte, affiche **Danske Bank (détecté)**.

- **Un fichier qui n'appartient pas au lot**, comme un relevé d'un autre compte : choisissez **Retirer du lot** dans son menu **⋮**. Il passe sous **Autres fichiers de ce courtier** ; pour le remettre, choisissez *Danske Bank* dans sa colonne **Plugin** à cet endroit.
- **Un lot coché en partie seulement** (sa case affiche un tiret) bloque **Analyser** : cliquez sur la case pour le cocher entièrement ou le décocher.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-read-as" alt="Carte du lot avec la liste Lire comme ouverte" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="brokers" data-name="import-report-set-file-menu" alt="Carte du lot avec le menu ⋮ d'un fichier ouvert" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🗓️ Importez au moins une fois par an

L'export sur titres ne remonte qu'à un an ; importez donc **au moins une fois par an**, chaque nouvel export sur titres remontant jusqu'où le précédent s'arrêtait. Vous avez sauté plus d'un an ? Cette période est une [lacune](../how-to/align-with-the-bank.md#gaps) : ses dépôts, retraits, impôts, frais et intérêts sont tout de même importés avec leur propre date à partir du relevé du compte espèces, tandis que ses transactions sont résumées dans la correction **Après l'écart**.

Les chevauchements ne posent pas de problème : ce que LibreFolio détient déjà est masqué dans la **Vérification** (*N déjà dans LibreFolio (masqués)*) ou arrive décoché comme [doublon](../index.md#duplicate-detection).

??? info "Données d'une version antérieure"

    - **Exports dans aucun lot.** Un export téléversé avec une version de LibreFolio antérieure à 1.2 ne peut pas être lu seul : l'assistant laisse **Analyser** désactivé tant qu'il est sélectionné. Téléversez à nouveau tous les exports du lot ensemble, puis sélectionnez ce lot ; les anciennes copies peuvent être supprimées.
    - **Les transactions importées avec LibreFolio 1.2** portent le jour du mouvement d'argent, et non celui où vous avez opéré ; importées à nouveau, elles compteraient deux fois. Une seule fois, supprimez les transactions Danske Bank créées par ces imports, les corrections `gap_fix` aussi, et importez à nouveau tout le lot. Ou importez seulement à partir du lendemain du dernier jour importé.
    - **Les transactions importées avant la séparation des commissions** arrivent désormais avec un montant différent et compteraient deux fois. Une seule fois, supprimez les transactions Danske Bank importées à partir de ces fichiers, puis importez à nouveau les fichiers. Les dépôts, retraits, dividendes et impôts sont reconnus comme avant.

---

## 📝 Ce qui est importé

| Dans vos fichiers | Importé comme |
|:--|:--|
| Un achat (`Määrä` positif) et son paiement `Osto …` | **Achat** |
| Une vente (`Määrä` négatif) et son paiement `Myynti …` | **Vente** |
| `Tuotto` et son crédit | **Dividende** |
| Un libellé dont le premier mot est `Nosto` (p. ex. `Nosto osakesäästötililtä`) | **Retrait** |
| Un libellé dont le premier mot est `Vero` (p. ex. `Vero osakesäästötililtä`) | **Impôt**, [lié](../../linked-charges/index.md) au retrait de son jour lorsqu'il n'y en a qu'un seul |
| `Palvelumaksu…` (frais de service) | **Frais** |
| Un libellé dont le premier mot est `Korko` ou `Hyvityskorko` | **Intérêts** |
| Tout autre crédit (seul votre propre argent peut être versé) | **Dépôt**, listé dans un avis |
| Tout autre débit, ou un libellé connu avec le signe opposé | **Non importé**, écarté comme *type inconnu* avec un avis |
| `Jakautuminen, vanha` / `uusi` (une scission) | **Ajustements** sans espèces : voir [Scissions](#demergers) |

- Chaque transaction est enregistrée au **jour où vous l'avez réalisée** (`Kauppapäivä`), et non le jour où la banque déplace l'argent. Les mouvements d'espèces gardent leur date dans le relevé du compte espèces.
- Les montants sont en **euros**, tels que la banque les a écrits.
- Un **Impôt** lié à son retrait empêche ce retrait de fusionner en un transfert dans l'espace de travail groupé : déliez d'abord l'impôt, puis fusionnez ([Frais liés dans l'espace de travail](../../bulk-workspace.md#bulk-linked-charges)).
- Les fichiers ne donnent ni ISIN ni ticker : confirmez chaque titre dans le [mappage des actifs](../index.md#asset-mapping) de l'assistant.
- Vérifiez les transactions appariées qu'un avis signale parce que leurs noms diffèrent.

### 🧾 Lignes écartées et avertissements

**Chaque ligne est prise en compte.** Une ligne écartée, comme une transaction réglée après la fin du relevé, est comptée dans le détail du lot avec sa raison. Les avis de l'importateur la listent.

Une ligne dont le statut est inconnu de LibreFolio arrive avec un **avertissement** et un lien pour ouvrir une issue sur GitHub : merci d'en ouvrir une. Si la ligne est un mouvement réel, ajoutez-la à la main en attendant. La [référence développeur](../../../../developer/backend/brim/danske_bank/index.md) liste chaque raison et chaque avis.

### 💶 Les frais sont inclus dans les montants des transactions

Les fichiers donnent **un total par transaction**, commission incluse. LibreFolio compare ce total à quantité × prix de la transaction :

- **L'écart peut être une commission** (non négatif, et d'au plus 15 € ou 1 % de la transaction, selon la plus grande des deux valeurs) : la transaction est enregistrée à quantité × prix, et l'écart devient des **Frais** [liés à la transaction](../../linked-charges/index.md). Une note bleue liste ces transactions.
- **Aucun écart** : la transaction est enregistrée telle quelle.
- **Quantité × prix n'explique pas le total** (le prix est dans une autre devise, ou vaut 0) : l'étape **Corrections** vous interroge sur cette transaction.

Lorsque le prix est dans une devise proche de l'euro, quantité × prix peut ressembler à un montant en euros et la transaction est divisée avec une mauvaise commission : vérifiez la commission de ces transactions.

!!! example "Un achat avec sa commission"

    10 actions à 50,00 € payées 509,00 € deviennent un **Achat** de −500,00 et des **Frais** de −9,00. Ensemble, ils forment le total que la banque a déplacé, votre trésorerie ne change donc pas.

À l'étape **Corrections**, choisissez **Séparer le prix des frais ?**, puis **Appliquer la correction**, avec les montants de la confirmation de transaction dans l'eBanking. Ou **Conserver tel qu'enregistré** : la transaction garde son montant total, et votre trésorerie est juste dans les deux cas. **Conserver les N lignes restantes telles quelles** règle le reste en un clic.

### ✂️ Scissions {: #demergers }

Une scission (`Jakautuminen`) arrive sous forme d'**ajustements sans espèces** : l'ancienne ligne (`vanha`) retire vos anciennes actions, chaque nouvelle ligne (`uusi`) en ajoute de nouvelles. Dans l'éditeur, chaque nouvelle ligne a besoin de son **coût par action** ; **Tout enregistrer** l'attend.

!!! example "Le coût d'une nouvelle ligne"

    Vos anciennes actions ont coûté 1 000 €. L'administration fiscale finlandaise ([vero.fi](https://www.vero.fi/)) attribue 20 % de ce coût à la nouvelle société, et vous recevez 50 nouvelles actions : chacune coûte 1 000 × 20 % ÷ 50 = 4,00 €.

---

## 🏦 S'aligner sur la banque {: #align-with-the-bank }

Après la **Revue**, l'étape [S'aligner sur la banque](../how-to/align-with-the-bank.md) compare les liquidités et les actions que LibreFolio détiendra avec ce que déclare la banque, et propose les corrections. Pour un lot Danske Bank, le [point de départ](../how-to/align-with-the-bank.md#per-bank) tombe la veille de l'export sur titres.

### 📅 Si votre relevé du compte espèces commence plus tard {: #cash-statement-starts-later }

Lorsque le relevé du compte espèces commence après l'export sur titres, le point de départ tombe tout de même la veille de l'export sur titres, et reprend le solde à partir duquel votre relevé du compte espèces commence.

- Une transaction réalisée avant le début du relevé du compte espèces et réglée à l'intérieur de celui-ci est importée comme d'habitude, au jour où vous l'avez réalisée.
- Une transaction déjà réglée avant le début du relevé du compte espèces ne peut pas être importée individuellement : un avis la liste, et son argent est déjà dans le solde initial. Ses actions aussi, lorsque vos fichiers prouvent la position ; sinon, vérifiez ce titre sur le site web de la banque.

Pour que chaque transaction soit importée à son propre jour, exportez le relevé du compte espèces à partir de la veille de l'export sur titres.

---

## 🔗 Référence développeur

→ [Importateur Danske Bank (référence développeur)](../../../../developer/backend/brim/danske_bank/index.md)
