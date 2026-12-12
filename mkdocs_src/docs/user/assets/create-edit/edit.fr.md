# 🛠️ Modifier un actif {: #editing-an-asset }

1. Sur la [page de détail](../detail/index.md) de l'actif, cliquez sur **Modifier** (✏️).
2. Changez ce qu'il faut dans le formulaire **Modifier l'actif**.
3. Cliquez sur **Enregistrer les modifications**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="edit-modal" alt="Le formulaire Modifier l'Actif d'un actif existant"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Le fournisseur de prix a sa propre page : [Changer ou retirer le fournisseur](provider.md#changing-or-removing-the-provider).

---

## 💱 Changer la devise {: #changing-the-currency }

Une nouvelle **Devise** est toujours autorisée. Mais les prix et les événements sont stockés dans la devise dans
laquelle ils ont été cotés, de sorte que les anciens ne peuvent pas rester à côté des nouveaux : changer la devise
supprime une partie de ce qui est stocké pour l'actif.

| Stocké pour l'actif | Après le changement |
|----------------------|------------------|
| Son **historique de prix** | Supprimé |
| Ses **dividendes, intérêts et autres événements**, saisis par vous ou par le fournisseur | Supprimés |
| Vos **transactions** | Toujours **conservées**. Celles liées à un événement supprimé restent, mais perdent ce lien |
| Ses **divisions** | **Conservées**, avec les transactions qui y sont liées : une division est un ratio, identique dans toute devise |

1. Changez la **Devise** et cliquez sur **Enregistrer les modifications**. Le formulaire demande au serveur ce qui serait supprimé.
2. Si quelque chose le serait, la fenêtre **Changer la devise de l'actif** le liste : les points de prix avec leur
   période, les événements manuels et ceux du fournisseur, les transactions qui perdent leur lien, les divisions qui restent.
3. Téléchargez une **sauvegarde** des prix et des événements (CSV ou JSON), si vous le souhaitez.
4. Cliquez sur **Supprimer et changer la devise**, ou sur **Annuler** pour laisser l'actif tel qu'il était.

Si rien ne serait supprimé, le changement est simplement enregistré. Si la réponse du serveur ne peut pas être lue, le
formulaire affiche l'erreur et n'enregistre rien.

!!! example "De GBP à EUR"

    Un actif en GBP a 800 prix et 4 dividendes ; vous avez enregistré 4 transactions de dividende dessus. Après le
    passage à l'EUR, les prix et les 4 événements sont supprimés. Les 4 transactions restent, sans événement lié.

Après le changement, un actif qui a un fournisseur télécharge à nouveau ses prix, à partir de la date la plus ancienne
que vous aviez, dans la nouvelle devise. Sans fournisseur, vous importez vous-même les prix à nouveau. Reliez les
transactions en une seule fois avec [Relier les événements](../../transactions/relink-events.md).

---

## 🏷️ Modifier les identifiants {: #one-instrument-several-codes }

Un même titre peut avoir plusieurs codes. LibreFolio conserve **un seul actif** qui les regroupe tous, sous
**Plus d'informations** dans le formulaire de l'actif :

- **Identifiants** : les codes principaux, un par type (ISIN, ticker…). **Ajouter un identifiant** ajoute une ligne et
  **Interroger le fournisseur** les récupère. Cochez plusieurs lignes et **Supprimer** apparaît à côté
  du titre de la section ; ce bouton demande confirmation avant de les retirer.
- **Autres identifiants** : tout code supplémentaire ou libellé de courtier. Saisissez-en un et appuyez sur Entrée,
  virgule, point-virgule ou Tabulation. Ces codes sont recherchables et aident à reconnaître l'actif lors d'imports
  ultérieurs.

!!! tip "Gardez le code coté comme ISIN principal"

    Un prix est la valeur de la dernière transaction ; seul un code négociable a donc un prix. Placez ce code dans
    **ISIN** et tout le reste dans **Autres identifiants**, sinon aucun fournisseur ne peut valoriser l'actif.

### 🏛️ Obligations d'État italiennes pour particuliers (BTP Valore, BTP Più, BTP Italia)

Ces obligations sont souscrites sous un ISIN et négociées sous un autre :

| Phase | Code | Ce qu'il permet |
|---|---|---|
| Souscription à l'émission | l'ISIN « CUM » | Ouvre droit à la **prime de fidélité** si vous conservez jusqu'à l'échéance. **Non négociable**, donc aucun fournisseur ne le cote |
| Marché secondaire | un ISIN différent | Négocié librement et **coté** : c'est celui qui a un prix |

Conservez les deux codes sur un seul actif :

1. Placez l'**ISIN de marché** dans **ISIN**.
2. Placez l'**ISIN CUM** dans **Autres identifiants**.
3. Enregistrez la **prime de fidélité**, lorsqu'elle est versée, comme une transaction **Intérêt** sur cet actif.
   Cela fonctionne aussi après l'échéance : un actif désactivé reste sélectionnable.

Lorsqu'un import apporte le code CUM pour un actif qui porte celui du marché, LibreFolio demande quel code doit
être principal et conserve l'autre sous **Autres identifiants**.

---

## 🧲 Fusionner des actifs en double {: #merge-duplicate-assets }

Si le même instrument a fini par donner deux actifs, chacun détient une partie de son historique. Pour en replier un
dans l'autre :

1. Sur la page **Actifs**, utilisez **Fusionner avec…** sur l'actif qui doit disparaître : le bouton de
   sa carte, ou le menu contextuel dans le tableau.
2. Choisissez l'actif à conserver (y compris les actifs inactifs) et cliquez sur **Continuer**.
3. Lisez **Ce qui est transféré** : les décomptes exacts de transactions, de prix et d'événements. Lorsque les deux actifs
   ont un code différent du même type, choisissez celui qui prévaut.
4. Cliquez sur **Fusionner et supprimer**. Le premier actif est supprimé ; cette action est irréversible.

Pour un jour où les deux ont un prix, c'est le prix de l'actif conservé qui l'emporte ; de même pour son fournisseur de
prix, s'il en a un. Aucun identifiant n'est perdu : chaque code de l'actif supprimé remplit un champ vide de l'actif
conservé ou rejoint ses **Autres identifiants**. Les événements identiques sont fusionnés.

Pendant un import, lorsque deux de vos actifs portent l'ISIN d'un titre, la carte **Résoudre les actifs** indique *Deux
actifs enregistrés correspondent à ce titre* et propose **Fusionner**. La seule correspondance des noms ne déclenche jamais cette proposition de fusion.

---

## 🔗 Voir aussi

- 🔌 **[Fournisseur de prix](provider.md)** — le connecter, le vérifier, le changer ou le retirer
- 🔁 **[Relier les événements](../../transactions/relink-events.md)** — relier à nouveau les transactions à leurs événements
