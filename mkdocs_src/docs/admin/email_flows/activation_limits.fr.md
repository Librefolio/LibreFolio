# 🚦 Limites sur les e-mails d'activation et de réinitialisation de mot de passe {: #activation-limits }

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
| La limite de connexion sur les **mots de passe erronés** ([Connexions échouées](../configuration_accounts/login_limit.md#login-limit)) | **Renvoyer le lien**, qui la partage avec la page de connexion. |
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
