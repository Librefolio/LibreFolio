# 🧩 Paramètres des plugins

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugins" alt="Paramètres des plugins">
</div>

L’onglet **Plugins** contient ce que demandent les sources de prix et de taux de change : la clé API d’une source de données payante, une région ou une préférence qui vous est propre. Ouvrez **Paramètres** (icône d’engrenage dans la barre latérale), puis l’onglet **Plugins**, après **Préférences** (sur téléphone, l’onglet avec l’icône de pièce de puzzle). Chaque utilisateur dispose de cet onglet ; ce que vous pouvez y modifier dépend du [propriétaire du paramètre](#personal-and-instance). L’icône de livre en haut de l’onglet ouvre cette page.

Les plugins qui demandent quelque chose sont listés, ainsi que chaque plugin qui appelle un service externe, pour son bloc [Appels](#calls) : sous **Prix** pour les [fournisseurs de prix](../assets/providers/index.md), **Taux de change** pour les [fournisseurs de taux de change](../fx/providers/index.md) et **Imports** pour les [plugins d’import de courtier](../transactions/import/index.md), chaque titre venant après l’icône de sa famille (un graphique à colonnes pour les prix, des pièces pour les taux de change) ; un titre ne correspondant à aucun plugin de ce type est omis.

Parmi les plugins fournis avec LibreFolio, **JustETF** et **Borsa Italiana** ont chacun une préférence de recherche personnelle (voir [Préférences de recherche](#search-preferences)) ; d’autres plugins demandent autre chose : **CoinGecko** possède une carte de compte (clé API et plan) et quelques paramètres qui lui sont propres, et les fournisseurs de taux de change **Banxico** et **BOK** nécessitent chacun une clé (un jeton pour Banxico). Le plugin d’import **CSV générique** a un **Format des dates** personnel, l’ordre du jour, du mois et de l’année dans vos fichiers ([Format de date](../transactions/import/generic-csv.md#day-month-order)). Les autres plugins qui appellent un service externe, comme **Yahoo Finance** et la plupart des banques centrales des taux de change, n’affichent que leur bloc **Appels**. Un plugin ajouté à votre installation peut en demander davantage. L’onglet comporte aussi un groupe **Outils**, pour les [Outils](../tools/index.md) qui ont leurs propres paramètres ; aucun d’eux n’en a encore, vous ne le verrez donc pas aujourd’hui. Lorsqu’aucun plugin ne demande quoi que ce soit, l’onglet affiche *Aucun plugin installé ne demande de paramètres.*

## 🧭 Le menu {: #menu }

À gauche de l’onglet, comme dans **Paramètres globaux**, un menu choisit ce que la page affiche :

- **Tous**, chaque plugin une fois, sous sa famille (les cartes de paramètres partagés ne sont pas répétées ici : elles se trouvent sous **Partagés**, et un plugin qui en lit une y renvoie) ;
- **À configurer**, uniquement les plugins auxquels il manque encore quelque chose (il apparaît lorsqu’un plugin est concerné) ;
- une famille : **Prix**, **Taux FX**, **Imports** (les plugins d’import de courtier, avec l’icône Transactions), **Outils**,
  **Profil d’actif** et **Partagés** (une carte de paramètres partagée par plusieurs plugins, comme le
  [compte CoinGecko](coingecko-key.md)).

Chaque entrée indique combien de plugins elle contient ; un point ambre marque une famille comportant un plugin à configurer. Sur téléphone, le menu correspond à la liste **Catégorie** au-dessus de la page. **Ouvrir**, sur la ligne des paramètres partagés d’un plugin, les affiche même lorsque le menu les masque.

### 🔎 Recherche {: #search }

Le champ **Rechercher des plugins ou des paramètres** au-dessus des cartes conserve les cartes qui contiennent **chaque mot** que vous saisissez, dans l’un de leurs textes : le nom et le code du plugin, sa description, ainsi que les noms et les descriptions de ses paramètres, dans la langue de la page. Les majuscules et les accents n’ont pas d’importance ; les mots doivent être écrits tels qu’ils sont (*gecko*, et non *geko*). Les nombres ne sont jamais recherchés : un décompte ou une limite n’est pas un mot.

- *swiss* trouve **Swiss National Bank**, dont la description l’indique (*svizzera* en italien) ;
- *gecko daily limit* ne trouve que la carte de compte **CoinGecko** : le plugin de prix CoinGecko n’a pas de limite qui lui soit propre.

Les nombres du menu suivent la recherche, et ses entrées restent (avec 0). Lorsque rien ne correspond, la page l’indique ; au sein d’un choix du menu, un lien effectue la recherche dans toutes les familles.

L’adresse de la page conserve le choix et la recherche, comme dans `…/settings/plugins?family=fx&q=swiss` : vous pouvez l’ajouter aux favoris ou l’envoyer, et **Retour** revient au choix précédent. Le lien de la fenêtre *à configurer* ouvre la page sur son plugin.

## 🧾 Un plugin, un formulaire {: #form }

Chaque plugin possède son propre formulaire : son icône et son nom (une pièce de puzzle lorsque le plugin n’a pas d’icône), un [badge](#configured) qui indique s’il peut fonctionner, puis ses paramètres. Chaque paramètre affiche son nom, un **\*** rouge lorsqu’il est obligatoire, à qui il appartient — **Personnel** ou **Toute l’instance** — et ce qu’il fait.

- Modifiez ce qui est nécessaire, puis cliquez sur **Enregistrer** en bas du formulaire de ce plugin : chaque plugin est enregistré séparément. **Abandonner** rejette les modifications que vous n’avez pas enregistrées.
- **Enregistrer** conserve toutes les modifications du plugin, ou aucune : lorsqu’une modification est refusée, rien n’est enregistré, et le paramètre en cause indique pourquoi.
- Avant d’enregistrer, LibreFolio vérifie ce que vous avez saisi par rapport aux règles du plugin — un nombre, un nombre entier, un minimum ou un maximum, une longueur, l’une des options — et indique sous le paramètre ce qui ne va pas, par exemple *Au moins 8 caractères*. **Enregistrer** reste désactivé jusqu’à correction.
- Une modification enregistrée s’affiche dans le paramètre lui-même, sans message. Un plugin dont vous ne pouvez pas modifier les paramètres n’a aucun bouton.

??? note "💬 Quand un enregistrement échoue"

    | Message | Ce qui s’est passé |
    |---|---|
    | *Rien n’a été enregistré : vérifiez les paramètres ci-dessous.* | Un paramètre a été refusé. En dessous : *La valeur n’est pas valide pour ce paramètre.*, *Seul un administrateur peut modifier ce paramètre.*, *Une variable serveur le définit : il ne peut pas être modifié ici.* ou *Ce paramètre n’existe plus : rechargez la page.* |
    | *Ces paramètres ont changé entre-temps : ils ont été rechargés, enregistrez de nouveau.* | Quelqu’un a enregistré les mêmes paramètres au même moment : rien de ce que vous avez saisi n’a été enregistré. Vérifiez les valeurs affichées, puis enregistrez de nouveau. |
    | *Les secrets ne peuvent pas être enregistrés : la clé de cette instance ne peut pas être utilisée (voir les vérifications de configuration).* | Rien n’a été enregistré : un secret ne peut pas être chiffré. Un administrateur trouve la cause dans les [vérifications au démarrage](../../admin/configuration_security/startup_checks.md#startup-checks). |
    | *Les paramètres n’ont pas pu être enregistrés.* | Aucune réponse du serveur : réessayez. |

---

## 👥 Paramètres personnels et propres à l’instance {: #personal-and-instance }

À côté de son nom, chaque paramètre indique à qui il appartient :

| | **Personnel** | **Toute l’instance** |
|---|---|---|
| **Sa valeur** | La vôtre : chaque utilisateur a la sienne | Une seule pour tout le monde sur ce LibreFolio |
| **Qui le modifie** | Vous | Un administrateur |
| **Qui le voit** | Vous seul : pas même un administrateur | Tout le monde ; les utilisateurs qui ne sont pas administrateurs le voient en lecture seule, avec *Seul un administrateur peut le modifier.* D’un secret, ils voient seulement s’il est défini |
| **Ce qu’il change** | Ce que LibreFolio fait pour vous seul : vos recherches et les vérifications de fournisseur de la boîte de dialogue d’actif, comme **Tester la configuration** | Tout ce que fait le plugin, prix et taux de change inclus |

Les prix, les historiques de prix et les taux de change sont partagés par tout le monde ; ils ne dépendent donc jamais du choix d’un seul utilisateur : pour eux, un paramètre personnel prend toujours la valeur par défaut du plugin.

!!! info "🛡️ Pour les administrateurs"

    Vous modifiez ici les paramètres propres à l’instance, comme tout le monde modifie ses paramètres personnels. Un
    paramètre propre à l’instance peut aussi être fourni par la configuration du serveur : consultez
    [Défini par le serveur](#set-by-the-server) et [Paramètres des plugins](../../admin/configuration_secrets/plugin_settings.md#plugin-settings)
    dans le manuel des administrateurs pour les variables.

---

## 🔐 Secrets {: #secrets }

Certains paramètres sont des secrets, comme une clé API. Un secret est en écriture seule :

- **Saisissez-le, puis cliquez sur Enregistrer.** Ce que vous avez saisi est envoyé une fois, puis retiré de la page : à partir de là, le paramètre affiche seulement *Défini le* avec la date et l’heure de son enregistrement, jamais le secret lui-même — pas même pour vous. Le champ est marqué comme nouveau mot de passe, afin que le navigateur ne le remplisse pas avec l’un de vos mots de passe enregistrés.
- **Remplacer** ouvre le champ pour une nouvelle valeur ; **Annuler** conserve celle qui est enregistrée.
- **Effacer** supprime le secret lorsque vous cliquez sur **Enregistrer** (*Il sera supprimé lors de l’enregistrement.*) ; **Annuler la suppression** le conserve.

Les utilisateurs qui ne sont pas administrateurs voient un secret propre à l’instance sous la forme *Défini le …* (*Défini* lorsque le [serveur le définit](#set-by-the-server)) ou *Non défini*, et rien d’autre. LibreFolio conserve un secret enregistré sous forme chiffrée : consultez [Secrets enregistrés et clé de l’instance](../../admin/configuration_secrets/plugin_settings.md#plugin-secrets).

---

## 🔒 Défini par le serveur {: #set-by-the-server }

Un administrateur peut aussi fournir un paramètre propre à l’instance via la configuration du serveur, avec une variable d’environnement. Le paramètre affiche alors sa valeur en lecture seule, un secret uniquement comme *Défini*, avec :material-lock-outline: *Défini par le serveur* : personne ne peut le modifier ici, pas même un administrateur. Les administrateurs voient aussi le nom de la variable, affiché après *Défini par la variable serveur*.

Pour modifier un tel paramètre, un administrateur change la variable et redémarre LibreFolio : consultez [Une variable verrouille le paramètre](../../admin/configuration_secrets/plugin_settings.md#plugin-variable-lock).

---

## ↩️ Revenir à la valeur par défaut {: #use-the-default }

Une fois que vous avez enregistré une valeur qui vous est propre dans un paramètre que vous pouvez modifier, **Utiliser la valeur par défaut** apparaît en dessous. Cela supprime la valeur enregistrée lorsque vous cliquez sur **Enregistrer**, et le paramètre revient à la valeur par défaut du plugin : *La valeur enregistrée sera supprimée lors de l’enregistrement : la valeur par défaut s’applique.*, avec **Annuler la suppression**. Vider un champ texte qui affiche une valeur enregistrée produit le même effet. Un secret n’a pas de valeur par défaut : **Effacer** le supprime ([Secrets](#secrets)).

---

## ⚠️ Quand un paramètre pose problème {: #problems }

| Le paramètre indique | Ce qui s’est passé | Que faire |
|---|---|---|
| *La variable serveur … n’est pas valide : le plugin reste non configuré jusqu’à sa correction.* | La variable qui le définit contient une valeur que le paramètre refuse, ou désigne un fichier qui ne peut pas être lu. LibreFolio n’applique jamais de fallback vers une valeur enregistrée ni vers la valeur par défaut. Les administrateurs voient le nom de la variable | Un administrateur corrige la variable et redémarre LibreFolio |
| *La valeur enregistrée n’est plus valide : la valeur par défaut s’applique.* | Le plugin n’accepte plus la valeur enregistrée précédemment, par exemple après une mise à jour | Choisissez de nouveau une valeur et enregistrez-la, ou laissez-la : la valeur par défaut s’applique entre-temps |
| *Enregistré, mais la clé de cette instance ne peut pas le lire. Si un administrateur peut remettre l’ancienne clé, c’est la priorité ; sinon, saisissez-le de nouveau.* | Un secret enregistré ne peut plus être lu, car la clé de chiffrement de l’instance a changé. LibreFolio le conserve, mais ne l’utilise jamais | Si un administrateur peut encore remettre l’ancienne clé de l’instance, c’est la priorité : un secret enregistré sous la nouvelle clé deviendrait illisible une fois l’ancienne clé rétablie (voir [Secrets enregistrés et clé de l’instance](../../admin/configuration_secrets/plugin_settings.md#plugin-secrets)). Sinon, saisissez de nouveau le secret et enregistrez-le ; pour un secret propre à l’instance, c’est un administrateur qui le fait |

---

## 🚦 Configuré ou à configurer {: #configured }

Le badge à côté du nom de chaque plugin indique s’il peut fonctionner :

- **Configuré** : chaque paramètre obligatoire possède une valeur que LibreFolio peut utiliser.
- **À configurer** : un paramètre obligatoire n’a aucune valeur utilisable — jamais défini, ou un secret qui ne peut plus être lu — ou une variable serveur qui définit l’un de ses paramètres n’est pas valide.

LibreFolio n’appelle jamais un plugin **À configurer** : ses prix ou ses taux de change ne sont pas mis à jour, une recherche indique qu’il doit être configuré, et **Tester la configuration** échoue avec ❌ *Ce fournisseur doit être configuré avant utilisation*. Certains plugins fournis avec LibreFolio ne nécessitent aucun paramètre pour fonctionner : **JustETF** et **Borsa Italiana** sont toujours **Configurés**. D’autres restent **À configurer** jusqu’à ce qu’une clé obligatoire soit définie : **CoinGecko** (la clé API du compte), **Banxico** (le jeton) et **BOK** (la clé API).

---

## 📊 Appels et leurs limites {: #calls }

Chaque plugin qui appelle un service externe possède un bloc **Appels** dans son formulaire, après ses propres paramètres : le nombre d’appels que ce LibreFolio a effectués vers ce service et le nombre qu’il peut effectuer. Il comporte cinq encadrés, **Minute**, **Heure**, **Jour**, **Semaine** et **Mois** : cinq côte à côte sur un écran large, trois et deux là où la carte est plus étroite, un par ligne sur téléphone. Chacun affiche les appels de la fenêtre en cours et sa limite, *412 / 2 000*, ou les appels seuls et *Aucune limite*.

- **Fenêtres calendaires, en UTC** : le jour recommence à 00:00 UTC, la semaine le lundi, le mois le 1er. Les compteurs sont lus à l’ouverture de la page et après un enregistrement : rechargez la page pour en voir de plus récents.
- **Les limites sont des paramètres propres à l’instance.** Un administrateur saisit un nombre entier dans un encadré et clique sur **Enregistrer** du formulaire ; un encadré vide signifie aucune limite. **0** arrête le plugin : aucun appel n’est émis tant qu’un administrateur ne le change pas. Les autres utilisateurs voient les limites en lecture seule, avec *Seul un administrateur peut modifier les limites.*
- **Une fenêtre pleine** colore son encadré en ambre, et une ligne indique quand elle reprend, par exemple *Limite quotidienne atteinte : 2 000 sur 2 000. Reprise le 18 novembre à 00:00 UTC.* (les fenêtres minute et heure n’indiquent que l’heure). Jusque-là, LibreFolio n’effectue aucun appel à ce service, et les appels reprennent d’eux-mêmes.
- **Une limite définie par le serveur** affiche sa valeur avec un cadenas, et sous les encadrés, *Mois — Défini par le serveur* ([Défini par le serveur](#set-by-the-server)).
- **Une variable de limite dont la valeur n’est pas valide** arrête le plugin : le formulaire l’indique en haut, en rouge, et l’encadré affiche *valeur non valide*. La variable doit contenir un nombre entier supérieur ou égal à 0, ou rien : un administrateur la corrige sur le serveur.
- **Un compte partagé par plusieurs plugins** (CoinGecko) : les appels de chaque plugin qui l’utilise sont comptés sur le compte, de sorte que le bloc **Appels** se trouve sur la carte du compte, sous **Paramètres partagés**. Le formulaire de chaque plugin indique *Ses appels sont comptés sur CoinGecko : le compteur et les limites se trouvent à cet endroit.*, et **Ouvrir** amène cette carte dans la vue.
- **Un service hébergé** peut définir lui-même les limites : le bloc affiche alors les compteurs seuls, sans les limites, et *Limite de l’instance atteinte : reprise …* lorsqu’une fenêtre est pleine.

---

## 🛠️ Configurer depuis un actif {: #configure }

Vous n’êtes pas obligé de quitter un actif pour modifier les paramètres de son fournisseur : **Configurer** ouvre le même formulaire que cet onglet, pour ce seul fournisseur de prix, par-dessus la boîte de dialogue dans laquelle vous vous trouvez.

- **Dans la boîte de dialogue d’actif** (**+ Ajouter un actif**, ou **Modifier** sur un actif), sous **Attribution du fournisseur** : lorsque le fournisseur choisi a des paramètres, **Configurer** se trouve à côté de son :material-help-circle-outline: lien d’aide — sur téléphone, son icône :material-tune: seule. Lorsque le fournisseur ne peut pas encore fonctionner, un triangle d’avertissement jaune remplace l’icône de curseurs sur **Configurer**, avec une infobulle indiquant qu’il doit être configuré (sur un panneau en lecture seule, le triangle seul, sans **Configurer**). Après un enregistrement, le triangle suit l’état du fournisseur, et l’actif que vous modifiez reste tel qu’il était.
- **Dans Recherche en ligne** : lorsqu’un fournisseur doit être configuré avant de pouvoir effectuer une recherche, la liste des résultats commence par une ligne *… doit être configuré avant de pouvoir effectuer une recherche*, qui nomme le fournisseur, et par son propre bouton **Configurer**. Une fois que vous enregistrez, la recherche s’exécute de nouveau. Ainsi, un fournisseur qui n’a pas pu effectuer de recherche n’est jamais confondu avec un fournisseur qui n’a rien trouvé.

---

## 🔎 Préférences de recherche : JustETF et Borsa Italiana {: #search-preferences }

Tous deux sont des paramètres de type **Personnel**, et tous deux affichent tout jusqu’à ce que vous choisissiez autre chose. Ils choisissent seulement les lignes que vos propres recherches listent : aucun prix ne change, et un actif que vous possédez déjà ne change pas non plus. Aucun instrument ne disparaît non plus : chacun existe dans chaque devise ou langue, si bien qu’une préférence ne conserve qu’une de ses lignes.

| Plugin | Paramètre | Choix | Ce que cela change dans **Recherche en ligne** |
|---|---|---|---|
| **JustETF** | **Devise préférée** | **Toutes les devises** (par défaut), 🇪🇺 EUR, 🇺🇸 USD, 🇨🇭 CHF, 🇬🇧 GBP | Avec une devise, chaque fonds apparaît une fois, dans cette devise. Avec **Toutes les devises**, chaque fonds apparaît quatre fois, une fois par devise |
| **Borsa Italiana** | **Langue préférée** | **Les deux langues** (par défaut), 🇮🇹 Italien, 🇬🇧 Anglais | Avec une langue, chaque instrument apparaît une fois, dans cette langue : celle dans laquelle son nom et ses détails sont fournis. Avec **Les deux langues**, l’italien d’abord, puis l’anglais. Le site web de Borsa Italiana est recherché de la même manière quel que soit votre choix |

Définissez-les ici, sous **JustETF** et **Borsa Italiana**, ou avec **Configurer** dans la boîte de dialogue d’actif lorsque ce fournisseur est choisi.

**CoinGecko** possède aussi une **Devise préférée**, elle aussi de type **Personnel**, mais elle fonctionne autrement : sa recherche affiche toujours chaque crypto-monnaie une fois, dans cette devise (EUR par défaut), et cette devise devient la devise de prix d’un actif que vous créez à partir d’un résultat. Consultez [CoinGecko](../assets/providers/coingecko.md#preferred-currency).

### 👑 La couronne dans les résultats JustETF {: #crown }

👑 marque la devise propre à un fonds, celle dans laquelle sa NAV est calculée — pas nécessairement celle dans laquelle vous négociez. Chaque fois qu’un résultat l’affiche, une ligne en bas de la liste l’indique : *👑 la devise propre du fonds*. Avec une devise préférée, 👑 n’apparaît que sur les fonds calculés dans cette devise : avec 🇪🇺 EUR, un fonds calculé en dollars américains affiche 🇪🇺 seul.

Fonctionnement de la devise d’un actif justETF : [Choisir la devise dans la recherche](../assets/providers/justetf.md).

---

## 🔗 Voir aussi

- 🎛️ **[Préférences utilisateur](preferences.md)** — Langue, devise de base, thème et guides
- ⚙️ **[Vue d’ensemble des paramètres](index.md)** — Tous les onglets des paramètres
- 📡 **[justETF](../assets/providers/justetf.md)** et 🇮🇹 **[Borsa Italiana](../assets/providers/borsa-italiana.md)** — Les deux fournisseurs dotés d’une préférence de recherche
- 🔑 **[Obtenir et définir la clé CoinGecko](coingecko-key.md)** — Un compte partagé : la clé utilisée par chaque plugin CoinGecko
- 🛠️ **[Paramètres des plugins pour les administrateurs](../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Les variables serveur, la clé de l’instance et le chiffrement des secrets
- 🧩 **[Paramètres des plugins pour les développeurs](../../developer/architecture/patterns/plugin_settings/index.md)** — Comment un plugin déclare ses paramètres
