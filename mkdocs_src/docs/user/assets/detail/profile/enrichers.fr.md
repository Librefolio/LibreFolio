# 🔌 Enrichisseurs : d'où viennent les données {: #enrichers }

Un **enrichisseur** est une source qui lit le profil d'un actif depuis un site web ou un registre public. LibreFolio en fournit cinq :

| Enrichisseur | Lit généralement |
|---|---|
| [justETF](../../providers/justetf.md) | ETF et ETC : description, frais annuels, taille du fonds, pays, secteurs, structure du fonds (indice, société de gestion, réplication, affectation des revenus, domicile, devise) |
| [Yahoo Finance](../../providers/yahoo-finance.md) | Actions : description, répartition sectorielle, secteur d'activité, pays, capitalisation boursière. Fonds : description, frais annuels, société de gestion, date de lancement, secteurs |
| [Borsa Italiana](../../providers/borsa-italiana.md) | Obligations : coupons, date de jouissance, échéance, rendements, duration modifiée, émetteur, description, pays, secteurs. Pour un BTP à coupon progressif (BTP Valore, BTP Più), aussi le calendrier de ses taux, ainsi que la prime de fidélité d'un BTP qui en a une, tous deux lus dans le texte du payout : quand ce texte n'est pas clair, ils restent vides et c'est à vous de les saisir. Actions : secteur, capitalisation boursière et, depuis la page de profil de la société, sa description, son pays, son site web, ainsi que le chiffre d'affaires et le résultat net du dernier exercice. Fonds : devise, date de lancement, frais de gestion |
| ESMA (FIRDS) | Tout instrument négocié sur un marché européen, depuis le registre officiel de l'Autorité européenne des marchés financiers : le LEI de l'émetteur et la forme juridique ; pour une obligation, son échéance, le type de coupon, un coupon fixe et l'existence ou non d'une garantie d'État ; pour un fonds, sa politique d'accumulation ou de distribution. Il intervient après les autres sources, en complétant ce qu'elles laissent vide |
| [CoinGecko](../../providers/coingecko.md#profile) | Cryptomonnaies uniquement : description, site web, date de lancement (le jour du premier bloc), capitalisation boursière, catégories. Il nécessite la clé API CoinGecko de l'instance |

Les données restent celles des sources, soumises à leurs conditions d'utilisation : LibreFolio les lit pour l'usage personnel des utilisateurs de l'instance.

Un actif peut avoir plusieurs enrichisseurs, **dans l'ordre** : l'ordre est leur priorité. Pour chaque élément, la valeur fournie par le premier enrichisseur de la liste qui en donne une l'emporte ; si cette source ne répond pas, l'élément passe au suivant.

```mermaid
flowchart LR
    E["Enrichisseurs<br/>(dans l'ordre)"] --> R["Lecture hebdomadaire<br/>ou Réaligner"]
    R --> P["Profil<br/>(avec son historique)"]
    H["Modifier les données<br/>(à la main)"] --> P
    P --> T["Onglet Profil"]
```

!!! tip "✍️ Une valeur que vous corrigez à la main"

    Ce que vous écrivez à la main reste tant qu'une source ne relit pas cet élément : lors de cette lecture, la valeur de la source revient, sauf si elle est identique à la vôtre, et les [dernières modifications](changes.md#latest-changes) l'indiquent. Si une source continue de fournir une valeur que vous ne voulez pas, retirez cet enrichisseur de l'actif ou placez-en un autre avant lui.

## 🧩 Choisir les enrichisseurs {: #choose-enrichers }

Dans le formulaire de l'actif ([Créer et modifier](../../create-edit/index.md)), le bouton **Enrichisseurs** se trouve à côté de **Demander au Fournisseur**, avec le nombre d'enrichisseurs choisis. Il ouvre la fenêtre **Enrichisseurs de l'actif** :

- **Enrichisseurs choisis** — la liste, dans son ordre. Faites glisser une ligne pour la déplacer (flèches sur téléphone) ; **#1** est le premier à être interrogé. Chaque ligne affiche l'identifiant que lit l'enrichisseur, ce qu'il remplit (coûts, pays, secteurs, coupons…) et, pour un actif qui existe déjà, sa dernière lecture et son résultat (*lu le …*, *… : introuvable*, *… : aucune réponse*).
- Ouvrez une ligne (✏️, **Modifier la liaison**) pour **Chercher sur** cette source, définir le **Type d'identifiant** et l'**Identifiant** à la main, puis **Tester la liaison** : le test indique ce qu'il a trouvé et ce qu'il remplirait. Un enrichisseur qui ne lit qu'un seul type d'identifiant l'affiche comme fixe (*ISIN · le seul que lit ESMA (FIRDS)*) : aucun choix à faire.
- **Afficher les autres enrichisseurs** liste ceux qui ne figurent pas dans la liste, avec la raison (*retiré par vous*, *ne couvre pas ce type d'actif*…) ; **+** en réintègre un.
- **Utiliser ces enrichisseurs** renvoie la liste au formulaire de l'actif. Rien n'est enregistré tant que vous n'avez pas enregistré l'actif.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" loading="lazy" data-category="assets" data-name="enrichers-window" alt="La fenêtre Enrichisseurs de l'actif, pour un actif sans enrichisseurs : justETF et ESMA reconnus et choisis, Yahoo Finance trouvé uniquement par son ticker et laissé de côté, et la fonction Rechercher en ligne ouverte avec trois propositions Yahoo Finance, chacune prête à être ajoutée avec +" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 🔎 Reconnus à l'ouverture {: #enrichers-recognize }

Pour un actif existant, l'ouverture de la fenêtre déclenche automatiquement la reconnaissance. Un ISIN complet n'est pas nécessaire : n'importe quel identifiant lu par un enrichisseur suffit, tout comme la source des prix de l'actif (l'encadré en haut l'affiche, par exemple *Prix · Yahoo Finance · SWDA.MI*). Une ligne en haut indique où en est le processus (*Recherche des enrichisseurs qui connaissent cet actif… 2 sur 4 ont répondu*, puis *2 enrichisseurs connaissent l'actif : …*). Rouvrir la fenêtre ne relance pas la reconnaissance.

- **Un actif sans enrichisseurs** : ceux qui ont été trouvés entrent dans **Enrichisseurs choisis** déjà liés, dans l'ordre par défaut, jusqu'à ce que vous modifiiez la liste. Rien n'est enregistré tant que vous n'avez pas cliqué sur **Utiliser ces enrichisseurs**, puis sur **Enregistrer** dans l'actif.
- **Un actif qui a déjà des enrichisseurs** conserve sa liste : les autres, trouvés, attendent dans **Pas dans la liste**, avec leur nom et **+**.
- **Un ticker seul** n'entre jamais de lui-même, car il peut s'agir d'une autre cotation : l'enrichisseur attend dans **Pas dans la liste** (*trouvé uniquement avec le ticker … : vérifiez qu'il s'agit bien de celui-ci*). Le symbole de la source des prix de l'actif, lui, entre.
- **+** remplit la liaison à partir de ce que l'actif possède déjà (ESMA reprend l'ISIN de l'actif). La ligne ne s'ouvre que si l'identifiant manque encore, ou si rien n'a été trouvé avec lui (*Rien trouvé avec … : corrigez-le ou lancez une recherche*).

### 🌐 Rechercher en ligne {: #enrichers-search-online }

**Rechercher en ligne**, en haut de la fenêtre, recherche l'actif directement sur les sources.

- **Suggestions** — le nom, l'ISIN et le ticker de l'actif : un simple appui suffit à lancer la recherche. Ou saisissez un nom, un ISIN ou un ticker dans le champ : la recherche se lance après une courte pause, à partir de 2 caractères.
- Pastilles **Enrichisseurs** — les enrichisseurs absents de votre liste qui couvrent le type de l'actif, chacun avec un interrupteur marche/arrêt. Celui qui n'a pas de recherche propre (ESMA) indique *ISIN uniquement* et ne répond que lorsque vous saisissez ou sélectionnez un ISIN.
- Une ligne cite les enrichisseurs déjà dans votre liste, qui ne sont pas recherchés (*Un enrichisseur erroné ? Retirez-le avec 🗑 et il pourra être recherché à nouveau*).
- Chaque résultat est prêt à être ajouté avec **+** : il est ajouté à la fin de **Enrichisseurs choisis** et la recherche reste ouverte. Les lignes et la pastille de cette source disparaissent : un seul enrichisseur par source.
- Un résultat dont l'ISIN diffère de celui de l'actif, ou de celui d'un enrichisseur déjà choisi, le signale et vous demande de confirmer (**Ajouter quand même**).
- L'ajout d'un résultat porteur d'un ISIN déclenche aussi une interrogation d'ESMA, avec cet ISIN (*avec l'ISIN de …*). Cet ISIN est proposé pour la colonne ISIN vide de l'actif sous forme de ligne suggérée : il n'écrase jamais une valeur, et un ticker n'est jamais proposé.

**À la création**, dès que le formulaire contient un **ISIN** complet, LibreFolio **reconnaît** tout seul quels enrichisseurs connaissent l'actif : une ligne sous l'en-tête du formulaire indique ce qu'il a trouvé (par exemple *2 enrichisseurs trouvés : justETF, Borsa Italiana. Ils seront enregistrés avec l'actif.*) avec **Vérifier ou modifier**. Il leur demande ensuite leurs données et remplit les champs vides du profil dans le formulaire (*Leurs données sont en cours de lecture.*). Sans ISIN complet (un symbole choisi dans une recherche de prix, par exemple), l'ouverture de la fenêtre **Enrichisseurs** déclenche une seule interrogation, comme pour un actif existant.

!!! info "🔒 Désactivé ou non configuré"

    L'administrateur peut désactiver un enrichisseur pour toute l'instance (**Les fournisseurs actifs** dans [Configuration : Comptes et recherche d'actifs](../../../../admin/configuration_accounts/index.md)), et certains enrichisseurs ont besoin de leurs paramètres avant de pouvoir lire. Un tel enrichisseur reste dans la liste de l'actif, affiché désactivé et marqué *non actif sur cette instance* ou *à configurer* : l'actif conserve sa liaison et son profil, mais il n'est pas lu depuis cette source. **Configurer**, lorsque vous pouvez modifier ses paramètres, les ouvre par-dessus la fenêtre.

## 🕐 Quand le profil est lu {: #when-read }

- **Une fois par semaine**, automatiquement : par défaut le **samedi à 03:00**, pour chaque actif en activité ayant au moins un enrichisseur. L'administrateur définit le jour et l'heure ([Planificateur des données de marché](../../../../admin/settings/scheduler.md#market-data-scheduler)).
- **Juste après un enregistrement** qui crée un actif avec des enrichisseurs, ou modifie les enrichisseurs d'un actif, depuis la page de l'actif ou depuis la page Actifs. L'action **Réaligner** dans l'onglet **Profil** est en cours pendant ce temps, et une notification indique *Profil lu depuis les enrichisseurs* à la fin de la lecture (ou quelles sources n'ont pas répondu).
- **À la demande**, avec [Réaligner](realign.md) dans la barre d'outils de l'onglet **Profil**.
- **Avec les prix, sur la page Actifs** : **Sync. Tout**, le bouton **Synchroniser** des lignes sélectionnées et le bouton **Synchroniser** d'une carte ou d'une ligne lisent les enrichisseurs des actifs qui en ont, [en même temps que leurs prix](realign.md#refresh-all).

Sur la page de l'actif, le bouton **Synchroniser** de la **Vue d'ensemble** lit uniquement les prix.

---

## 🔗 Voir aussi

- 🗂️ **[Classification](../classification.md)** — La distribution sectorielle et géographique en détail
- ➕ **[Créer et modifier](../../create-edit/index.md)** — Le formulaire de l'actif, où les enrichisseurs sont choisis
- 🔌 **[Fournisseurs](../../providers/index.md)** — justETF, Yahoo Finance, Borsa Italiana, CoinGecko et les autres sources
- 🕐 **[Planificateur des données de marché](../../../../admin/settings/scheduler.md#market-data-scheduler)** — Pour les administrateurs : le jour et l'heure de la lecture hebdomadaire
