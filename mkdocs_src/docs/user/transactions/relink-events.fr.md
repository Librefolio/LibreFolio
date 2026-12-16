# 🔁 Relier les événements {: #relink-events }

Un dividende, un paiement d'intérêts ou un ajustement peut être lié à l'**événement** de l'actif : le dividende annoncé par le fournisseur, une division… **Relier les événements** trouve les transactions sans événement et propose l'événement à lier.

Une transaction perd son événement lorsque [le changement de devise d'un actif](../assets/create-edit/edit.md#changing-the-currency) supprime cet événement. Un dividende que vous avez enregistré avant que son événement ne soit téléchargé n'en a jamais eu.

---

## 🔗 Lier les événements

1. Sur la page **Transactions**, cliquez sur **Relier les événements** dans la barre d'outils au-dessus du tableau.
2. Lisez les trois groupes (ci-dessous) : chaque ligne associe une transaction à l'événement qu'elle pourrait recevoir.
3. **Relier** une ligne, **Choisir l'événement** lorsqu'il y en a plusieurs, ou **Créer l'événement** lorsqu'il n'y en a aucun.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="transactions" data-name="relink-events-modal" alt="La fenêtre Relier les événements avec ses trois groupes, Avec un événement, Sans événement et Plusieurs événements : chaque ligne contient la transaction, sa date et son mouvement, l'événement trouvé et l'action, Relier, Créer l'événement ou Choisir l'événement" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

La fenêtre liste, du plus récent au plus ancien, vos **dividendes, paiements d'intérêts et ajustements** qui portent sur un actif et n'ont aucun événement, chez les courtiers où vous êtes au moins éditeur. Rien n'est lié tant que vous ne cliquez pas.

| Groupe | Signification | Ce que vous pouvez faire |
|-------|---------|-----------------|
| **Avec un événement** | Exactement un événement du même actif, le même jour, du type correspondant | **Relier** la ligne, ou **Tout relier** |
| **Sans événement** | L'actif n'a aucun événement de ce type ce jour-là | **Créer l'événement** (ou **Tout créer**) : saisissez sa valeur ; l'événement est créé et la ligne liée |
| **Plusieurs événements** | Plus d'un candidat | **Choisir l'événement** : choisissez-en un dans la liste, puis **Relier** |

Un groupe sans transaction n'est pas affiché. L'action de chaque ligne figure aussi dans le menu contextuel (clic droit) ; sur un téléphone, appuyez longuement dessus.

!!! example "Un dividende du 12 mars"

    Vous avez enregistré un dividende de 25,00 EUR le 12 mars. L'actif possède un événement de dividende daté du 12 mars : la ligne se trouve dans **Avec un événement**, et **Relier** les associe.

---

## ☑️ Agir sur plusieurs lignes

- **Tout relier** et **Tout créer** agissent sur les lignes qui restent après les filtres du groupe et indiquent le nombre de lignes concernées.
- Pour n'agir que sur certaines lignes, cochez-les dans les deux premiers groupes. La barre au-dessus des tableaux affiche **Relier** et **Créer l'événement**, chacune de ces actions indiquant le nombre de lignes qu'elle traite.
- Les lignes liées quittent la liste. Les autres lignes cochées restent cochées ; ainsi, après **Relier**, la barre propose toujours **Créer l'événement** pour les lignes restantes.

Lorsque vous faites défiler la fenêtre vers le bas, la barre se déplace en bas de la fenêtre ; sur cette barre, **Échap** efface la sélection et laisse la fenêtre ouverte.

??? info "Quand un lien est refusé"

    - **Tout relier** lie ses lignes en une seule sauvegarde : si l'une d'elles est refusée, aucune n'est liée.
    - Après **Créer l'événement**, une ligne n'est liée que si, à ce moment-là, son jour compte exactement un événement correspondant. Une ligne qui aboutit à plusieurs événements attend **Choisir l'événement**.
    - Si le lien est refusé, les événements créés sont conservés et les lignes apparaissent sous **Avec un événement**, prêtes à être reliées avec **Relier**.

---

## 📅 L'événement doit tomber le même jour

Un candidat n'est proposé que s'il tombe **le même jour** que la transaction, pour le même actif et du type correspondant : un dividende avec un dividende, un paiement d'intérêts avec un événement d'intérêts ou d'échéance, un ajustement avec un ajustement de prix ou une division.

!!! example "Un dividende crédité deux jours plus tard"

    Votre courtier a crédité le dividende le **12 mars** ; l'événement est daté du **10 mars**. La ligne se trouve dans **Sans événement**, avec l'événement *à créer*. Pour utiliser à la place l'événement du 10 mars, ouvrez la transaction et choisissez-le vous-même dans **Événement lié** ([Formulaire de transaction](form.md)).

---

## 🔗 Voir aussi

- 💸 **[Transactions](index.md)** — la liste, ses filtres et ses actions
- ✏️ **[Changer la devise](../assets/create-edit/edit.md#changing-the-currency)** — ce qui supprime les événements d'un actif
