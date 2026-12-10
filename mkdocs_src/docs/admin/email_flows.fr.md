# 📬 E-mail : liens et messages

Les messages que LibreFolio envoie une fois l'e-mail opérationnel, flux par flux :

- les **liens** pour les invitations et les réinitialisations de mot de passe ;
- les **mots de passe oubliés** ;
- les **limites** sur ces e-mails ;
- la **vérification** des nouvelles adresses ;
- la **confirmation** d'une nouvelle adresse demandée depuis le Profil ;
- l'avis d'un **changement d'adresse**.

L'e-mail doit d'abord fonctionner : les variables SMTP, l'onglet **E-mail** et l'e-mail de test se trouvent dans [E-mail](email.md).
Quand un message ne part pas : [E-mail : quand il ne fonctionne pas](email_troubleshooting.md).

---

## 🌐 E-mails avec un lien {: #public-url }

Un lien d'invitation ou de réinitialisation de mot de passe envoyé par e-mail est construit **uniquement** à partir de `LIBREFOLIO_PUBLIC_URL`.
Jamais à partir de l'adresse utilisée par le navigateur, ni de quoi que ce soit d'autre dans une requête.

```mermaid
flowchart TD
    REQ["E-mail avec un lien à envoyer"] --> CHK{"LIBREFOLIO_PUBLIC_URL<br>défini et valide ?"}
    CHK -->|"non"| REF["Refusé :<br>EMAIL_LINKS_UNAVAILABLE"]
    CHK -->|"oui"| BUILD["Lien = LIBREFOLIO_PUBLIC_URL<br>+ page + partie secrète"]
    BROWSER["Adresse du navigateur,<br>données de la requête"] -. "jamais utilisé" .-> BUILD
    BUILD --> MAIL["E-mail envoyé,<br>lien valable une fois"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class REF no
    class MAIL ok
```

L'e-mail nomme l'instance, par l'hôte de `LIBREFOLIO_PUBLIC_URL`, et indique la durée de validité du lien.

```text
https://librefolio.example.com/reset-password#token=…
```

!!! info "🛡️ Pourquoi"

    N'importe qui peut envoyer à LibreFolio une requête qui nomme une autre adresse.
    Si le lien était construit à partir de la requête, un inconnu pourrait faire envoyer par LibreFolio à l'un de vos utilisateurs un vrai lien
    vers un site qui lui appartient, et récupérer sa partie secrète quand l'utilisateur l'ouvre.

**Où le définir : le fichier `.env` de LibreFolio.** L'adresse à laquelle vos utilisateurs ouvrent LibreFolio :

```bash
LIBREFOLIO_PUBLIC_URL=https://librefolio.example.com
```

| Règle | Valeur |
| --- | --- |
| Schéma | `http://` ou `https://`, puis un nom d'hôte |
| Interdit | nom d'utilisateur ou mot de passe, `?` ou `#`, espaces |

C'est la même variable que la ligne de commande place devant les liens qu'elle affiche : [Comptes et inscriptions](configuration_accounts.md#accounts).

**La branche « non »** du diagramme (variable manquante, ou adresse qui enfreint ces règles), outre le refus `EMAIL_LINKS_UNAVAILABLE` :

- l'e-mail de test fonctionne toujours ;
- **Exiger la vérification de l'e-mail** ne peut pas être activé ([Vérification de l'e-mail](#verification)) ;
- les liens que vous copiez, depuis la [ligne de commande](cli_tools.md) par exemple, restent tels quels.

**Durée de validité des liens**, indiquée dans l'e-mail :

| Lien | Valable pendant |
| --- | --- |
| Nouvelle invitation | 7 jours |
| Réinitialisation de mot de passe | 30 minutes |
| Vérification | 24 heures |
| Configuration de l'administrateur initial | 72 heures |

**La partie secrète** du lien vient après `#` : les navigateurs ne l'envoient jamais au serveur, elle reste donc hors des journaux du serveur et du proxy.

**Pour le vérifier :**

- Avec l'e-mail **Prêt**, Paramètres › Administration › E-mail affiche un avis lorsque `LIBREFOLIO_PUBLIC_URL` n'est pas défini ou ne peut pas être utilisé, et le journal de démarrage contient une ligne ([Ce que dit le journal](email_troubleshooting.md#logs)).
- Une fois qu'il peut être utilisé, l'onglet affiche l'adresse et vérifie, depuis votre navigateur, que cette instance y répond : [L'adresse dans les liens envoyés par e-mail](email.md#links-check).
- Depuis n'importe où, `/api/v1/system/instance` affiche `"links": true` lorsque l'e-mail et l'adresse sont tous deux corrects.

---

## 📨 Liens envoyés par un administrateur {: #admin-links }

Un lien d'invitation ou de réinitialisation de mot de passe créé par un administrateur peut être envoyé par e-mail, au lieu d'être copié à la main.

Condition : e-mail **Prêt** et un `LIBREFOLIO_PUBLIC_URL` utilisable ([E-mails avec un lien](#public-url)).
Alors les boîtes de dialogue d'invitation et de réinitialisation de mot de passe de [Utilisateurs & invitations](users/share_link.md#send-by-email) affichent **Envoyer par e-mail** sous le lien.

```mermaid
---
config:
  sequence:
    actorMargin: 20
    width: 120
    messageMargin: 20
---
sequenceDiagram
    participant A as Administrateur
    participant F as Boîte de dialogue
    participant L as LibreFolio
    A->>F: Invitation, ou<br>lien de réinitialisation de mot de passe
    F-->>A: Lien + Envoyer par e-mail
    A->>F: Envoyer par e-mail
    F->>L: Uniquement la partie secrète
    Note over L: E-mail : lien depuis<br>LIBREFOLIO_PUBLIC_URL
    L-->>F: Résultat
    F-->>A: Résultat
```

**Le résultat**, affiché dans la boîte de dialogue :

```mermaid
flowchart TD
    S["Envoyer par e-mail"] --> V{"Lien valide ?"}
    V -->|"expiré, utilisé<br>ou révoqué"| NO["Refusé :<br>créez-en un nouveau"]
    V -->|"oui"| P{"E-mail restant ?"}
    P -->|"non"| ERR["La raison<br>(Erreurs d'envoi)"]
    P -->|"oui"| OK["Envoyé à …<br>adresse et langue"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class NO,ERR no
    class OK ok
```

| | Invitation | Lien de réinitialisation de mot de passe |
| --- | --- | --- |
| **Envoyer à** | Commence par l'adresse écrite dans l'invitation ; vous pouvez la modifier. | Aucun champ : il est envoyé à l'adresse de son compte. |
| **Langue de l'e-mail** | Choisie dans la boîte de dialogue (tableau ci-dessous) ; sans choix, la **langue par défaut** de l'instance. | La langue de son compte. |
| Contenu | Vous nomme comme la personne qui invite et indique, le cas échéant, que le nouveau compte sera administrateur. | — |
| Condition | — | Uniquement tant que le compte est actif. |

| Choix de langue | Effet |
| --- | --- |
| **La langue de l'instance** | L'e-mail est dans la **langue par défaut** de l'instance ([Paramètres globaux](settings.md)). |
| English, Italiano, Français, Español | Pour quelqu'un qui en lit une autre. |

La langue de l'e-mail est celle de l'e-mail uniquement : elle ne devient pas la langue du compte que crée l'invitation.

Pour définir la **langue par défaut** avant qu'un administrateur ne l'ait enregistrée, **dans le fichier `.env`** (`en`, `it`, `fr` ou `es`) :

```bash
LIBREFOLIO_DEFAULT_LANGUAGE=it
```

Voir [Variables d'environnement](configuration_accounts.md#accounts).

- **Le lien dans l'e-mail commence par `LIBREFOLIO_PUBLIC_URL`**, quelle que soit l'**Adresse du serveur** affichée dans la boîte de dialogue : seule la partie secrète du lien transite depuis la boîte de dialogue. La boîte de dialogue l'indique au-dessus du bouton.
- Pourquoi un e-mail n'est pas parti : [Erreurs d'envoi](email_troubleshooting.md#sending-errors).
- Chaque e-mail compte dans la limite horaire.

---

## 🗝️ Mots de passe oubliés {: #forgot-password }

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

C'est sûr car modifier l'adresse e-mail d'un compte demande le mot de passe actuel ([Profil](../user/settings/profile.md)) : voir [Notes de sécurité](email_troubleshooting.md#security).

**La page de connexion :**

| État de l'instance | Ce que la page affiche |
| --- | --- |
| E-mail **Prêt** et un `LIBREFOLIO_PUBLIC_URL` utilisable | **Mot de passe oublié ?** ouvre le formulaire correspondant, sans les commandes serveur (elles restent dans [Outils en ligne de commande](users/command_line.md#reset-a-password-or-lock-an-account)). Après une demande, le formulaire indique *E-mail envoyé : vérifiez aussi votre dossier de spam.*, le même message pour tous, et son bouton décompte 5 minutes, l'intervalle pour un compte, avant la prochaine demande ; un rechargement de la page conserve le décompte. Sur une instance gérée, le conseil de la dernière ligne s'affiche aussi sous le formulaire. |
| Sinon, sur votre propre installation | Cette commande, ouverte, sous l'avertissement : *La récupération par e-mail n'est pas disponible sur cette instance. Réinitialisez votre mot de passe depuis le terminal du serveur, ou demandez à votre administrateur un lien de réinitialisation de mot de passe.* |
| Sinon, sur une instance gérée, ou lorsque la page ne peut pas lire la configuration de l'instance depuis le serveur | Seul le conseil : *Demandez à votre administrateur un lien de réinitialisation de mot de passe : il peut en créer un pour votre compte.* |

Un administrateur crée ce lien dans **Paramètres › Administration › Utilisateurs**, même sans e-mail ([Liens de réinitialisation de mot de passe](users/reset_links.md#reset-links)).

**Les limites :**

| Limite | Au-delà |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` demandes par heure (20 par défaut) depuis la même adresse. Un compteur partagé avec les inscriptions et avec **Renvoyer le lien** ([Limites sur les e-mails d'activation et de réinitialisation de mot de passe](#activation-limits)). Une adresse IPv6 compte par son /64, le bloc qu'un abonné détient habituellement. | Refusé jusqu'à ce qu'une place se libère dans ce compteur, ou dans la limite horaire de l'instance si celle-ci attend plus longtemps. La réponse indique combien de temps. |
| 3 demandes par heure pour le même nom d'utilisateur ou la même adresse e-mail, qu'un compte corresponde ou non | Refusé jusqu'à ce que la plus ancienne ait une heure. |
| La limite horaire de l'instance, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Refusé jusqu'à ce qu'un nouvel e-mail puisse être envoyé. |
| 3 e-mails par heure vers la même boîte aux lettres, quel que soit le compte concerné et quelle que soit l'écriture de son adresse | Rien n'est envoyé ; la réponse reste la même. |
| 1 e-mail toutes les 5 minutes, et 3 par heure, pour le même compte, liens créés par un administrateur inclus | Rien n'est envoyé ; la réponse reste la même. Deux demandes au même moment ne peuvent pas être toutes deux envoyées. |

Où vivent les compteurs :

- la limite par compte compte les liens de réinitialisation du compte dans la base de données ;
- les autres sont conservés dans la mémoire de chaque processus serveur : avec plusieurs processus, chacun a son propre compteur, et un redémarrage les oublie ;
- un e-mail de réinitialisation qui n'est pas parti compte quand même, pour le compte et pour la boîte aux lettres.

**Une boîte aux lettres, quelle que soit l'écriture de son adresse.** La limite par boîte aux lettres compte les alias d'une adresse comme une seule boîte aux lettres :

| Écriture | Boîte aux lettres comptée |
| --- | --- |
| Majuscules | Ne comptent pas. |
| `name+news@example.com` | `name@example.com` : un `+tag` ne compte pas, quel que soit le domaine. |
| `first.last@googlemail.com` | `firstlast@gmail.com` : les points d'une adresse Gmail ne comptent pas, et `googlemail.com` vaut `gmail.com`. |

- Les limites des [e-mails de vérification](#verification-limits) et des [avis de changement d'e-mail](#email-change-notice) comptent de la même façon.
- Chaque e-mail est quand même envoyé à l'adresse exactement telle que le compte la détient.
- Une boîte aux lettres qui accepte du courrier sous n'importe quel nom, comme un domaine fourre-tout ou le `anything@user.fastmail.com` de Fastmail, compte chaque nom séparément : seule la limite horaire de l'instance les retient.

**Derrière un proxy inverse**, l'adresse qui compte est celle du visiteur, telle que LibreFolio la lit ([L'adresse du visiteur](connection_proxy.md#client-address)) :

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

- **Un proxy non approuvé sur une adresse locale**, comme un conteneur proxy devant l'image Docker, la configuration habituelle : un visiteur ne peut pas épuiser le compteur de **Mot de passe oublié ?**, de **Renvoyer le lien** et des inscriptions pour tout le monde. Les limites par nom d'utilisateur ou adresse e-mail, par compte et par boîte aux lettres, ainsi que la limite horaire de l'instance, comptent toujours. Le journal avertit une fois par processus serveur, et les contrôles de sécurité le signalent comme un avertissement de `platform.client_address` ([L'adresse du visiteur](connection_proxy.md#client-address)).
- **Un proxy non approuvé sur une adresse publique**, comme un CDN : les premières `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` demandes de n'importe qui épuisent le compteur via le proxy pour tout le monde, pendant jusqu'à une heure. Indiquez le proxy à LibreFolio.

---

## 🚦 Limites sur les e-mails d'activation et de réinitialisation de mot de passe {: #activation-limits }

Les e-mails qui activent un compte et ceux qui réinitialisent un mot de passe sont retenus par **deux compteurs**, les mêmes pour toutes les façons de les demander.
Chacun compte sur les 60 dernières minutes, dans la mémoire de chaque processus serveur.

| Compteur | Variable | Par défaut | Ce qu'il compte |
| --- | --- | --- | --- |
| **Par adresse** | `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` | 20 par heure | Les e-mails qui partent pour une adresse client (une adresse IPv6 par son /64), en un seul compteur : les inscriptions, chaque **Renvoyer le lien** avec le bon mot de passe et chaque **Mot de passe oublié ?** pour un compte qui existe. Les tentatives ne sont pas comptées (diagramme ci-dessous). |
| **Par instance** | `LIBREFOLIO_SMTP_MAX_PER_HOUR` | 50 par heure | Chaque e-mail que l'instance envoie : activations, réinitialisations, invitations, avis. |

**Le compteur par adresse compte les e-mails qui partent, pas les tentatives :**

```mermaid
flowchart TD
    REQ["Inscription, Renvoyer le lien,<br>Mot de passe oublié ?"] --> FULL{"Compteur par adresse<br>plein ?"}
    FULL -->|"oui, inscription"| HELD["Compte créé,<br>e-mail retenu"]
    FULL -->|"oui, les deux autres"| REJ["Refusé immédiatement,<br>avant le mot de passe"]
    FULL -->|"non"| NEXT["Les autres contrôles<br>(diagramme ci-dessous)"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class REJ no
```

**Quand le compteur n'est pas plein**, la place n'est consommée que si les autres contrôles passent :

```mermaid
flowchart TD
    OTHER{"Les autres contrôles : mot de passe,<br>nom existant, compte, boîte aux lettres, instance"} -->|"refusé"| FREE["Aucune place consommée"]
    OTHER -->|"réussi"| SEND["Consomme une place, maintenant"]
    SEND --> SMTP{"Le serveur SMTP<br>l'accepte ?"}
    SMTP -->|"non"| CNT["Reste compté :<br>il a été tenté"]
    SMTP -->|"oui"| OK["Envoyé"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class OK ok
```

Ceux-ci ne lui coûtent rien :

- un mot de passe erroné : il a sa propre limite ;
- une demande pour un nom qu'aucun compte ne possède (pour **Mot de passe oublié ?**, la réponse est la même qu'un compte corresponde ou non) ;
- une demande refusée par une autre limite, comme un **Renvoyer le lien** refusé par la limite par compte ou par boîte aux lettres.

Trois autres limites restent telles quelles. Ce ne sont pas des compteurs d'e-mails d'activation, et elles ont rarement d'importance pour un compte dont l'e-mail a été retenu : rien n'a encore atteint sa boîte aux lettres.

| Limite | S'applique à |
| --- | --- |
| La limite de connexion sur les **mots de passe erronés** ([Connexions échouées](configuration_accounts.md#login-limit)) | **Renvoyer le lien**, qui la partage avec la page de connexion. |
| **3 e-mails par heure vers la même boîte aux lettres** | LibreFolio ne peut pas servir à inonder l'adresse de quelqu'un d'autre. |
| **1 e-mail toutes les 5 minutes, et 3 par heure, pour le même compte** | **Renvoyer le lien**. |

**Combien de temps attendre.** La réponse indique combien de secondes attendre, et ce temps est exact : le **plus long** des délais des compteurs qui ont retenu la demande.
La même demande faite à ce moment passe, sauf si d'autres personnes du même réseau ont utilisé la place entre-temps : la réponse indique alors le nouveau délai.

**Un exemple.** Un bureau avec une seule adresse internet et une limite de 20.

| Heure | Ce qui se passe |
| --- | --- |
| 9h00 – 9h40 | Vingt collègues s'inscrivent : leurs vingt e-mails partent. |
| 9h45 | Le vingt-et-unième, Mario, s'inscrit. Son compte est créé, mais son e-mail est retenu : la page lui dit de réessayer dans environ 15 minutes, le temps que l'e-mail de 9h00 quitte le compteur à 10h00. |
| 9h46 | Mario se connecte et redemande le lien : le même compteur le refuse, pendant 14 minutes. |
| 10h00 | Il redemande avec son nom d'utilisateur et son mot de passe : le lien part. |

Le compteur par adresse est partagé à dessein, avec une conséquence à connaître : lorsqu'un réseau a épuisé son compteur avec des inscriptions, **Mot de passe oublié ?** depuis ce réseau attend aussi, jusqu'à ce qu'une place se libère.

Pour un réseau où beaucoup de personnes s'inscrivent ensemble, comme une école ou un bureau, augmentez `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` **dans le fichier `.env`**.
Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.

---

## ✅ Vérification de l'e-mail {: #verification }

Avec l'option **Exiger la vérification de l'e-mail** activée, un nouveau compte ne peut pas se connecter tant que son propriétaire n'a pas confirmé l'adresse au moyen d'un lien que LibreFolio envoie au compte par e-mail.

**Où :** l'interrupteur se trouve dans **Paramètres › Administration › Paramètres globaux**, catégorie **Sécurité** ([Paramètres globaux](settings.md)). Il est désactivé par défaut.

**L'inscription :**

```mermaid
flowchart TD
    REG["Inscription,<br>avec une invitation aussi"] --> SW{"Exiger la vérification<br>de l'e-mail activé ?"}
    SW -->|"non"| ACTIVE["Compte actif"]
    SW -->|"oui"| CAN{"Un e-mail avec<br>un lien peut-il partir ?"}
    CAN -->|"non"| NOREG["Aucun compte créé :<br>L'inscription n'est pas possible pour l'instant…"]
    CAN -->|"oui"| CREATE["Compte créé,<br>en attente"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class NOREG no
    class ACTIVE ok
```

**Puis l'e-mail de vérification :**

```mermaid
---
config:
  layout: elk
---
flowchart TD
    CREATE["Compte créé, en attente"] --> LIM{"Compteur par adresse ou<br>limite horaire de l'instance pleins ?"}
    LIM -->|"oui"| HELD["Page : Réessayez dans<br>environ N minutes"]
    LIM -->|"non"| TEXT["Page : Compte créé.<br>Nous vous envoyons…"]
    TEXT --> BOX{"Après la réponse :<br>boîte aux lettres 3 par heure, erreur SMTP,<br>e-mail en panne ?"}
    BOX -->|"retenu"| LOG["Uniquement dans le journal :<br>non envoyé"]
    BOX -->|"redémarrage"| NOLINE["Aucun e-mail,<br>aucune ligne"]
    BOX -->|"part"| MAIL["E-mail avec le lien :<br>24 heures, une fois"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class MAIL ok
```

**Enfin le clic sur le lien :**

```mermaid
flowchart TD
    MAIL["Lien dans l'e-mail"] --> OPEN["Page avec le bouton<br>Confirmer mon adresse e-mail"]
    OPEN -->|"seulement ouverte, pas de clic"| NOTHING["Rien :<br>le lien reste valide"]
    OPEN -->|"clic"| DONE["Compte actif : page<br>de connexion, avec une confirmation"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class DONE ok
```

**Qui attend :** tout compte créé depuis la page d'inscription tant que l'interrupteur est activé, ceux ouverts avec une invitation inclus.

Ils n'attendent jamais :

- le premier compte d'une nouvelle instance, son administrateur ;
- l'administrateur que LibreFolio crée à partir de `LIBREFOLIO_ADMIN_EMAIL`, activé par son lien de configuration ;
- les comptes créés avec `user create` en [ligne de commande](cli_tools.md) ;
- les comptes qui existent déjà.

**Les textes de la page de connexion** juste après l'inscription :

| Cas | Texte |
| --- | --- |
| L'e-mail peut partir | *Compte créé. Nous vous envoyons un e-mail avec un lien pour l'activer : ouvrez-le dans les 24 heures, puis connectez-vous. Pas d'e-mail après quelques minutes ? Vérifiez le dossier de spam, puis connectez-vous avec votre nom d'utilisateur et votre mot de passe : un nouveau lien vous sera proposé.* |
| L'adresse client a déjà eu les e-mails de `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` inscriptions (20 par défaut) dans la dernière heure, ou la limite horaire de l'instance est épuisée | *Compte créé. E-mail d'activation bloqué après trop de tentatives : réessayez dans environ N minutes en saisissant votre nom d'utilisateur et votre mot de passe sur la page de connexion pour en recevoir un nouveau.* |

- N est exact : le temps jusqu'à ce que les deux compteurs admettent un nouvel e-mail ([Limites sur les e-mails d'activation et de réinitialisation de mot de passe](#activation-limits)).
- Derrière un proxy inverse auquel LibreFolio ne fait pas confiance, sur une adresse locale (la configuration Docker habituelle), rien n'est compté par adresse, donc le second texte ne s'affiche jamais ([Mots de passe oubliés](#forgot-password)).
- *Nous vous envoyons un e-mail* signifie que l'e-mail est en file d'attente, pas qu'il a été livré : il part après la réponse, et il peut encore ne pas partir ([Limites des e-mails de vérification](#verification-limits)).

**L'e-mail**, *Confirmez votre adresse e-mail*, est dans la **langue par défaut** de l'instance : un nouveau compte n'a pas encore de langue propre.
Son lien commence par `LIBREFOLIO_PUBLIC_URL` ([E-mails avec un lien](#public-url)).

!!! info "🔍 Pourquoi un clic est nécessaire"

    Les filtres de courrier qui analysent les liens, comme Microsoft Defender Safe Links, ouvrent les liens d'un message dans un
    navigateur qui exécute des scripts : si l'ouverture suffisait, le filtre activerait le compte à la place de son propriétaire.
    Une telle ouverture ne consomme rien ; le lien reste valide pour son propriétaire.
    Quelqu'un qui ouvre un lien sans s'être inscrit n'a qu'à fermer la page.

**Tant que l'adresse n'est pas confirmée**, le compte ne peut pas se connecter, mais il peut demander un nouveau lien :

```mermaid
flowchart TD
    LOGIN["Connexion avec nom d'utilisateur<br>et mot de passe"] --> PW{"Mot de passe ?"}
    PW -->|"erroné"| REF["Le refus de connexion habituel :<br>personne n'en apprend davantage"]
    PW -->|"correct"| MSG["Adresse pas encore vérifiée :<br>Renvoyer le lien est proposé"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class REF no
```

**Renvoyer le lien**, les premiers contrôles :

```mermaid
---
config:
  layout: elk
---
flowchart TD
    RS["Renvoyer le lien :<br>nom d'utilisateur et mot de passe"] --> L1{"Compteur par adresse<br>plein ?"}
    L1 -->|"oui"| W["Refusé : la page indique<br>dans combien de minutes réessayer"]
    L1 -->|"non"| L2{"Limite de mots de passe<br>erronés atteinte ?"}
    L2 -->|"oui"| W
    L2 -->|"non"| PW2{"Bon mot de passe ?"}
    PW2 -->|"non"| REF["Le refus de connexion<br>habituel"]
    PW2 -->|"oui"| GO["Contrôles sur le compte<br>(diagramme ci-dessous)"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class W,REF no
```

**Avec le bon mot de passe**, les contrôles sur le compte :

```mermaid
---
config:
  layout: elk
---
flowchart TD
    GO["Bon mot de passe"] --> L3{"Par compte : 1 toutes les 5 minutes<br>et 3 par heure dépassés ?"}
    L3 -->|"non"| L4{"Boîte aux lettres : 3 par heure<br>dépassés ?"}
    L4 -->|"non"| L5{"Limite horaire de<br>l'instance épuisée ?"}
    L3 -->|"oui"| W["Refusé : la page indique<br>dans combien de minutes réessayer"]
    L4 -->|"oui"| W
    L5 -->|"oui"| W
    L5 -->|"non"| L6{"Lien expiré et<br>aucune place libre ?"}
    L6 -->|"oui"| ASK["Le propriétaire est invité<br>à s'adresser à vous"]
    L6 -->|"non"| NEW["Nouveau lien : les précédents<br>cessent de fonctionner"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class W,ASK no
    class NEW ok
```

Ce que la personne voit, étape par étape : *Si LibreFolio vous demande de confirmer votre e-mail* dans [Premiers pas](../user/getting-started.md).

### 🔀 L'activer et le désactiver {: #verification-switch }

```mermaid
---
config:
  layout: elk
---
flowchart TD
    OFF["Désactivé"] -->|"activer : uniquement si un e-mail<br>avec un lien peut partir"| ON["Activé"]
    ON -->|"désactiver : fonctionne toujours"| OFF
    ON -->|"l'e-mail cesse de fonctionner"| BROKEN["Activé, aucun e-mail ne part :<br>personne ne peut s'inscrire"]
    BROKEN -->|"réparer l'e-mail"| ON
    BROKEN -->|"désactiver"| OFF
```

« Un e-mail avec un lien peut partir » = e-mail **Prêt** ([Paramètres › Administration › E-mail](email.md#email-tab)) et un `LIBREFOLIO_PUBLIC_URL` utilisable ([E-mails avec un lien](#public-url)).

| Étape | Ce que dit LibreFolio |
| --- | --- |
| Activer, mais aucun e-mail avec un lien ne peut partir | L'interrupteur est grisé, avec l'indication : *Nécessite qu'un e-mail avec un lien puisse partir : configurez d'abord SMTP et LIBREFOLIO_PUBLIC_URL (Paramètres › Administration › E-mail).* |
| Cela change entre l'ouverture de l'onglet et l'enregistrement | L'enregistrement est refusé et rien n'en est stocké : *La vérification de l'e-mail nécessite qu'un e-mail avec un lien puisse partir, et aucun ne le peut maintenant : vérifiez Paramètres › Administration › E-mail.* |
| Activé : enregistrement des autres paramètres | Fonctionne toujours, même lorsque l'e-mail a cessé de fonctionner depuis. |
| Désactiver | Les comptes déjà en attente continuent d'attendre : leurs liens fonctionnent toujours, et **Renvoyer le lien** aussi. Pour en laisser entrer un immédiatement, activez-le ([Comptes en attente](#verification-waiting)). |
| L'e-mail cesse de fonctionner alors qu'il est activé (le serveur ou une variable casse) | Personne ne peut plus s'inscrire, pas même avec une invitation, qui reste valide ; aucun compte n'est créé. La page d'inscription indique : *L'inscription n'est pas possible pour l'instant : cette instance ne peut pas envoyer l'e-mail de vérification. Réessayez plus tard, ou demandez à son administrateur.* Seul le premier compte d'une nouvelle instance est laissé passer. **Renvoyer le lien** échoue de la même façon. Réparez l'e-mail ([Quand il ne fonctionne pas](email_troubleshooting.md#troubleshooting)) ou désactivez l'interrupteur. |

### ⏳ Comptes en attente {: #verification-waiting }

**Vers Actif :**

```mermaid
flowchart TD
    W["En attente, lien valide<br>(place prise)"] -->|"clic sur Confirmer"| A["Actif"]
    W -->|"Réactiver, ou activation par l'utilisateur"| A
    W -->|"24 heures : le lien expire"| E["En attente, lien expiré<br>(place libre)"]
    E -->|"Renvoyer le lien"| W
    E -->|"Réactiver, ou activation par l'utilisateur"| A
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class A ok
```

**Pour l'écarter :**

```mermaid
flowchart TD
    W["En attente, lien valide<br>(place prise)"] -->|"Supprimer"| D["Supprimé"]
    E["En attente, lien expiré<br>(place libre)"] -->|"Supprimer"| D
    W -->|"désactivation par l'utilisateur, ou<br>PATCH is_active false"| X["Désactivé :<br>liens coupés, place libre"]
    E -->|"désactivation par l'utilisateur, ou<br>PATCH is_active false"| X
```

**Où :** dans **Paramètres › Administration › Utilisateurs**, un compte en attente affiche le badge **En attente de vérification**, et non **Désactivé**, même une fois son lien expiré.
Survolez le badge, ou ouvrez la ligne, pour obtenir l'indication : le propriétaire n'a pas encore ouvert le lien, la connexion en propose un nouveau, et **Réactiver** laisse entrer le compte immédiatement.

| Étape | Faits que le diagramme ne dit pas |
| --- | --- |
| La place de la limite d'utilisateurs (`LIBREFOLIO_MAX_USERS`) | Prise comme par une invitation ouverte. La place se libère lorsque le dernier lien envoyé expire, 24 heures plus tard ; sur une instance pleine, **Renvoyer le lien** dit au propriétaire de s'adresser à vous. |
| **Réactiver** ([Comptes en attente de leur e-mail](users/waiting.md#waiting)), ou `user activate` en [ligne de commande](cli_tools.md) | Laisse entrer le compte sans l'e-mail : il peut se connecter immédiatement, et les liens déjà envoyés cessent de fonctionner. Tant que le lien est valide, la place est déjà comptée, donc **Réactiver** fonctionne même sur une instance pleine et `user activate` n'affiche aucun avertissement de limite. Une fois le lien expiré, une place libre est nécessaire, comme pour tout compte désactivé. |
| **Supprimer** ([Supprimer un compte](users/delete.md#delete)) | Pour l'écarter. L'onglet Utilisateurs n'offre lui-même pas de **Désactiver** pour un compte qui n'est pas actif : là, **Supprimer** est la façon de faire. |
| `user deactivate` en ligne de commande, ou l'API administrateur avec `is_active: false` | Pour l'écarter. Désactivé, il cesse d'attendre : ses liens cessent de fonctionner, sa place est libre, sa ligne affiche **Désactivé** à partir de là, et la connexion indique au propriétaire que le compte est désactivé. |

Le point de terminaison de l'API administrateur :

```text
PATCH /api/v1/users/{id}
```

### 📏 Limites des e-mails de vérification {: #verification-limits }

Les contrôles de **Renvoyer le lien** figurent dans le diagramme de [Vérification de l'e-mail](#verification) ; voici les chiffres, et ce que voit celui qui les passe.

| Limite | Au-delà |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` e-mails par heure (20 par défaut) depuis la même adresse, en comptant les e-mails qui partent : les inscriptions, **Renvoyer le lien** avec le bon mot de passe et **Mot de passe oublié ?** pour un compte qui existe. Une adresse IPv6 compte par son /64. | Les nouveaux comptes suivants sont quand même créés et attendent, mais leurs e-mails ne partent pas : la page de connexion l'indique juste après l'inscription, avec le temps d'attente ; les propriétaires redemandent le lien depuis la page de connexion une fois ce temps écoulé. **Renvoyer le lien** est refusé pendant le même temps. |
| La limite de connexion elle-même sur les mots de passe erronés, partagée avec la page de connexion : 10 toutes les 15 minutes pour le même nom d'utilisateur ou la même adresse e-mail, 50 depuis la même adresse ([Connexions échouées](configuration_accounts.md#login-limit)) | Refusé avant que le mot de passe ne soit vérifié : la page indique dans combien de minutes réessayer. Le bon mot de passe efface les échecs de ce qui a été saisi. |
| 1 e-mail toutes les 5 minutes, et 3 par heure, pour le même compte, l'e-mail de l'inscription inclus | Refusé : la page indique dans combien de minutes réessayer. |
| 3 e-mails par heure vers la même boîte aux lettres, quel que soit le compte concerné et quelle que soit l'écriture de son adresse ([Mots de passe oubliés](#forgot-password)) : l'e-mail d'une inscription comme les liens renvoyés, et seuls les e-mails effectivement partis comptent | **Renvoyer le lien** est refusé : la page indique dans combien de minutes réessayer. Après une inscription, le compte est créé et attend, mais aucun e-mail ne part, et rien ne le dit au propriétaire : la page affiche son texte habituel, qui indique déjà quoi faire (vérifier le dossier de spam, puis se connecter pour obtenir un nouveau lien). |
| La limite horaire de l'instance, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Refusé jusqu'à ce qu'un nouvel e-mail puisse être envoyé. Une inscription faite lorsqu'elle est épuisée est retenue comme une inscription au-delà de la limite de son adresse. |
| Une place libre, une fois le lien du compte expiré | Refusé : le propriétaire est invité à s'adresser à vous. |

**Ce qui reste invisible** après une inscription. Aucun de ces éléments n'atteint la page :

- la limite de boîte aux lettres de 3 e-mails de vérification par heure ;
- la limite horaire de l'instance, lorsqu'elle n'est épuisée qu'après la réponse (épuisée avant, la page l'indique : l'e-mail est retenu) ;
- une erreur SMTP ;
- l'e-mail ou `LIBREFOLIO_PUBLIC_URL` qui a cessé de fonctionner entre-temps ;
- un redémarrage.

Seul le journal l'indique ([Ce que dit le journal](email_troubleshooting.md#logs)) :

```text
Verification email: not sent
Verification email: the request failed
```

Un redémarrage avant que l'e-mail ne parte ne laisse aucune ligne du tout.
Le compte reste en attente avec son e-mail retenu, et **Renvoyer le lien** le récupère : c'est pourquoi le texte de la page indique à la personne quoi faire quand rien n'arrive.

!!! info "🔍 Pourquoi la limite de boîte aux lettres n'est pas vérifiée avant la réponse"

    C'est délibéré. Une inscription qui répondrait différemment lorsque la boîte aux lettres vient de recevoir des e-mails
    indiquerait à quiconque s'inscrit avec l'adresse de quelqu'un d'autre si cette boîte aux lettres les reçoit.

En outre :

- un lien dont l'e-mail n'est pas parti ne compte ni pour le compte ni pour la boîte aux lettres ;
- si le compte cesse d'attendre entre-temps (adresse confirmée, ou un administrateur l'a activé ou désactivé), aucun nouveau lien n'est envoyé ;
- les limites par adresse et par boîte aux lettres sont conservées dans la mémoire de chaque processus serveur (chacun a son propre compteur ; un redémarrage les oublie), et derrière un proxy inverse l'adresse qui compte suit les règles de [Mots de passe oubliés](#forgot-password).

---

## 📬 Changements d'adresse e-mail vérifiés {: #email-change-verified }

Avec l'e-mail fonctionnel **et** un `LIBREFOLIO_PUBLIC_URL` utilisable ([E-mails avec un lien](#public-url)) — exactement la condition que **E-mail** affiche comme « liens prêts » — une nouvelle adresse saisie dans le [Profil](../user/settings/profile.md#email-change-verified) ne change pas le compte. Le changement attend un lien envoyé à la nouvelle adresse, et le compte conserve son adresse et ses sessions jusqu'au clic.

```mermaid
flowchart TD
    A["Nouvelle adresse enregistrée dans le Profil,<br>avec le mot de passe actuel"] --> B{"E-mail et LIBREFOLIO_PUBLIC_URL<br>tous deux utilisables ?"}
    B -->|"non"| C["L'adresse change immédiatement<br>(Changements d'adresse e-mail, ci-dessous)"]
    B -->|"oui"| D["Lien de 24 heures vers la NOUVELLE adresse,<br>avis à l'ancienne"]
    D --> E{"Le lien s'ouvre : la page le vérifie,<br>avant tout clic et sans le consommer"}
    E -->|"plus valide"| X["Indique pourquoi immédiatement,<br>pas de bouton Confirmer"]
    E -->|"pas connecté"| F["Demande de se connecter<br>avec le compte qui a fait la demande"]
    E -->|"un autre compte connecté"| H["Indique que le lien n'est pas celui de ce compte ;<br>son bouton le déconnecte, puis la connexion"]
    F -->|"connecté, de retour sur la page"| E
    H -->|"connecté, de retour sur la page"| E
    E -->|"connecté à ce compte"| R["Le bouton Confirmer"]
    R -->|"clic"| G["L'adresse change, vérifiée ;<br>ce navigateur reste connecté,<br>les autres sessions se terminent"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class G ok
```

| | Le changement qui attend |
| --- | --- |
| **Les deux e-mails** | Une **confirmation** avec le lien vers la nouvelle adresse, et un **avis** « un changement a été demandé » à l'adresse que le compte possède maintenant, envoyé après la réponse. Les deux commencent par un simple « Bonjour, » et ne disent rien de l'autre adresse ; l'avis n'a pas de lien. La confirmation écrit aussi le lien en entier sous son bouton, pour les programmes de courrier qui retirent les liens des boutons. |
| **Le lien** | 24 heures, une fois. Il est remplacé, jamais accumulé : une nouvelle demande, un « Renvoyer » ou une annulation ne laisse valide que le plus récent ; un changement ou une réinitialisation de mot de passe, une désactivation ou une révocation par un administrateur ([Liens de compte](users/account_links.md#account-links)) y mettent fin. |
| **Qui peut confirmer** | Uniquement le compte qui a fait la demande, connecté. Dès que le lien s'ouvre, la page le vérifie sans le consommer : sans cette session, elle demande de se connecter ; avec celle d'un autre compte, elle indique que le lien n'est pas celui de ce compte, jamais de qui il est ; un lien qui n'est plus valide indique pourquoi à quiconque. Seul le clic sur **Confirmer** change quoi que ce soit, donc un programme de courrier qui ouvre les liens de lui-même ne confirme rien. |
| **Une adresse prise** | Non réservée pendant l'attente. Si un autre compte la prend d'abord, le lien cesse de fonctionner, et un « Renvoyer » est refusé. La page le signale à celui-ci au clic sur **Confirmer** : la vérification à l'ouverture ne regarde pas l'adresse. |
| **Limites** | Par compte : 5 e-mails de confirmation par heure, et « Renvoyer » pas dans les 60 secondes suivant le dernier. Par nouvelle boîte aux lettres : 3 par heure, quelle que soit l'écriture de l'adresse ([Mots de passe oubliés](#forgot-password)). Par ancienne boîte aux lettres : 3 avis « un changement a été demandé » par heure, en dehors des avis d'un changement terminé. Et la [limite horaire](email.md) de l'instance. Au-delà d'une limite, la demande est refusée (`429`, avec le délai) et rien n'est écrit. |
| **Quand l'e-mail ne part pas** | Le refus ou le silence du serveur met fin à la demande : le lien est révoqué et rien n'attend (`502`) ; une limite épuisée est un `429`. **Jamais** de fallback vers le changement immédiat : cela sauterait la vérification. Les e-mails qui ne sont pas partis ne comptent pour aucune limite. |
| **Le propriétaire d'une instance gérée** | Inchangé : il ne peut pas changer son adresse depuis le Profil, et le changement de l'hôte est confirmé par un lien qu'il reçoit à la nouvelle adresse, sans session nécessaire ([Changements d'adresse e-mail](#email-change-notice)). |

L'administrateur voit le compte marqué **Changement d'e-mail en attente** dans l'onglet [Utilisateurs](users/index.md), et peut révoquer le lien. Les e-mails d'un changement **terminé** sont envoyés lorsque le clic confirme : voir ci-dessous.

---

## 🔔 Changements d'adresse e-mail {: #email-change-notice }

Lorsque l'adresse e-mail d'un compte a changé, dans le [Profil](../user/settings/profile.md), LibreFolio écrit deux courts e-mails, dans la langue du compte : un **avis** à l'adresse que le compte avait **avant**, et une **confirmation** à la **nouvelle** adresse, qui est désormais celle du compte. Lorsque le changement a attendu une [confirmation](#email-change-verified), ces deux e-mails partent une fois le clic effectué.

```mermaid
---
config:
  layout: elk
---
flowchart TD
    CH["Changement d'adresse e-mail<br>dans le Profil"] --> OK["Le changement passe :<br>la réponse n'attend jamais l'e-mail"]
    OK --> CASE{"Seules les majuscules des<br>lettres A à Z ont changé ?"}
    CASE -->|"oui : pas un changement"| SKIP["Aucun avis"]
    CASE -->|"non"| LIM{"3 changements par heure<br>pour le compte dépassés ?"}
    LIM -->|"oui"| SKIP
    LIM -->|"non"| EN{"E-mail activé ?"}
    EN -->|"non"| LOG["Rien : une ligne d'information<br>dans le journal, pas un avertissement"]
    EN -->|"oui"| SEND["Avis à l'ancienne adresse,<br>dans la langue du compte"]
    SEND --> NEW["Confirmation à la nouvelle adresse,<br>dans la langue du compte"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class SEND,NEW ok
```

| | L'avis et la confirmation |
| --- | --- |
| **Destinataires** | L'avis à l'ancienne adresse, puis la confirmation à la nouvelle. Chacun part de son côté : si l'un ne peut pas partir, l'autre part quand même, et ni l'un ni l'autre n'annule le changement. |
| **Ce qu'ils ne disent pas** | L'avis ne montre rien de la nouvelle adresse, pas même le domaine ; la confirmation rien de l'ancienne. Aucun ne mentionne le nom d'utilisateur : les deux commencent par un simple « Bonjour, » ([Notes de sécurité](email_troubleshooting.md#security)). |
| **Ce que dit l'avis** | Que l'adresse a changé. Si le propriétaire n'est pas à l'origine du changement, quelqu'un utilise peut-être son compte : il doit changer le mot de passe immédiatement s'il le peut encore, et vous prévenir. Pas de lien. |
| **Ce que dit la confirmation** | Que cette adresse est désormais celle du compte : il se connecte avec elle et y reçoit ses e-mails. Quiconque n'a pas de compte sur l'instance est informé que quelqu'un a saisi l'adresse par erreur, et est invité à vous prévenir. Pas de lien. |
| **Nom de l'instance** | L'hôte de `LIBREFOLIO_PUBLIC_URL`, avec son port s'il en a un, ou « LibreFolio » lorsque la variable n'est pas définie ou ne peut pas être utilisée : sans lien, l'avis n'en a pas besoin. |
| **Limite horaire** | Compte comme n'importe quel e-mail. |
| **3 par heure par compte et par boîte aux lettres** | 3 changements avec e-mails par heure et par compte, et 3 e-mails par heure et par boîte aux lettres, quelle que soit l'écriture de l'adresse ([Mots de passe oubliés](#forgot-password)). Une boîte aux lettres au-delà de sa limite ne reçoit rien, l'autre adresse reçoit quand même son e-mail. Sans ces limites, un compte pourrait pointer son e-mail vers n'importe quelle adresse et le changer à nouveau, pour faire écrire votre instance là. |
| **Majuscules** | `Anna@example.com` pour `anna@example.com` n'est pas un changement d'adresse : aucun e-mail ne part. Les lettres accentuées comptent comme différentes : `Émile@example.com` pour `émile@example.com` est un changement, avec son avis. |

---

## 🔗 Associés

- 📄 **[E-mail](email.md)** — Où vit la configuration, Les variables, Exemples, …
- 📄 **[E-mail : quand il ne fonctionne pas](email_troubleshooting.md)** — Quand il ne fonctionne pas, Notes de sécurité
