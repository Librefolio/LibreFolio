# 📏 Limites des e-mails de vérification {: #verification-limits }

Les contrôles de **Renvoyer le lien** figurent dans le diagramme de [Vérification de l'e-mail](verification.md#verification) ; voici les chiffres, et ce que voit celui qui les passe.

| Limite | Au-delà |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` e-mails par heure (20 par défaut) depuis la même adresse, en comptant les e-mails qui partent : les inscriptions, **Renvoyer le lien** avec le bon mot de passe et **Mot de passe oublié ?** pour un compte qui existe. Une adresse IPv6 compte par son /64. | Les nouveaux comptes suivants sont quand même créés et attendent, mais leurs e-mails ne partent pas : la page de connexion l'indique juste après l'inscription, avec le temps d'attente ; les propriétaires redemandent le lien depuis la page de connexion une fois ce temps écoulé. **Renvoyer le lien** est refusé pendant le même temps. |
| La limite de connexion elle-même sur les mots de passe erronés, partagée avec la page de connexion : 10 toutes les 15 minutes pour le même nom d'utilisateur ou la même adresse e-mail, 50 depuis la même adresse ([Connexions échouées](../configuration_accounts/login_limit.md#login-limit)) | Refusé avant que le mot de passe ne soit vérifié : la page indique dans combien de minutes réessayer. Le bon mot de passe efface les échecs de ce qui a été saisi. |
| 1 e-mail toutes les 5 minutes, et 3 par heure, pour le même compte, l'e-mail de l'inscription inclus | Refusé : la page indique dans combien de minutes réessayer. |
| 3 e-mails par heure vers la même boîte aux lettres, quel que soit le compte concerné et quelle que soit l'écriture de son adresse ([Mots de passe oubliés](forgot_password.md#forgot-password)) : l'e-mail d'une inscription comme les liens renvoyés, et seuls les e-mails effectivement partis comptent | **Renvoyer le lien** est refusé : la page indique dans combien de minutes réessayer. Après une inscription, le compte est créé et attend, mais aucun e-mail ne part, et rien ne le dit au propriétaire : la page affiche son texte habituel, qui indique déjà quoi faire (vérifier le dossier de spam, puis se connecter pour obtenir un nouveau lien). |
| La limite horaire de l'instance, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Refusé jusqu'à ce qu'un nouvel e-mail puisse être envoyé. Une inscription faite lorsqu'elle est épuisée est retenue comme une inscription au-delà de la limite de son adresse. |
| Une place libre, une fois le lien du compte expiré | Refusé : le propriétaire est invité à s'adresser à vous. |

**Ce qui reste invisible** après une inscription. Aucun de ces éléments n'atteint la page :

- la limite de boîte aux lettres de 3 e-mails de vérification par heure ;
- la limite horaire de l'instance, lorsqu'elle n'est épuisée qu'après la réponse (épuisée avant, la page l'indique : l'e-mail est retenu) ;
- une erreur SMTP ;
- l'e-mail ou `LIBREFOLIO_PUBLIC_URL` qui a cessé de fonctionner entre-temps ;
- un redémarrage.

Seul le journal l'indique ([Ce que dit le journal](../email_troubleshooting/logs.md#logs)) :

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
- les limites par adresse et par boîte aux lettres sont conservées dans la mémoire de chaque processus serveur (chacun a son propre compteur ; un redémarrage les oublie), et derrière un proxy inverse l'adresse qui compte suit les règles de [Mots de passe oubliés](forgot_password.md#forgot-password).
