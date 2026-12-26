# 🗝️ Mots de passe oubliés {: #forgot-password }

Quelqu'un qui a oublié son mot de passe peut demander un lien de réinitialisation par e-mail, avec son nom d'utilisateur ou son adresse e-mail, sans se connecter.

**Avant la réponse :**

```mermaid
---
config:
  layout: elk
---
flowchart TD
    REQ["Mot de passe oublié ?<br>nom d'utilisateur ou adresse e-mail"] --> READY{"E-mail Prêt et<br>LIBREFOLIO_PUBLIC_URL utilisable ?"}
    READY -->|"non"| NOPE["Refusé : message court,<br>le même pour tous"]
    READY -->|"oui"| ADDR{"Compteur par adresse<br>plein ?"}
    ADDR -->|"non"| NAME{"3 par heure pour ce<br>nom ou cette adresse ?"}
    NAME -->|"non"| INST{"Limite horaire de<br>l'instance épuisée ?"}
    ADDR -->|"oui"| WAIT["Refusé : la réponse<br>indique combien de temps attendre"]
    NAME -->|"dépassé"| WAIT
    INST -->|"oui"| WAIT
    INST -->|"non"| RESP["La même réponse<br>pour tous"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class NOPE,WAIT no
```

**Après la réponse, en silence :**

```mermaid
---
config:
  layout: elk
---
flowchart TD
    RESP["Réponse déjà donnée"] --> FIND{"Un compte actif<br>correspond ?"}
    FIND -->|"non"| STOP1["Rien"]
    FIND -->|"oui"| ADMIN{"Un lien d'administrateur<br>encore valide ?"}
    ADMIN -->|"oui"| STOP1
    ADMIN -->|"non"| ACC{"Par compte : 1 toutes les 5 minutes<br>et 3 par heure dépassés ?"}
    ACC -->|"oui"| STOP2["Rien"]
    ACC -->|"non"| BOX{"Par boîte aux lettres :<br>3 par heure dépassés ?"}
    BOX -->|"oui"| STOP2
    BOX -->|"non"| SEND["E-mail avec le lien :<br>30 minutes, une fois"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class SEND ok
```

L'e-mail avec le lien est dans la langue du compte.

**La même réponse pour tous**, qu'un compte corresponde ou non :

> Si un compte actif correspond, son propriétaire reçoit un e-mail avec un lien pour choisir un nouveau mot de passe

La recherche du compte et l'envoi viennent après la réponse : personne ne peut s'en servir pour découvrir quels comptes existent.

- **Le compte** est trouvé comme le fait la connexion : nom d'utilisateur ou adresse e-mail. L'e-mail est envoyé à son adresse.
- **Le lien** remplace les liens de réinitialisation que des demandes antérieures ont envoyés au compte. Un lien créé par un administrateur, en revanche, n'est jamais annulé par une demande.
- **Un compte qui ne peut pas utiliser de mot de passe ici** ne reçoit pas de lien : associé au [fournisseur de connexion](../configuration_accounts/sso.md#sso), son e-mail dit de se connecter depuis celui-ci ; sans mot de passe et sans association, de demander à un administrateur. Un compte dont le mot de passe est [fermé](../configuration_accounts/password_login.md#password-login) et qui n'est pas associé ne reçoit rien.

C'est sûr car modifier l'adresse e-mail d'un compte demande le mot de passe actuel ([Profil](../../user/settings/profile/email-change.md)) : voir [Notes de sécurité](../email_troubleshooting/security.md#security).

**La page de connexion :**

| État de l'instance | Ce que la page affiche |
| --- | --- |
| Le mot de passe [réservé ou désactivé](../configuration_accounts/password_login.md#password-login) | **Vous n’arrivez pas à vous connecter ?** à la place de **Mot de passe oublié ?** : à qui demander, sans formulaire. |
| E-mail **Prêt** et un `LIBREFOLIO_PUBLIC_URL` utilisable | **Mot de passe oublié ?** ouvre le formulaire correspondant, sans les commandes serveur (elles restent dans [Outils en ligne de commande](../users/command_line/reset_lock.md#reset-a-password-or-lock-an-account)). Ce que dit le formulaire : sous le tableau. |
| Sinon, sur votre propre installation | Cette commande, ouverte, sous l'avertissement : *La récupération par e-mail n'est pas disponible sur cette instance. Réinitialisez votre mot de passe depuis le terminal du serveur, ou demandez à votre administrateur un lien de réinitialisation de mot de passe.* |
| Sinon, sur une instance gérée, ou lorsque la page ne peut pas lire la configuration de l'instance depuis le serveur | Seul le conseil : *Demandez à votre administrateur un lien de réinitialisation de mot de passe : il peut en créer un pour votre compte.* |

Quand le formulaire est là :

- après une demande, il indique *E-mail envoyé : vérifiez aussi votre dossier de spam.*, le même message pour tous ;
- son bouton décompte 5 minutes, l'intervalle pour un compte, avant la prochaine demande ; un rechargement de la page conserve
  le décompte ;
- sur une instance gérée, le conseil de la dernière ligne s'affiche aussi sous le formulaire.

Un administrateur crée ce lien dans **Paramètres › Administration › Utilisateurs**, même sans e-mail ([Liens de réinitialisation de mot de passe](../users/reset_links.md#reset-links)).

**Les limites :**

| Limite | Au-delà |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` demandes par heure (20 par défaut) depuis la même adresse. Un compteur partagé avec les inscriptions et avec **Renvoyer le lien** ([Limites sur les e-mails d'activation et de réinitialisation de mot de passe](activation_limits.md#activation-limits)). Une adresse IPv6 compte par son /64, le bloc qu'un abonné détient habituellement. | Refusé jusqu'à ce qu'une place se libère dans ce compteur, ou dans la limite horaire de l'instance si celle-ci attend plus longtemps. La réponse indique combien de temps. |
| 3 demandes par heure pour le même nom d'utilisateur ou la même adresse e-mail, qu'un compte corresponde ou non | Refusé jusqu'à ce que la plus ancienne ait une heure. |
| La limite horaire de l'instance, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Refusé jusqu'à ce qu'un nouvel e-mail puisse être envoyé. |
| 3 e-mails par heure vers la même boîte aux lettres, quel que soit le compte concerné et quelle que soit l'écriture de son adresse | Rien n'est envoyé ; la réponse reste la même. |
| 1 e-mail toutes les 5 minutes, et 3 par heure, pour le même compte, liens créés par un administrateur inclus | Rien n'est envoyé ; la réponse reste la même. Deux demandes au même moment ne peuvent pas être toutes deux envoyées. |

Où vivent les compteurs :

- la limite par compte compte les liens de réinitialisation du compte dans la base de données ;
- les autres sont dans [un petit fichier à part](../filesystem.md#attempt-limits) : un seul compteur pour toute l'instance, qu'un redémarrage ne remet pas à zéro ;
- un e-mail de réinitialisation qui n'est pas parti compte quand même, pour le compte et pour la boîte aux lettres.

**Une boîte aux lettres, quelle que soit l'écriture de son adresse.** La limite par boîte aux lettres compte les alias d'une adresse comme une seule boîte aux lettres :

| Écriture | Boîte aux lettres comptée |
| --- | --- |
| Majuscules | Ne comptent pas. |
| `name+news@example.com` | `name@example.com` : un `+tag` ne compte pas, quel que soit le domaine. |
| `first.last@googlemail.com` | `firstlast@gmail.com` : les points d'une adresse Gmail ne comptent pas, et `googlemail.com` vaut `gmail.com`. |

- Les limites des [e-mails de vérification](verification_limits.md#verification-limits) et des [avis de changement d'e-mail](email_change.md#email-change-notice) comptent de la même façon.
- Chaque e-mail est quand même envoyé à l'adresse exactement telle que le compte la détient.
- Une boîte aux lettres qui accepte du courrier sous n'importe quel nom, comme un domaine fourre-tout ou le `anything@user.fastmail.com` de Fastmail, compte chaque nom séparément : seule la limite horaire de l'instance les retient.

**Derrière un proxy inverse**, l'adresse qui compte est celle du visiteur, telle que LibreFolio la lit ([L'adresse du visiteur](../connection_proxy/visitor_address.md#client-address)) :

```mermaid
---
config:
  layout: elk
---
flowchart TD
    Q1{"LIBREFOLIO_CLIENT_IP_HEADER<br>défini ?"} -->|"oui"| HDR["Adresse dans l'en-tête du proxy<br>(Fly-Client-IP, X-Real-IP)"]
    Q1 -->|"non"| Q2{"Proxy listé dans<br>FORWARDED_ALLOW_IPS ?"}
    Q2 -->|"oui"| XFF["uvicorn lit<br>X-Forwarded-For"]
    Q2 -->|"non : proxy non approuvé"| Q3{"Adresse<br>du proxy"}
    Q3 -->|"locale : Docker, LAN, VPN"| LOC["Limites par adresse ignorées ;<br>les autres comptent"]
    Q3 -->|"publique : un CDN"| PUB["Tout le monde partage<br>le compteur du proxy"]
```

- **Avec `LIBREFOLIO_CLIENT_IP_HEADER`**, **dans le fichier `.env`**, LibreFolio lit l'adresse dans l'en-tête que votre proxy définit avec l'adresse du visiteur (`Fly-Client-IP` sur Fly.io, `X-Real-IP` depuis Nginx) :

    ```bash
    LIBREFOLIO_CLIENT_IP_HEADER=X-Real-IP
    ```

    Ne le définissez que si chaque requête traverse ce proxy : un visiteur qui atteint LibreFolio directement pourrait écrire l'en-tête.

- **Sinon**, c'est l'adresse que voit le serveur (uvicorn). uvicorn ne prend l'adresse du visiteur dans l'en-tête `X-Forwarded-For` du proxy que lorsque l'adresse du proxy est listée dans `FORWARDED_ALLOW_IPS` (`127.0.0.1` par défaut). Listez-y les adresses ou réseaux de votre proxy, **dans le fichier `.env`** :

    ```bash
    FORWARDED_ALLOW_IPS=172.18.0.0/16
    ```

    Jamais `*` : uvicorn prendrait la première adresse de l'en-tête, que le visiteur peut écrire.

- **Un proxy non approuvé sur une adresse locale**, comme un conteneur proxy devant l'image Docker, la configuration habituelle : un visiteur ne peut pas épuiser le compteur de **Mot de passe oublié ?**, de **Renvoyer le lien** et des inscriptions pour tout le monde.

    Les limites par nom d'utilisateur ou adresse e-mail, par compte et par boîte aux lettres, ainsi que la limite horaire de l'instance, comptent toujours.

    Le journal avertit une fois par processus serveur, et les contrôles de sécurité le signalent comme un avertissement de `platform.client_address` ([L'adresse du visiteur](../connection_proxy/visitor_address.md#client-address)).
- **Un proxy non approuvé sur une adresse publique**, comme un CDN : les premières `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` demandes de n'importe qui épuisent le compteur via le proxy pour tout le monde, pendant jusqu'à une heure. Indiquez le proxy à LibreFolio.
