# 🚦 Connexions échouées {: #login-limit }

Lorsque les connexions continuent d’échouer, LibreFolio cesse de vérifier les mots de passe pendant un moment : personne ne peut essayer mot de passe après mot de passe jusqu’à ce qu’un fonctionne. La limitation est active, sauf si vous la désactivez.

| Limite | Au-delà |
| --- | --- |
| 10 connexions échouées toutes les 15 minutes avec le même nom d’utilisateur ou la même adresse e-mail depuis la même adresse, qu’un compte les possède ou non | Toute connexion avec ce nom d’utilisateur ou cette adresse e-mail depuis cette adresse est refusée, le mot de passe correct compris, jusqu’à ce que l’échec le plus ancien date de 15 minutes. Depuis une autre adresse, la connexion fonctionne encore : personne ne peut donc verrouiller un utilisateur en connaissant simplement son e-mail. |
| 50 connexions échouées toutes les 15 minutes depuis la même adresse, quels que soient le nom d’utilisateur ou l’adresse e-mail utilisés ; une adresse IPv6 compte par son /64, le bloc qu’un abonné détient habituellement. Ne sont pas comptées les connexions qui passent par un proxy auquel LibreFolio ne fait pas confiance, sur une adresse locale : voir *Derrière un proxy inverse* ci-dessous | Toute connexion depuis cette adresse est refusée, pour n’importe quel compte, jusqu’à ce que l’échec le plus ancien date de 15 minutes. |

Chaque connexion rencontre la limitation avant son mot de passe :

```mermaid
flowchart LR
    A[Connexion] --> B{Au-delà d'une limite ?}
    B -- oui --> C[Refusée :<br>non comptée]
    B -- non --> D{Mot de passe correct ?}
    D -- non --> E[Échec compté]
    D -- oui --> F[Connecté :<br>ses échecs effacés]
```

Une connexion refusée n’est même pas vérifiée : frapper de nouveau ne prolonge donc pas l’attente et n’indique pas si le mot de passe était correct.

**Ce que voit l’utilisateur** : la page de connexion affiche *Trop de tentatives de connexion : attendez quelques minutes et réessayez.* L’attente est de 15 minutes au maximum. La réponse est la même, que le compte existe ou non : la limitation ne révèle pas quels comptes existent.

**Ce qui compte comme un échec** :

- un mot de passe incorrect, ou un nom d’utilisateur ou une adresse e-mail qu’aucun compte ne possède ;
- **un mot de passe actuel incorrect** dans **Changer le mot de passe**, ou lorsqu’un utilisateur modifie sa propre adresse e-mail dans l’onglet Profil ([Profil](../../user/settings/profile/index.md)) : cela compte comme une connexion échouée avec le nom d’utilisateur du compte, depuis la même adresse.

    Ainsi, 10 mots de passe actuels incorrects bloquent aussi la connexion avec ce nom d’utilisateur depuis cette adresse, et les connexions échouées avec le nom d’utilisateur depuis une adresse bloquent de là ces deux vérifications : **Changer le mot de passe** et l’onglet Profil affichent alors *Trop de mots de passe incorrects : attendez quelques minutes et réessayez.*

    La suppression de son propre compte ne demande aucun mot de passe : rien à limiter ici ;
- **un mot de passe incorrect dans Renvoyer le lien** : sur la page de connexion, un compte en attente de la vérification de son e-mail dispose de **Renvoyer le lien**, qui vérifie le nom d’utilisateur ou l’adresse e-mail et le mot de passe comme le ferait une connexion ([Vérification de l’e-mail](../email_flows/verification.md#verification)).

    Cela compte comme une connexion échouée avec ce qui a été saisi, depuis la même adresse ; au-delà de la limite, la demande est refusée avant même la vérification du mot de passe, et la page indique dans combien de minutes réessayer.

    Le bon mot de passe efface les échecs liés à ce qui a été saisi depuis cette adresse, comme le fait une connexion réussie. Ses propres limites s’appliquent toujours ([Limites des e-mails de vérification](../email_flows/verification_limits.md#verification-limits)).

**Ce qui ne compte pas** :

- le bon mot de passe d’un compte désactivé, ou d’un compte encore en attente de la vérification de son e-mail : ni un échec ni une réussite ;
- une connexion que la limitation refuse : elle n’est pas comptée et son mot de passe n’est même pas vérifié, donc réessayer ne prolonge pas l’attente ;
- les liens d’invitation et de réinitialisation du mot de passe : leurs jetons sont de longues valeurs aléatoires que personne ne peut deviner, et une limite par adresse pourrait les refuser à tous les utilisateurs derrière le même routeur. **Mot de passe oublié ?** ne demande aucun mot de passe et possède ses propres limites : voir [Mots de passe oubliés](../email_flows/forgot_password.md#forgot-password).

**Comment elles sont comptées** :

- **une connexion réussie** efface les échecs associés au nom d’utilisateur ou à l’adresse e-mail utilisés depuis sa propre adresse : pas ceux du même nom d’utilisateur depuis d’autres adresses, ni ceux de l’adresse ;
- **le nom d’utilisateur et l’adresse e-mail sont comptés séparément**, même pour un seul compte : une personne qui devine son mot de passe obtient, depuis chaque adresse, 10 essais avec le nom d’utilisateur et 10 avec l’adresse e-mail toutes les 15 minutes, tout en restant dans la limite de 50 de cette adresse. La casse des lettres A à Z n’a pas d’importance : `Alice` et `alice` partagent un même compteur ;
- **l’attente se mesure en temps réel** : elle continue pendant que le serveur est arrêté ou que la machine est en veille, et un redémarrage n’y met pas fin ;
- **un seul compteur pour toute l’instance**, même avec plusieurs processus serveur (`./dev.py server --workers N`).

??? info "Si la date du serveur change"

    L’attente suit la date du serveur. Quand la date recule, une attente en cours recommence à partir de ce moment : 15 minutes au maximum. Quand elle avance, l’attente se termine plus tôt.

**Derrière un proxy inverse**, l’adresse comptée est celle du visiteur, telle que LibreFolio la lit.

Indiquez votre proxy à LibreFolio, en le listant dans `FORWARDED_ALLOW_IPS` ou en nommant l’en-tête qu’il définit dans `LIBREFOLIO_CLIENT_IP_HEADER` : où et comment, dans [L’adresse du visiteur](../connection_proxy/visitor_address.md#client-address). D’ici là, LibreFolio voit chaque visiteur avec l’adresse du proxy, et ce qui se passe dépend de l’emplacement du proxy :

- **Un proxy sur une adresse locale** (un réseau Docker, votre propre réseau ou votre VPN), comme un conteneur proxy devant l’image Docker, la configuration habituelle. Ses connexions restent hors de la limite par adresse, de sorte que 50 connexions échouées provenant de n’importe qui ne puissent pas refuser toutes les connexions. Le journal contient un [avertissement](#untrusted-proxy-warning).

    La limite par nom d’utilisateur ou adresse e-mail continue de les compter, comme un seul compteur pour tous ceux qui sont derrière le proxy : 10 connexions échouées avec un nom d’utilisateur le refusent à tous ceux qui sont derrière le proxy, et pas seulement à celui qui se connecte depuis une adresse à lui.

- **Un proxy sur une adresse publique**, comme un CDN. Chaque visiteur partage l’adresse du proxy et son compteur : 50 connexions échouées provenant de n’importe qui refusent toutes les connexions passant par le proxy, mots de passe corrects compris, pendant jusqu’à 15 minutes.

## ⚠️ L’avertissement du proxy non fiable {: #untrusted-proxy-warning }

Une fois par processus serveur, la première fois qu’une requête passant par un proxy sur une adresse locale rencontre une limite par adresse :

`Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. List the proxy in FORWARDED_ALLOW_IPS, or name the header it sets in LIBREFOLIO_CLIENT_IP_HEADER`

## 🔓 La désactiver {: #login-limit-off }

Uniquement pour une instance de test dont les tests automatisés se connectent volontairement de manière incorrecte : n’importe qui peut alors essayer des mots de passe sans pause.

**Où** : dans le fichier `.env` de LibreFolio.

1. Ajoutez la ligne (la casse n’a pas d’importance) :

    ```env
    LIBREFOLIO_LOGIN_LIMIT=off
    ```

2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

    Plus rien n’est compté et plus rien n’est refusé. Sur une instance gérée, cela vaut aussi pour les mots de passe d’une sauvegarde essayés avant une restauration, limités sinon à 10 erreurs toutes les 15 minutes. Chaque démarrage journalise un [avertissement](../configuration_security/startup_checks.md#startup-checks), avec `accounts.login_limit` dans `check` : `LIBREFOLIO_LOGIN_LIMIT=off: failed sign-ins are not limited; turn it back on unless this is a test instance`.

    La même vérification, à la demande, se trouve dans l’onglet **Sécurité** de **Paramètres › Administration** : un avertissement, compté dans le nombre affiché sur l’onglet, jusqu’à ce que la limitation soit réactivée («Sécurité» dans les [Paramètres globaux](../settings/security_tab.md)).

3. Pour réactiver la limitation, supprimez la variable ou définissez-la à `on`, puis redémarrez : elle s’applique dès le démarrage suivant. Toute autre valeur empêche le serveur de démarrer ([Comptes et inscriptions](sign_ups.md#accounts)).
