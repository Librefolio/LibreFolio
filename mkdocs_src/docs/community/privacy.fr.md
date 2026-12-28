# 🔒 Confidentialité de ce guide

Cette page concerne le guide que vous lisez : le site web public et la copie incluse dans une installation de LibreFolio sous
`/mkdocs/`. L'application conserve ses propres données et établit ses propres connexions, que cette page ne traite pas.

Qui gère une installation peut lire tout ce qu'elle contient. Vous pouvez prendre une copie de vos données avec
**Télécharger mes données**, dans votre [profil](../user/settings/profile/index.md#your-data). Si vous gérez une
installation, lisez [Confidentialité pour les hébergeurs](../admin/privacy_for_hosts.md).

Le guide n'a aucun outil d'analyse d'audience et ne dépose aucun cookie. La recherche s'exécute dans votre navigateur.

---

## 💾 Ce que le guide conserve dans votre navigateur

| Nom | Ce qu'il retient |
|---|---|
| `….__palette` | Le thème clair ou sombre |
| `gallery-lang` | La langue des captures d'écran |
| `librefolio-locale`, `librefolio-theme` | Votre langue et votre thème, partagés avec l'application |
| `lf-docs-search-all-languages` | Si la recherche porte sur toutes les langues |
| `….__source` | Les chiffres GitHub en haut de la page |
| `lf-docs-search-query`, `docs-scroll-pct` | Votre recherche et votre position dans la page, pendant son rechargement |

Le `…` désigne l'adresse du guide, par exemple `/mkdocs/`.

Les deux dernières lignes sont oubliées à la fermeture de l'onglet ; les autres restent jusqu'à ce que vous effaciez les données du site.

Dans une installation, le guide et l'application partagent la même adresse : le guide lit donc le thème et la langue de l'application.

---

## 🌐 Autres sites contactés par votre navigateur

Chacun de ces sites peut voir votre adresse IP, votre navigateur et l'adresse du site qui héberge le guide.

| Site | Quand | Pour quoi faire |
|---|---|---|
| GitHub (`api.github.com`) | Sur toutes les pages | Étoiles, forks et dernière version en haut |
| GitHub (`raw.githubusercontent.com`, `api.github.com`) | Sur la page d'accueil, près des chiffres de téléchargement | Statistiques de téléchargement |
| Une banque centrale, un courtier ou un service de cours | Quand le guide n'a pas de copie de son logo (quelques sites), ou quand ni la copie du guide ni celle du guide public ne se charge | Ce logo |

Le guide affiche ses propres copies des logos des banques, courtiers et services de cours : lire un texte sur l'un d'eux ne
contacte donc pas son site. Font exception les quelques sites qui ne permettent pas au guide d'en conserver une copie.

Un site qui envoie un fichier à votre navigateur peut aussi déposer ses propres cookies.

Un lien vers un autre site ne contacte ce site que lorsque vous cliquez dessus.

### 🏠 Une copie dans une installation

C'est votre propre serveur qui envoie ces pages, et la personne qui l'administre décide de ce qu'il journalise. Le navigateur contacte aussi :

- **Le guide public** (`librefolio.github.io`), sur chaque page, pour la liste des pages dans chaque langue.
- **Le guide public** de nouveau pour les captures d'écran et les logos que la copie ne contient pas, comme les captures
  d'écran dans l'image Docker légère.
- **jsDelivr** pour les formules et les diagrammes, uniquement si les fichiers du guide prévus à cet effet ne se chargent pas.

---

## 🌍 Le site web public

Le guide public est hébergé sur GitHub Pages. GitHub journalise et conserve l'adresse IP de chaque visiteur à des fins de
sécurité, que le visiteur soit ou non connecté à GitHub
([description de GitHub](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages#data-collection)).

La manière dont GitHub traite ces données est décrite dans la
[Déclaration de confidentialité de GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement).
