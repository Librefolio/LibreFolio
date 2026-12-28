# 🛡️ La Content-Security-Policy {: #csp }

Elle indique au navigateur ce qu'une page peut exécuter et où elle peut se connecter. LibreFolio en **applique
toujours** une, dans chaque profil, sans aucun paramètre pour la désactiver.

Dans le cas habituel, elle ne vous demande
rien : elle ne compte que lorsque quelque chose entre LibreFolio et le navigateur ajoute un script à la page
([Un script que vous n'avez pas envoyé](#csp-blocked-script)).

| Quoi | Politique | Effet |
|---|---|---|
| Chaque page de LibreFolio : l'application web, la documentation (`/mkdocs`) et, là où elles sont activées, les pages propres à l'API à `/api/v1/docs` et `/api/v1/redoc` | `object-src 'none'; base-uri 'self'; form-action 'self'` | Aucun contenu de plugin (`<object>`, `<embed>`), aucun `<base>` et aucun formulaire vers un autre site : LibreFolio n'en utilise aucun. Un PDF n'est pas une page : il ne porte rien de tout cela. |
| Les pages de l'application web | `script-src` : uniquement les scripts propres à LibreFolio ; ses scripts inline sont autorisés par leur empreinte (hash), calculée à partir des fichiers de l'application web | Un script écrit dans la page par quelqu'un d'autre ne s'exécute pas. |
| Les pages de l'application web | `worker-src 'self' blob:` | Les workers du lecteur PDF. |
| Les pages propres à l'API à `/api/v1/docs` et `/api/v1/redoc`, uniquement là où `LIBREFOLIO_API_DOCS` est activé | `script-src 'self' https://cdn.jsdelivr.net`, `worker-src 'self' blob:`, `connect-src 'self'` | Ce sont les pages de LibreFolio, pas celles de FastAPI : Swagger UI et ReDoc depuis `cdn.jsdelivr.net` à une version fixe, avec une somme de contrôle que le navigateur vérifie (Subresource Integrity). Les scripts de démarrage viennent de votre instance : aucun script inline, aucune police Google Fonts. Le worker est celui de la recherche de ReDoc. Là où les pages sont désactivées, rien de tout cela n'existe. |
| Les scripts du build de l'application web, les fichiers sous `/_app/` | `script-src 'self'`, le même `connect-src` que les pages, `worker-src 'self' blob:`, `object-src 'none'`, `base-uri 'self'` | Elle ne s'applique que si un navigateur exécute l'un de ces fichiers comme un **worker** : il charge les scripts de LibreFolio et rien d'autre, et ne se connecte que là où les pages le peuvent. Aujourd'hui, le seul worker lancé à partir d'un fichier est celui qui traite les prix ; le worker du lecteur PDF démarre à partir d'un `blob:` et conserve la politique de la page. |
| Les pages de l'application web | `connect-src 'self'`, et l'origine de [`LIBREFOLIO_PUBLIC_URL`](../configuration_accounts/sign_ups.md#accounts) lorsqu'elle est définie | Où la page peut envoyer des requêtes : vers votre propre instance uniquement. |
| Chaque réponse, avec la [Protection des cadres](frame_protection.md#frame-protection) activée (par défaut) | `frame-ancestors 'self'`, puis les adresses de `LIBREFOLIO_FRAME_ANCESTORS` | Seules les pages propres à LibreFolio, et les pages que vous listez, peuvent l'afficher dans un cadre. |

Elle n'applique **pas** `default-src`, `style-src`, `img-src`, `font-src` ni `frame-src` : les images, les styles, les polices
et les cadres restent libres. Les icônes et les avatars hébergés sur d'autres sites arrivent au navigateur par votre
instance ; [Ce que contacte le navigateur du visiteur](../privacy_for_hosts.md#browser-requests) donne les
exceptions. La possibilité qu'une autre page affiche LibreFolio dans un cadre est décidée par la seule
[Protection des cadres](frame_protection.md#frame-protection).

Lorsque vous reconstruisez l'application web à partir des sources pendant que LibreFolio fonctionne, les empreintes
suivent le nouveau build : vous n'avez pas besoin de le redémarrer.

??? note "📄 L'aperçu PDF ne demande rien à un tiers"

    Le moteur du lecteur est la copie propre à LibreFolio, et `connect-src` reste limité à l'adresse propre à
    LibreFolio. Si cette copie est inaccessible, l'aperçu affiche le lecteur PDF de votre navigateur.

    La seule chose que le lecteur télécharge est le texte chinois, japonais et coréen, et il le demande à votre
    instance (`/api/v1/files/pdf-fonts/…`, pour les utilisateurs connectés uniquement).

    La première fois, **le
    serveur** télécharge la police depuis `cdn.jsdelivr.net` (adresse et version fixes), ne la conserve que si sa somme
    de contrôle (sha256) correspond à la liste livrée avec LibreFolio, et la stocke dans `pdf-fonts/` du [dossier de cache](../filesystem.md#cache), en dehors du répertoire de
    données.

    - Vous pouvez supprimer ce dossier : les polices sont retéléchargées lorsqu'un PDF en a besoin. Il ne fait pas
      partie d'une sauvegarde.
    - Une instance qui ne peut pas atteindre `cdn.jsdelivr.net` affiche ce PDF sans ces caractères.
    - Un fichier qui ne correspond pas à la liste est rejeté, et le journal contient un avertissement le nommant.

## 🕵️ Un script que vous n'avez pas envoyé {: #csp-blocked-script }

Un proxy, un CDN ou une extension de navigateur qui **ajoute un script** aux pages de LibreFolio est bloqué, comme tout
autre élément que LibreFolio n'a pas envoyé.

**Ce que vous voyez :**

- la page fonctionne, mais peut perdre l'élément que fournissait ce script : un compteur, une adresse obfusquée, un
  widget de l'extension ;
- la console du navigateur affiche, une fois par chargement de page :

    ```text
    LibreFolio blocked a script it did not send (<source>): a proxy, a CDN or a browser extension adds it. Guide: https://<your address>/mkdocs/admin/configuration_security/#csp
    ```

    `<source>` est l'origine de l'adresse du script (comme `https://cdn.example.com`), `inline` pour un script écrit dans la page, ou `eval` ;

- dans **Paramètres › Administration › Sécurité** ([Sécurité](../settings/security_tab.md#security-tab)), le navigateur qui l'a
  rencontré affiche l'avertissement *Cet onglet du navigateur a bloqué un script que LibreFolio n'a pas envoyé (…)*, avec les sources. L'avertissement appartient à cet
  onglet du navigateur et disparaît à sa fermeture.

Rien n'est envoyé à votre serveur : ni rapport, ni requête. La console et l'onglet sont les seuls endroits où le
navigateur le signale.

**Que faire :** désactivez l'ajout pour l'adresse de LibreFolio. Aucun paramètre n'élargit la politique.

| Qui ajoute le script | Où le corriger | Que faire |
| --- | --- | --- |
| **Cloudflare** : Rocket Loader, Email Address Obfuscation, la configuration automatique de Web Analytics | Le tableau de bord Cloudflare, pour le nom d'hôte de LibreFolio | Désactivez Rocket Loader (*Speed › Optimization*), Email Address Obfuscation (*Scrape Shield*) et la configuration automatique de Web Analytics (*Analytics & Logs › Web Analytics*). Une *Configuration Rule* peut le faire pour cet hôte seul et laisser vos autres sites tels qu'ils sont. Les noms des menus changent de temps à autre. |
| **Nginx** : un `sub_filter` qui écrit un `<script>` dans les pages | La configuration Nginx, dans le `server` ou le `location` qui fait proxy vers LibreFolio | Retirez ce `sub_filter`. |
| **Une extension de navigateur** qui ajoute un script qui lui est propre à chaque page | Le navigateur | Désactivez-la pour l'adresse de LibreFolio, ou essayez la page dans une fenêtre privée, qui s'exécute généralement sans extensions. |

Rechargez ensuite la page : la ligne a disparu de la console. L'avertissement de l'onglet Sécurité reste jusqu'à ce que
vous fermiez cet onglet du navigateur.

## 🔗 Une adresse publique qui ne peut pas être utilisée {: #csp-public-url }

`LIBREFOLIO_PUBLIC_URL` ajoute son origine (`scheme://host`, avec le port uniquement lorsqu'il ne s'agit pas de celui
par défaut) à `connect-src`. Une valeur inutilisable (sans `http://` ou `https://`, ou avec un nom d'utilisateur ou un
mot de passe) n'ajoute rien : le serveur démarre et sert comme d'habitude, et le journal contient l'avertissement
*LIBREFOLIO_PUBLIC_URL cannot be used*.

Corrigez la valeur dans **`.env`** ([Comptes et inscriptions](../configuration_accounts/sign_ups.md#accounts)).
Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

## 📡 La vérification d'adresse d'un lien de partage {: #csp-address-check }

Le champ **Adresse du serveur** des dialogues d'invitation et de réinitialisation de mot de passe de l'onglet
[Utilisateurs](../users/share_link.md#server-address) ne demande pas de données à l'adresse : la politique l'en empêcherait.

Il
charge une minuscule image transparente depuis l'adresse que vous avez saisie, `/api/v1/auth/address-probe.png`, que la
politique autorise, et lit sa taille : une taille indique que **cette** instance répond à cette adresse, une autre
qu'autre chose y répond.
