# ✅ Vérification de l'e-mail {: #verification }

Avec l'option **Exiger la vérification de l'e-mail** activée, un nouveau compte ne peut pas se connecter tant que son propriétaire n'a pas confirmé l'adresse au moyen d'un lien que LibreFolio envoie au compte par e-mail.

**Où :** l'interrupteur se trouve dans **Paramètres › Administration › Paramètres globaux**, catégorie **Sécurité** ([Paramètres globaux](../settings/index.md)). Il est désactivé par défaut.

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
- les comptes créés avec `user create` en [ligne de commande](../cli_tools/index.md) ;
- les comptes qui existent déjà.

**Les textes de la page de connexion** juste après l'inscription :

| Cas | Texte |
| --- | --- |
| L'e-mail peut partir | *Compte créé. Nous vous envoyons un e-mail avec un lien pour l'activer : ouvrez-le dans les 24 heures, puis connectez-vous. Pas d'e-mail après quelques minutes ? Vérifiez le dossier de spam, puis connectez-vous avec votre nom d'utilisateur et votre mot de passe : un nouveau lien vous sera proposé.* |
| L'adresse client a déjà eu les e-mails de `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` inscriptions (20 par défaut) dans la dernière heure, ou la limite horaire de l'instance est épuisée | *Compte créé. E-mail d'activation bloqué après trop de tentatives : réessayez dans environ N minutes en saisissant votre nom d'utilisateur et votre mot de passe sur la page de connexion pour en recevoir un nouveau.* |

- N est exact : le temps jusqu'à ce que les deux compteurs admettent un nouvel e-mail ([Limites sur les e-mails d'activation et de réinitialisation de mot de passe](activation_limits.md#activation-limits)).
- Derrière un proxy inverse auquel LibreFolio ne fait pas confiance, sur une adresse locale (la configuration Docker habituelle), rien n'est compté par adresse, donc le second texte ne s'affiche jamais ([Mots de passe oubliés](forgot_password.md#forgot-password)).
- *Nous vous envoyons un e-mail* signifie que l'e-mail est en file d'attente, pas qu'il a été livré : il part après la réponse, et il peut encore ne pas partir ([Limites des e-mails de vérification](verification_limits.md#verification-limits)).

**L'e-mail**, *Confirmez votre adresse e-mail*, est dans la **langue par défaut** de l'instance : un nouveau compte n'a pas encore de langue propre.
Son lien commence par `LIBREFOLIO_PUBLIC_URL` ([E-mails avec un lien](public_url.md#public-url)).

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

Ce que la personne voit, étape par étape : *Si LibreFolio vous demande de confirmer votre e-mail* dans [Premiers pas](../../user/getting-started/index.md).

---

## 🔀 L'activer et le désactiver {: #verification-switch }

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

« Un e-mail avec un lien peut partir » = e-mail **Prêt** ([Paramètres › Administration › E-mail](../email/email_tab.md#email-tab)) et un `LIBREFOLIO_PUBLIC_URL` utilisable ([E-mails avec un lien](public_url.md#public-url)).

| Étape | Ce que dit LibreFolio |
| --- | --- |
| Activer, mais aucun e-mail avec un lien ne peut partir | L'interrupteur est grisé, avec l'indication : *Nécessite qu'un e-mail avec un lien puisse partir : configurez d'abord SMTP et LIBREFOLIO_PUBLIC_URL (Paramètres › Administration › E-mail).* |
| Cela change entre l'ouverture de l'onglet et l'enregistrement | L'enregistrement est refusé et rien n'en est stocké : *La vérification de l'e-mail nécessite qu'un e-mail avec un lien puisse partir, et aucun ne le peut maintenant : vérifiez Paramètres › Administration › E-mail.* |
| Activé : enregistrement des autres paramètres | Fonctionne toujours, même lorsque l'e-mail a cessé de fonctionner depuis. |
| Désactiver | Les comptes déjà en attente continuent d'attendre : leurs liens fonctionnent toujours, et **Renvoyer le lien** aussi. Pour en laisser entrer un immédiatement, activez-le ([Comptes en attente](verification_waiting.md#verification-waiting)). |
| L'e-mail cesse de fonctionner alors qu'il est activé (le serveur ou une variable casse) | Personne ne peut plus s'inscrire, pas même avec une invitation, qui reste valide ; aucun compte n'est créé. Plus bas, sous le tableau. |

Quand l'e-mail cesse de fonctionner alors que l'interrupteur est activé :

- la page d'inscription indique : *L'inscription n'est pas possible pour l'instant : cette instance ne peut pas envoyer l'e-mail de vérification.
  Réessayez plus tard, ou demandez à son administrateur.* Seul le premier compte d'une nouvelle instance est laissé passer ;
- **Renvoyer le lien** échoue de la même façon ;
- réparez l'e-mail ([Quand il ne fonctionne pas](../email_troubleshooting/index.md#troubleshooting)) ou désactivez l'interrupteur.
