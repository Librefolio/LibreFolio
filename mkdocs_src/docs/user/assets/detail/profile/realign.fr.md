# 🔄 Réaligner {: #refresh }

Dans l'onglet **Profil**, la barre d'outils affiche **Réaligner** là où les autres onglets affichent **Synchroniser** : cela exécute les enrichisseurs de l'actif lorsque vous le demandez et enregistre ce qui a changé. Son infobulle indique quand ils ont été lus pour la dernière fois (*dernière lecture : …*, ou *pas encore lus*). Sur un téléphone, il s'affiche uniquement sous forme d'icône, une flèche circulaire avec un point, pour que vous ne le confondiez pas avec **Synchroniser**. **Recharger**, à côté, relit ce que LibreFolio a stocké, y compris le profil.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="assets" data-name="realign-window" alt="La fenêtre Réaligner d'un actif, avec sa section Enrichisseurs"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Réaligner** ouvre une petite fenêtre avec la section **Enrichisseurs**, la même que dans la [fenêtre **Tout synchroniser**](#refresh-all), pour cet actif uniquement. Elle liste les enrichisseurs de l'actif, en signalant celui qui n'est *pas actif sur cette instance* ou encore *à configurer*, et comporte le champ **Délai d'attente** des fenêtres de synchronisation : combien de temps votre navigateur attend la réponse. Rien n'est lu avant que vous n'appuyiez sur **Démarrer** ; **Annuler** ferme la fenêtre et ne lit rien. Pendant la lecture, la section l'indique, et **Réaligner** dans la barre d'outils tourne. Vous pouvez fermer la fenêtre : la lecture continue, et l'onglet affiche les nouvelles valeurs lorsqu'elle se termine. Si la réponse prend plus de temps que le délai d'attente, la fenêtre indique que le serveur continue de lire de son côté.

À la fin, l'actif a sa ligne, et un message vous indique comment cela s'est passé :

| Ligne | Ce que cela signifie |
|---|---|
| *3 éléments de données mis à jour* | Les sources ont fourni de nouvelles valeurs ; l'onglet les affiche. |
| *rien n'a changé* | Toutes les sources ont répondu, avec les valeurs que vous aviez déjà. |
| *lu* | Une source a été lue il y a quelques instants par une autre lecture (un enregistrement ou un autre **Réaligner**), et LibreFolio a utilisé cette lecture : le profil est à jour, mais sans décompte, car cette lecture a peut-être enregistré les nouvelles valeurs en premier. |
| *aucune réponse de …* | Certaines sources ont échoué ; les données des autres ont été enregistrées. La lecture hebdomadaire réessaiera. |
| *aucun enrichisseur actif* | Tous les enrichisseurs de l'actif sont désactivés ou non configurés sur cette instance. |
| *non lu* | Rien n'a pu être lu : réessayez plus tard. |

Sans enrichisseurs, **Réaligner** est grisé et barré : son infobulle indique d'en choisir un avec **Configurer**.

## 🔁 Tous les profils ensemble {: #refresh-all }

Sur la [page Actifs](../../index.md), une synchronisation lit les prix et les enrichisseurs ensemble :

- la fenêtre **Tout synchroniser**, et la fenêtre de **Synchronisation** des lignes sélectionnées, comportent une section **Enrichisseurs** sous les prix. Le seul bouton **Démarrer** de la fenêtre synchronise les prix et lit les enrichisseurs de chaque actif qui en possède, y compris ceux d'un actif sans fournisseur de prix (dans ce cas, **Démarrer** ne s'applique qu'aux enrichisseurs). Si aucun actif n'a d'enrichisseurs, la section n'est pas affichée ;
- la **Synchronisation** d'une carte ou d'une ligne synchronise les prix de cet actif et, lorsqu'il a des enrichisseurs, les lit aussi, avec un message qui lui est propre. La carte tourne jusqu'à ce que les deux opérations soient terminées.

Les enrichisseurs sont toujours choisis actif par actif. Dans la section **Enrichisseurs** :

- Chaque source est lue lentement, ce qui peut prendre quelques minutes. Il n'y a pas de pourcentage à afficher : pendant la lecture, la section l'indique. Vous pouvez fermer la fenêtre : la lecture continue, et un message vous prévient lorsqu'elle se termine.
- À la fin, chaque actif a sa ligne : combien d'éléments de données ont été mis à jour, *rien n'a changé*, ou quelle source n'a pas répondu. Un actif dont les sources ont été lues il y a quelques instants par une autre lecture (un enregistrement ou un autre **Réaligner**) indique *lu* : cette lecture a peut-être enregistré les nouvelles valeurs en premier, il n'y a donc pas de décompte. Le message final n'indique alors aucune donnée non plus.

## 🧭 Aucun enrichisseur configuré {: #no-enricher }

Un actif sans enrichisseurs affiche, en haut de l'onglet, l'encadré **Aucun enrichisseur configuré** : les données de l'onglet ont été saisies à la main ou sont arrivées lors de la création de l'actif, et rien ne les tient à jour. Son bouton **Configurer** ouvre le formulaire de l'actif avec la fenêtre **Enrichisseurs de l'actif** déjà au premier plan ([Choisir les enrichisseurs](enrichers.md#choose-enrichers)).

## 🔗 Vérifier une valeur sur sa source {: #enricher-sources }

En bas de l'onglet, l'encadré **Enrichisseurs de l'actif** liste les enrichisseurs de l'actif dans leur ordre, **#1**, **#2**…, chacun avec son icône et son nom. L'ordre correspond à leur [priorité](enrichers.md) : pour chaque élément, le premier enrichisseur qui le possède l'emporte.

À côté de chaque enrichisseur :

- **Ouvrir** ouvre la page propre à cette source pour cet actif, dans un nouvel onglet, afin que vous puissiez vérifier à l'œil une valeur du profil par rapport à la source. Par exemple, Borsa Italiana pour IT0005634800 ouvre `https://www.borsaitaliana.it/borsa/search/scheda.html?code=IT0005634800&lang=it`.
- **Aucune page pour cet actif** signifie qu'il n'y a aucune page à ouvrir. ESMA (FIRDS), un registre public, n'en a pas pour un instrument donné. Un enrichisseur qui n'est plus installé, ou qui a été désactivé par l'administrateur (**Les fournisseurs actifs** dans [Configuration : Comptes et recherche d'actifs](../../../../admin/configuration_accounts/index.md)), conserve sa place dans la liste mais n'a pas de lien, et affiche son code au lieu de son nom.

Un actif sans enrichisseurs n'a pas d'encadré de ce type : voir [Aucun enrichisseur configuré](#no-enricher).

---

## 🔗 Voir aussi

- 🗂️ **[Classification](../classification.md)** — La distribution sectorielle et géographique en détail
- ➕ **[Créer et modifier](../../create-edit/index.md)** — Le formulaire de l'actif, où les enrichisseurs sont choisis
- 🔌 **[Fournisseurs](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko et les autres sources
- 🕐 **[Planificateur de données de marché](../../../../admin/settings/scheduler.md#market-data-scheduler)** — Pour les administrateurs : le jour et l'heure de la lecture hebdomadaire
