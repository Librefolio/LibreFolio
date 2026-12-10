# 🖼️ Protection des cadres {: #frame-protection }

Elle décide si une page à **une autre adresse** peut afficher LibreFolio dans un cadre. Une autre adresse, c'est un
autre nom d'hôte, ou le même sur un autre port : un tableau de bord Home Assistant à `http://homeassistant.local:8123`
qui affiche LibreFolio depuis `http://homeassistant.local:6040`.

| `LIBREFOLIO_FRAME_PROTECTION` | Effet |
| --- | --- |
| `false`, la valeur par défaut sur une installation personnelle | N'importe quelle page peut afficher LibreFolio dans un cadre. |
| `true` | Seules les pages propres à LibreFolio peuvent l'afficher dans un cadre ; partout ailleurs, le navigateur refuse de l'afficher. |

**Quand l'activer :** sur une installation personnelle, laissez-la désactivée si une de vos pages affiche LibreFolio
dans un cadre, comme un tableau de bord Home Assistant : avec l'interrupteur activé, le navigateur refuserait d'y
afficher LibreFolio. Si aucune de vos pages ne le fait, activez-la : aucun autre site ne pourra afficher LibreFolio
dans ses propres pages.

1. **Dans le fichier `.env`**, ajoutez :

    ```env
    LIBREFOLIO_FRAME_PROTECTION=true
    ```

2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
   Chaque réponse porte désormais `X-Frame-Options: SAMEORIGIN` et `Content-Security-Policy: frame-ancestors 'self'`, la
   même règle dans l'en-tête plus ancien et dans le plus récent.

Lorsque l'interrupteur est activé :

- le même champ `Content-Security-Policy` porte aussi les trois règles que [LibreFolio applique à ses pages](csp.md#csp) dans
  chaque profil (`object-src 'none'`, `base-uri 'self'`, `form-action 'self'`) : elles ne dépendent pas de cet
  interrupteur. Un PDF ne conserve que `frame-ancestors 'self'`, pour que le navigateur puisse encore l'afficher ;
- une réponse `304 Not Modified` ne reçoit que `X-Frame-Options`, pour que le navigateur conserve la politique de la
  copie qu'il possède déjà.

C'est la vérification `platform.frame_protection` des [vérifications au démarrage](startup_checks.md#startup-checks). Elle passe
toujours, et le journal n'en dit rien ; **Paramètres › Administration › Sécurité** la liste parmi les
[vérifications réussies](../settings/security_tab.md#security-passed) :

| Interrupteur | L'onglet dit |
| --- | --- |
| Activé | *Seules les pages de LibreFolio peuvent l'afficher dans un cadre.* |
| Désactivé, sur une installation personnelle | *Des pages à une autre adresse, comme vos tableaux de bord, peuvent afficher LibreFolio dans un cadre : le réglage par défaut d'une installation personnelle.* |
