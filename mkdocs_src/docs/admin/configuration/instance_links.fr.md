# 🔗 Liens de l'instance : assistance, conditions d'utilisation, confidentialité {: #instance-links }

**Les trois adresses sont publiques** : quiconque peut atteindre le serveur peut les lire à `/api/v1/system/instance`.


## `LIBREFOLIO_SUPPORT_URL` {: #librefolio-support-url }

Là où les utilisateurs de l'instance demandent de l'aide : une page avec `http://` ou `https://`, ou une adresse e-mail sous la forme `mailto:help@example.org`.

**Valeur par défaut**: _non défini_.

Par exemple pour un actif que la recherche ne trouve pas ([Signalez-le-nous](../../user/assets/create-edit/index.md#let-us-know), sous les résultats de recherche) :

- **Une adresse e-mail** : l'application de messagerie de l'utilisateur ouvre un message avec les détails de la recherche.
- **Une page** : elle s'ouvre dans un nouvel onglet et reçoit le rapport dans les paramètres de requête `title` et `body`, comme une issue GitHub préremplie, afin qu'un formulaire d'assistance puisse se remplir automatiquement. Les détails sont également copiés, pour être collés dans ce formulaire.
- **Non définie** : sur votre propre installation (le profil `selfhosted`), une nouvelle issue publique sur le GitHub de LibreFolio s'ouvre avec les détails, pour que l'utilisateur les vérifie avant de l'envoyer.

Toute autre valeur est ignorée, comme si elle n'était pas définie, et le serveur l'inscrit une fois dans les journaux ([Une valeur inutilisable](#unusable-instance-link)). Une page dont l'adresse contient un nom d'utilisateur ou un mot de passe est également considérée comme non définie.

## `LIBREFOLIO_TOS_URL` {: #librefolio-tos-url }

Les conditions d'utilisation de l'instance : une page avec `http://` ou `https://`, liée par le lien **Conditions d'utilisation** de la mention légale.

**Valeur par défaut**: _non défini_.

La mention légale que chaque utilisateur voit (Paramètres › À propos, la page de bienvenue, sous la carte de chaque page de connexion, au pied de la barre latérale) renvoie aux conditions par le lien **Conditions d'utilisation**, qui s'ouvre dans un nouvel onglet. Non définie : aucun lien, la mention seule. Contrairement à `LIBREFOLIO_SUPPORT_URL`, pas de `mailto:`.

## `LIBREFOLIO_PRIVACY_URL` {: #librefolio-privacy-url }

La politique de confidentialité de l'instance, liée sous le libellé **Politique de confidentialité** à côté des conditions d'utilisation : les mêmes règles que `LIBREFOLIO_TOS_URL`.

**Valeur par défaut**: _non défini_.

## ⚠️ Une valeur inutilisable {: #unusable-instance-link }

Une valeur inutilisable dans `LIBREFOLIO_TOS_URL` ou `LIBREFOLIO_PRIVACY_URL`, une adresse contenant un nom d'utilisateur ou un mot de passe, n'arrête jamais le serveur : ce lien reste masqué et la mention légale s'affiche sans lui.

Le journal contient une erreur, `Invalid instance link`, la première fois que chaque processus serveur répond à `/api/v1/system/instance` (l'application le lit dès son ouverture) :

- `problem` : la variable et sa valeur. Une valeur contenant un `@` n'est pas affichée : elle peut porter un nom d'utilisateur ou un mot de passe.
- `consequence` : ce que cela coûte jusqu'à ce que vous la corrigiez, par exemple `the terms of service link stays hidden until it is fixed: the legal notice shows without it`.

Une `LIBREFOLIO_SUPPORT_URL` inutilisable journalise la même erreur, avec son propre `consequence`. Corrigez la valeur, puis redémarrez.
