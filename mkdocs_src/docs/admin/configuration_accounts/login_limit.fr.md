# 🚦 Connexions échouées {: #login-limit }

Lorsque les connexions continuent d’échouer, LibreFolio cesse de vérifier les mots de passe pendant un moment : personne ne peut essayer mot de passe après mot de passe jusqu’à ce qu’un fonctionne. La limitation est active, sauf si vous la désactivez.

| Limite | Au-delà |
| --- | --- |
| 10 connexions échouées toutes les 15 minutes avec le même nom d’utilisateur ou la même adresse e-mail, qu’un compte les possède ou non | Toute connexion avec ce nom d’utilisateur ou cette adresse e-mail est refusée, le mot de passe correct compris, jusqu’à ce que l’échec le plus ancien date de 15 minutes. |
| 50 connexions échouées toutes les 15 minutes depuis la même adresse, quels que soient le nom d’utilisateur ou l’adresse e-mail utilisés ; une adresse IPv6 compte par son /64, le bloc qu’un abonné détient habituellement. Ne sont pas comptées les connexions qui passent par un proxy auquel LibreFolio ne fait pas confiance, sur une adresse locale : voir *Derrière un proxy inverse* ci-dessous | Toute connexion depuis cette adresse est refusée, pour n’importe quel compte, jusqu’à ce que l’échec le plus ancien date de 15 minutes. |

**Ce que voit l’utilisateur** : la page de connexion affiche *Trop de tentatives de connexion : attendez quelques minutes et réessayez.* L’attente est de 15 minutes au maximum. La réponse est la même, que le compte existe ou non : la limitation ne révèle pas quels comptes existent.

**Ce qui compte comme un échec** :

- un mot de passe incorrect, ou un nom d’utilisateur ou une adresse e-mail qu’aucun compte ne possède ;
- **un mot de passe actuel incorrect** dans **Changer le mot de passe**, ou lorsqu’un utilisateur modifie sa propre adresse e-mail dans l’onglet Profil ([Profil](../../user/settings/profile/index.md)) : cela compte comme une connexion échouée avec le nom d’utilisateur du compte, depuis la même adresse. Ainsi, 10 mots de passe actuels incorrects bloquent aussi la connexion avec ce nom d’utilisateur, et les connexions échouées avec le nom d’utilisateur bloquent ces deux vérifications : **Changer le mot de passe** et l’onglet Profil affichent alors *Trop de mots de passe incorrects : attendez quelques minutes et réessayez.* La suppression de son propre compte ne demande aucun mot de passe : rien à limiter ici ;
- **un mot de passe incorrect dans Renvoyer le lien** : sur la page de connexion, un compte en attente de la vérification de son e-mail dispose de **Renvoyer le lien**, qui vérifie le nom d’utilisateur ou l’adresse e-mail et le mot de passe comme le ferait une connexion ([Vérification de l’e-mail](../email_flows/verification.md#verification)). Cela compte comme une connexion échouée avec ce qui a été saisi, depuis la même adresse ; au-delà de la limite, la demande est refusée avant même la vérification du mot de passe, et la page indique dans combien de minutes réessayer. Le bon mot de passe efface les échecs liés à ce qui a été saisi, comme le fait une connexion réussie. Ses propres limites s’appliquent toujours ([Limites des e-mails de vérification](../email_flows/verification_limits.md#verification-limits)).

**Ce qui ne compte pas** :

- le bon mot de passe d’un compte désactivé, ou d’un compte encore en attente de la vérification de son e-mail : ni un échec ni une réussite ;
- une connexion que la limitation refuse : elle n’est pas comptée et son mot de passe n’est même pas vérifié, donc réessayer ne prolonge pas l’attente ;
- les liens d’invitation et de réinitialisation du mot de passe : leurs jetons sont de longues valeurs aléatoires que personne ne peut deviner, et une limite par adresse pourrait les refuser à tous les utilisateurs derrière le même routeur. **Mot de passe oublié ?** ne demande aucun mot de passe et possède ses propres limites : voir [Mots de passe oubliés](../email_flows/forgot_password.md#forgot-password).

**Comment elles sont comptées** :

- **une connexion réussie** efface les échecs associés au nom d’utilisateur ou à l’adresse e-mail utilisés, pas ceux de l’adresse d’où elle provient ;
- **le nom d’utilisateur et l’adresse e-mail sont comptés séparément**, même pour un seul compte : une personne qui devine son mot de passe obtient 10 essais avec le nom d’utilisateur et 10 avec l’adresse e-mail toutes les 15 minutes, tout en restant dans la limite de 50 de sa propre adresse. La casse des lettres A à Z n’a pas d’importance : `Alice` et `alice` partagent un même compteur ;
- **conservées en mémoire**, par chaque processus serveur : un redémarrage oublie tous les compteurs, ce qui permet aussi à un utilisateur qui ne peut pas attendre de se reconnecter immédiatement. Avec plusieurs processus serveur (`./dev.py server --workers N`), chacun conserve ses propres compteurs, de sorte que les limites sont N fois celles-ci ; l’image Docker n’en exécute qu’un seul.

**Derrière un proxy inverse**, l’adresse comptée est celle du visiteur, telle que LibreFolio la lit. Indiquez votre proxy à LibreFolio, en le listant dans `FORWARDED_ALLOW_IPS` ou en nommant l’en-tête qu’il définit dans `LIBREFOLIO_CLIENT_IP_HEADER` : où et comment, dans [L’adresse du visiteur](../connection_proxy/visitor_address.md#client-address). D’ici là, LibreFolio voit chaque visiteur avec l’adresse du proxy, et ce qui se passe dépend de l’emplacement du proxy :

| Proxy auquel LibreFolio ne fait pas confiance | Ce qui se passe |
| --- | --- |
| Sur une **adresse locale** (un réseau Docker, votre propre réseau ou votre VPN), comme un conteneur proxy devant l’image Docker, la configuration habituelle | LibreFolio exclut de la limite par adresse les connexions qui passent par ce proxy, afin que 50 connexions échouées provenant de n’importe qui ne puissent pas refuser toutes les connexions. La limite par nom d’utilisateur ou adresse e-mail continue de les compter. Le journal contient un avertissement par processus serveur, la première fois qu’une requête passant par un tel proxy rencontre une limite par adresse : `Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. List the proxy in FORWARDED_ALLOW_IPS, or name the header it sets in LIBREFOLIO_CLIENT_IP_HEADER` |
| Sur une **adresse publique**, comme un CDN | Chaque visiteur partage l’adresse du proxy et son compteur : 50 connexions échouées provenant de n’importe qui refusent toutes les connexions passant par le proxy, mots de passe corrects compris, pendant jusqu’à 15 minutes |

**La désactiver**, uniquement pour une instance de test dont les tests automatisés se connectent volontairement de manière incorrecte : n’importe qui peut alors essayer des mots de passe sans pause.

**Où** : dans le fichier `.env` de LibreFolio.

1. Ajoutez la ligne (la casse n’a pas d’importance) :

    ```env
    LIBREFOLIO_LOGIN_LIMIT=off
    ```

2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

    Plus rien n’est compté et plus rien n’est refusé. Chaque démarrage journalise un [avertissement](../configuration_security/startup_checks.md#startup-checks), avec `accounts.login_limit` dans `check` : `LIBREFOLIO_LOGIN_LIMIT=off: failed sign-ins are not limited; turn it back on unless this is a test instance`. La même vérification, à la demande, se trouve dans l’onglet **Sécurité** de **Paramètres › Administration** : un avertissement, compté dans le nombre affiché sur l’onglet, jusqu’à ce que la limitation soit réactivée («Sécurité» dans les [Paramètres globaux](../settings/security_tab.md)).

3. Pour réactiver la limitation, supprimez la variable ou définissez-la à `on`, puis redémarrez : elle s’applique dès le démarrage suivant. Toute autre valeur empêche le serveur de démarrer ([Comptes et inscriptions](sign_ups.md#accounts)).
