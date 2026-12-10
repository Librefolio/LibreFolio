# 🛠️ Modifier un actif {: #editing-an-asset }

Sur la [page de détail](../detail/index.md) de l'actif, cliquez sur **Modifier** (✏️), changez ce qu'il faut dans le
formulaire **Modifier l'actif**, puis cliquez sur **Enregistrer les modifications**.

## 💱 Changer la devise {: #changing-the-currency }

Une nouvelle **Devise** est toujours autorisée, mais les prix et les événements sont stockés dans la devise dans
laquelle ils ont été cotés, de sorte que les anciens ne peuvent pas rester à côté des nouveaux. Changer la devise
supprime une partie de ce qui est stocké pour l'actif, et conserve le reste :

| Stocké pour l'actif | Après le changement |
|----------------------|------------------|
| Son **historique de prix** | Supprimé |
| Ses **dividendes, intérêts et autres événements**, ceux que vous avez saisis et ceux générés par le fournisseur | Supprimés |
| Vos **transactions** | Toujours **conservées**. Celles liées à un événement supprimé restent, mais perdent ce lien |
| Ses **divisions** | **Conservées**, ainsi que les transactions qui y sont liées : les ajustements d'une division gardent leur lien et leur coût |

Une division est un ratio, et non une somme d'argent ; elle a donc la même signification dans toute devise.

Avant tout enregistrement, le formulaire demande au serveur ce qui serait supprimé. Si la réponse ne peut pas être lue, le
formulaire affiche l'erreur et n'enregistre rien. Si rien ne serait supprimé (l'actif n'a encore ni prix, ni événements,
ni transactions liées), le changement est simplement enregistré. Si quelque chose le serait, une fenêtre **Changer la
devise de l'actif** le liste :

- les **points de prix** qui seront supprimés, avec la période qu'ils couvrent ;
- les **événements manuels** et les **événements générés par le fournisseur** qui seront supprimés ;
- les transactions qui **perdent leur lien avec un événement supprimé** (les transactions elles-mêmes sont conservées) ;
- les **événements de division** qui restent, avec les transactions qui y sont liées.

Rien n'est supprimé avant que vous cliquiez sur **Supprimer et changer la devise** ; **Annuler** laisse l'actif tel
qu'il était. La fenêtre vous permet aussi de télécharger d'abord une **sauvegarde** des prix et des événements (CSV ou
JSON), lorsqu'il y en a.

Après le changement, si l'actif a un fournisseur et qu'il avait des prix, ceux-ci sont téléchargés à nouveau depuis le
fournisseur, à partir de la date la plus ancienne que vous aviez, dans la nouvelle devise. Sans fournisseur, vous
importez vous-même les prix à nouveau. Les transactions qui ont perdu le lien avec un événement peuvent être reliées à
nouveau en une seule fois : voir [Relier à nouveau les événements](../../transactions/relink-events.md).

Changer ou retirer le fournisseur obéit à ses propres règles, ci-dessous.

## 🏷️ Modifier les identifiants {: #one-instrument-several-codes }

Un même titre peut avoir plusieurs codes. LibreFolio conserve **un seul actif** qui les regroupe tous, sous
**Plus d'informations** dans le formulaire de l'actif :

- **Identifiants** : les codes principaux, un par type (ISIN, ticker…). **Ajouter un identifiant** ajoute une ligne et
  **Interroger le fournisseur** les récupère. Cochez plusieurs lignes et **Supprimer**, avec leur nombre, apparaît à côté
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

Pour vendre avant l'échéance, l'obligation est convertie vers le code de marché. Conservez les deux codes sur un seul
actif :

1. Placez l'**ISIN de marché** dans **ISIN**.
2. Placez l'**ISIN CUM** dans **Autres identifiants**.
3. Enregistrez la **prime de fidélité**, lorsqu'elle est versée, comme une transaction **Intérêt** sur cet actif.
   Cela fonctionne aussi après l'échéance : un actif désactivé reste sélectionnable.

Lorsqu'un import apporte le code CUM pour un actif qui porte celui du marché, LibreFolio demande quel code doit
être principal et conserve l'autre sous **Autres identifiants**.

## 🧲 Fusionner des actifs en double

Si le même instrument a fini par donner deux actifs, chacun détient une partie de son historique. Pour en replier un
dans l'autre :

1. Sur la page **Actifs**, utilisez **Fusionner avec…** sur l'actif qui doit disparaître : le bouton de
   sa carte, ou le menu contextuel dans le tableau.
2. Choisissez l'actif à conserver (y compris les actifs inactifs) et cliquez sur **Continuer**. Pour un jour où les deux ont un prix,
   c'est le prix de l'actif conservé qui l'emporte ; de même pour son fournisseur de prix, s'il en a un.
3. Lisez **Ce qui est transféré** : les décomptes exacts de transactions, de prix et d'événements. Lorsque les deux actifs
   ont un code différent du même type, choisissez celui qui prévaut.
4. Cliquez sur **Fusionner et supprimer**. L'actif à fusionner est supprimé ; cette action est irréversible.

Aucun identifiant n'est perdu : chaque code de l'actif supprimé remplit un champ vide de l'actif conservé ou rejoint
ses **Autres identifiants**. Les événements identiques sont fusionnés.

Pendant un import, lorsque deux de vos actifs portent l'ISIN d'un titre, la carte **Résoudre les actifs** de l'assistant d'importation indique *Deux
actifs enregistrés correspondent à ce titre* et propose **Fusionner**. La seule correspondance des noms ne déclenche jamais cette proposition de fusion.
