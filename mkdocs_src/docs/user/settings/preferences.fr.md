# 🎛️ Préférences utilisateur

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="user-preferences" alt="L'onglet Préférences : Affichage, Devise, Apparence et Prise en main à gauche, puis Langue, Devise par défaut, Thème, Forme des lignes et la carte Prise en main et guides">
</div>

L'onglet **Préférences** contrôle **l'apparence et le comportement de l'application pour vous** — les modifications ne s'appliquent qu'à votre compte. Votre identité (nom d'utilisateur, e-mail, avatar, mot de passe) se trouve dans l'onglet **[Profil](profile/index.md)**.

## ⚙️ Les paramètres {: #settings }

Choisissez une catégorie dans la barre latérale — sur un téléphone, dans le menu **Catégorie** — pour n'afficher que ses paramètres ;
**Tous les paramètres** affiche tout.

Chaque paramètre part d'une valeur par défaut que votre administrateur choisit pour toute l'instance ; une modification s'applique dès que vous
l'**enregistrez**.

### 🌍 `Langue` {: #language }

La langue de l'interface : 🇬🇧 English, 🇮🇹 Italiano, 🇫🇷 Français ou 🇪🇸 Español, dans la catégorie **Affichage**. Elle s'applique dès que vous l'enregistrez, et détermine aussi la façon dont les nombres et les dates sont écrits.

**Par défaut**: la langue par défaut de l'instance, l'anglais sauf si votre administrateur l'a modifiée
([Langue par défaut](../../admin/settings/what_each_setting.md#setting-default-language)).

!!! info "🌍 Les nombres et les dates suivent la langue de l'interface"

    Les montants, les pourcentages et les dates s'écrivent comme les écrit la langue de l'interface : par exemple `14.788,01` et
    `12 ott 2026` en italien, `14 788,01` et `12 oct. 2026` en français, `14.788,01` et `12 oct 2026` en espagnol.

    Votre navigateur n'ajoute que sa région, et uniquement lorsqu'il utilise la même langue. En anglais, un navigateur réglé sur l'anglais américain écrit `14,788.01` et `Oct 12, 2026` ; un navigateur dans une autre langue obtient le format britannique, `14,788.01` et `12 Oct 2026`.

### 💰 `Devise par défaut` {: #default-currency }

Votre propre devise de référence, dans la catégorie **Devise**. Le Tableau de bord, la page Courtiers et la page de chaque courtier, ainsi que l'onglet **Corrélation** de la page Actifs s'ouvrent dans cette devise, et l'export IA d'une paire de devises l'utilise aussi ; une devise que vous choisissez sur le Tableau de bord reste active pour la session. Elle est également proposée lorsque vous créez un nouvel élément : un actif, le premier solde de trésorerie d'un nouveau courtier, un plan PAC. Ce menu liste toutes les devises.

**Par défaut**: la devise par défaut de l'instance, EUR sauf si votre administrateur l'a modifiée
([Devise par défaut](../../admin/settings/what_each_setting.md#setting-default-currency)).

### 🎨 `Thème` {: #theme }

☀️ Clair, 🌙 Sombre ou 🖥️ Auto (suit votre système d'exploitation), dans la catégorie **Apparence**. Il est conservé avec votre compte, il vous suit donc dans chaque navigateur et sur chaque appareil. Le bouton soleil/lune de l'en-tête ne change toujours que ce navigateur.

**Par défaut**: le thème par défaut de l'instance, Auto sauf si votre administrateur l'a modifié
([Thème par défaut](../../admin/settings/what_each_setting.md#setting-default-theme)). Tant que vous n'en choisissez pas un, un badge **Global** s'affiche à côté ; le bouton **↺** à côté d'un thème que vous avez choisi revient à cette valeur par défaut une fois que vous **enregistrez**.

### 📈 `Forme des lignes` {: #line-shape }

La forme de chaque ligne de graphique : segments, escaliers ou courbe lissée. Un graphique peut avoir sa propre forme dans ses paramètres de graphique. À quoi ressemblent les formes : **[Graphiques du tableau de bord](../dashboard/charts/growth.md#line-shape)**.

**Par défaut**: la forme de ligne par défaut de l'instance, segments sauf si votre administrateur l'a modifiée
([Forme de ligne des graphiques par défaut](../../admin/settings/what_each_setting.md#setting-default-chart-line-shape)). Tant que vous n'en choisissez pas une, un badge **Global** s'affiche à côté ; **↺** revient à cette valeur par défaut une fois enregistrée.

!!! tip "Menus de devises sur le Tableau de bord et les pages d'actif"

    Les menus de devises du **Tableau de bord** et d'une page d'actif sont plus courts que **Devise par défaut** : ils ne proposent que les devises de vos paires FX, et **Créer une paire FX…** en bas de la liste ajoute une paire manquante. Voir **[Tableau de bord](../dashboard/index.md)**.

## 💾 Enregistrement, annulation, réinitialisation

Chaque champ conserve son propre état :

- Modifiez un champ : il affiche **Enregistrer** et **Annuler** ; l'en-tête propose **Tout enregistrer** et **Tout annuler**
  pour tous les champs modifiés.
- Lorsqu'une valeur enregistrée diffère de la **valeur par défaut de l'instance** (définie par votre administrateur dans les
  [Paramètres globaux](../../admin/settings/index.md)), un bouton orange **Réinitialiser par défaut** apparaît : il
  remet la valeur par défaut dans le champ, prête à être enregistrée. **Tout réinitialiser par défaut** le fait pour chaque
  champ.

---

## 🧭 Prise en main et guides {: #onboarding-and-guides }

La catégorie **Prise en main** liste tous les guides, regroupés selon l'endroit où ils apparaissent. Chacun affiche son
statut — **En attente**, **Terminé** ou **Ignoré** — et la version que vous avez vue.
**Nouvelle version à consulter** signifie qu'un contenu mis à jour vous attend : le guide redémarre la prochaine fois que vous
le rencontrez.

| Groupe | Guides |
|---|---|
| **Configuration** | Configuration d'accueil |
| **Parcours principal** | Visite rapide |
| **Transactions** | Vue d'ensemble des transactions, Guide d'ajout de transaction, Vue d'ensemble de l'espace de travail groupé, Guide d'importation |
| **Courtiers** | Vue d'ensemble des courtiers, Guide des courtiers, Guide des détails d'un courtier |
| **FX** | Vue d'ensemble FX, Guide FX, Guide des détails d'une paire FX |
| **Actifs** | Vue d'ensemble des actifs, Guide des actifs, Guide des détails d'un actif |
| **Outils** | Page Outils |

### 🔁 Relancer un guide

- **Configuration d'accueil** et **Visite rapide** — **Relancer** les démarre immédiatement.
- Tout autre guide — **Relancer au prochain déclenchement** le prépare : il démarre la prochaine fois que vous ouvrez sa
  page, son formulaire, son assistant ou son espace de travail. **Annuler l'activation** l'annule.
- **Tout relancer** prépare tous les guides et ouvre d'abord la page d'accueil.

Une relance ne modifie jamais le statut enregistré, et les guides ne cliquent pas et n'enregistrent pas à votre place. Une exception : lors
d'une relance de la configuration d'accueil, **Continuer** enregistre la langue, la devise et l'image que vous avez choisies (**Quitter la visite**
sort sans enregistrer).

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="onboarding-replay" alt="La catégorie Prise en main des Préférences : Prise en main et guides avec Tout relancer ; Configuration et Parcours principal ouverts, chaque guide avec son badge Terminé, Vu v1 · actuel v1 et Relancer ; les autres zones repliées avec leur nombre">
</div>

??? info "🧩 Guide d'importation et vue d'ensemble de l'espace de travail groupé — guides avec étapes"

    Dépliez la ligne de l'un ou l'autre guide pour voir chaque étape avec son propre statut. Une étape d'importation facultative
    (**Unifier les identités des actifs**, **Résoudre les lignes signalées**, **Choisir entre les doublons**, **Aligner avec la banque**) reste **En attente**
    jusqu'à ce qu'une importation en ait besoin pour la première fois.

    Dans ces deux guides, **✕** ignore uniquement l'étape en cours : la suivante démarre lorsque l'assistant ou
    l'espace de travail l'atteint. Lors d'une relance, **✕** retire l'étape de la relance sans modifier
    son statut enregistré.

??? note "💾 Où est conservée une relance — ce navigateur uniquement"

    Une relance est conservée dans ce navigateur, pour votre compte : une relance à moitié terminée survit à un rechargement,
    à la fermeture du navigateur, ou à une déconnexion suivie d'une reconnexion. Elle n'est pas partagée avec d'autres comptes,
    navigateurs ou appareils.

    Elle prend fin lorsque vous la terminez ou la quittez, que vous l'annulez ici, ou qu'une mise à jour apporte une
    version plus récente du guide — et elle se ferme alors aussi dans vos autres onglets ouverts.

Si la liste des guides ne peut pas être chargée, cette section affiche son propre bouton **Réessayer**.

---

## 🙈 Mode confidentialité {: #privacy-mode }

Le mode confidentialité masque combien vous possédez lorsque quelqu'un d'autre peut voir votre écran — un collègue qui passe
devant, un écran partagé, un vidéoprojecteur. Ce n'est pas un champ de cet onglet : c'est le **bouton en forme d'œil** dans
l'en-tête de la page, en haut à droite, à côté des boutons de thème et de langue.

- :material-eye-outline: **Masquer les montants** — les montants sont visibles ; cliquez pour les masquer.
- :material-eye-off-outline: **Afficher les montants** — le mode confidentialité est actif ; cliquez pour afficher à nouveau les montants.

Le changement s'applique immédiatement à la page où vous êtes, sans rechargement, et le mode confidentialité reste actif
lorsque vous passez d'une page à l'autre et après un rechargement, jusqu'à ce que vous le désactiviez. À ne pas confondre avec l'icône
en forme d'œil d'une **barre d'outils de tableau**, qui affiche ou masque les colonnes du tableau.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="privacy-masked" alt="Le Tableau de bord avec le mode confidentialité actif : le bouton en forme d'œil barré dans l'en-tête, les montants des cartes KPI et des Soldes de trésorerie affichés sous forme de ••• avec leur signe et leur devise, les pourcentages toujours lisibles, et l'axe de la Croissance du portefeuille masqué">
</div>

### 🔒 Ce qui est masqué

Le mode confidentialité remplace le **nombre** d'un montant par `•••`. La devise reste toujours présente, et le signe aussi,
de sorte qu'un gain se lit toujours comme un gain et une perte comme une perte :

| Normalement | Avec le mode confidentialité |
|---|---|
| `1,234.56 € 🇪🇺 EUR` | `••• € 🇪🇺 EUR` |
| `-1,234.56 € 🇪🇺 EUR` | `-••• € 🇪🇺 EUR` |
| `€1,234.56` ou `1234,56 €` | `€•••` ou `••• €` |
| `—` (aucune valeur) | `—` |

`•••` correspond toujours aux trois mêmes points — même le **K** ou le **M** d'un chiffre abrégé disparaît — de sorte qu'il
ne trahit jamais l'ordre de grandeur. Cela couvre :

- **Tableau de bord**, **Courtiers** et les **panneaux de risque** — leurs montants : les cartes KPI, les Soldes de trésorerie,
  les infobulles d'allocation, les cartes de courtiers et la page de détail d'un courtier.
- **[Positions](../dashboard/positions/index.md)** et
  **[Analyse des lots FIFO](../dashboard/positions/lots.md)** — tous les montants sauf les
  prix unitaires, dans les tableaux, la modale de détail du lot et les graphiques, ainsi que les quantités que vous détenez
  (la colonne **Qty** de la table Positions, les quantités des lots). Un lot partiellement clôturé affiche sa part ouverte, par
  exemple `••• (60%)`.
- **Transactions** — le montant monétaire de chaque transaction.
- **[Allocateur PAC](../tools/pac-allocator/result.md)** — tous les montants et
  quantités du résultat, ainsi que les limites d'achat d'une route.

### 👀 Ce qui reste visible

Les nombres qui ne révèlent pas **combien vous possédez** restent lisibles, afin que vous puissiez continuer à travailler :

- la **devise** de chaque montant masqué, les **pourcentages** (rendements, pondérations, parts d'allocation,
  rendement sur coût) et les **taux de change** ;
- les **prix unitaires** — les prix de marché, les colonnes **Prix** et **Coût moyen** de la page Positions, les
  prix des lots et les lignes de prix du graphique **PRU / Prix de marché** ;
- les **nombres, les dates et les noms**, ainsi que les **événements d'actif** comme un dividende ou une division, qui décrivent
  l'actif plutôt que votre portefeuille ;
- les **quantités dans la liste des Transactions** — un choix délibéré, même si une quantité multipliée
  par le prix public donne une idée de la taille d'une opération ;
- les nombres à l'intérieur des **champs de saisie**, par exemple lorsque vous ajoutez ou modifiez une transaction : un champ que
  vous ne pouvez pas lire est un champ que vous ne pouvez pas modifier.

### 🌐 Où le réglage est conservé

Le mode confidentialité appartient à **ce navigateur**, et non à votre compte : il concerne l'écran que quelqu'un est susceptible
de regarder.

- Il est désactivé tant que vous ne l'activez pas. Se déconnecter ou changer de compte le laisse tel quel, et il ne vous suit
  pas dans un autre navigateur ou appareil.
- Les autres onglets LibreFolio déjà ouverts dans ce navigateur prennent le changement en compte lorsque vous les rechargez.
- Si le navigateur bloque le stockage du site, le mode confidentialité fonctionne quand même dans cet onglet, mais peut être
  de nouveau désactivé après un rechargement.

!!! warning "Ce que le mode confidentialité ne couvre pas"

    - L'**[export IA](../ai-export/index.md)** copie les chiffres réels dans le presse-papiers même lorsque
      le mode confidentialité est actif. Relisez le texte avant de le partager.
    - Les **téléchargements et les fichiers exportés** contiennent les chiffres réels.
    - Il masque ce qui est **dessiné à l'écran**. Les chiffres parviennent tout de même à votre navigateur ; ce n'est donc pas
      une protection contre quelqu'un qui peut utiliser votre appareil ou ses outils de développement.
    - Certains chiffres peuvent encore être **déduits** : le signe distingue un gain d'une perte, et lorsque vous détenez
      une seule unité d'un actif, son prix visible correspond à sa valeur.

---

## 🔗 Voir aussi

- 👤 **[Profil](profile/index.md)** — Nom d'utilisateur, e-mail, avatar, mot de passe, suppression du compte
- ⚙️ **[Vue d'ensemble des paramètres](index.md)** — Résumé des paramètres généraux
- ℹ️ **[À propos](about/index.md)** — Informations de version, plugins et journal des modifications
- 🛡️ **[Paramètres globaux](../../admin/settings/index.md)** — Options administrateur et planificateur
- 🛠️ **[Composants des paramètres](../../developer/frontend/components/features/settings/index.md)** — Comment cet onglet et sa liste de prise en main sont construits (pour les développeurs)
