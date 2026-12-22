# ✉️ Changement d'adresse e-mail

## 📬 Changements d'adresse e-mail vérifiés {: #email-change-verified }

Avec l'e-mail fonctionnel **et** un `LIBREFOLIO_PUBLIC_URL` utilisable ([E-mails avec un lien](public_url.md#public-url)) — exactement la condition que **E-mail** affiche comme « liens prêts » — une nouvelle adresse saisie dans le [Profil](../../user/settings/profile/email-change.md#email-change-verified) ne change pas le compte. Le changement attend un lien envoyé à la nouvelle adresse, et le compte conserve son adresse et ses sessions jusqu'au clic.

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

L'administrateur voit le compte marqué **Changement d'e-mail en attente** dans l'onglet [Utilisateurs](../users/index.md), et peut révoquer le lien. Les e-mails d'un changement **terminé** sont envoyés lorsque le clic confirme : voir ci-dessous.

### 📧 Les deux e-mails {: #change-emails }

Une **confirmation** avec le lien vers la nouvelle adresse, et un **avis** « un changement a été demandé » à l'adresse que le compte possède maintenant, envoyé après la réponse. Les deux commencent par un simple « Bonjour, » et ne disent rien de l'autre adresse ; l'avis n'a pas de lien.

La confirmation écrit aussi le lien en entier sous son bouton, pour les programmes de courrier qui retirent les liens des boutons.

### 🔗 Le lien {: #change-link }

24 heures, une fois. Il est remplacé, jamais accumulé : une nouvelle demande, un « Renvoyer » ou une annulation ne laisse valide que le plus récent ; un changement ou une réinitialisation de mot de passe, une désactivation ou une révocation par un administrateur ([Liens de compte](../users/account_links.md#account-links)) y mettent fin.

### 👤 Qui peut confirmer {: #change-who-confirms }

Uniquement le compte qui a fait la demande, connecté. Dès que le lien s'ouvre, la page le vérifie sans le consommer :

- sans cette session, elle demande de se connecter ;
- avec celle d'un autre compte, elle indique que le lien n'est pas celui de ce compte, jamais de qui il est ;
- un lien qui n'est plus valide indique pourquoi à quiconque.

Seul le clic sur **Confirmer** change quoi que ce soit, donc un programme de courrier qui ouvre les liens de lui-même ne confirme rien.

### 🚫 Une adresse prise {: #change-taken-address }

Non réservée pendant l'attente. Si un autre compte la prend d'abord, le lien cesse de fonctionner, et un « Renvoyer » est refusé. La page le signale à celui-ci au clic sur **Confirmer** : la vérification à l'ouverture ne regarde pas l'adresse.

### 🚦 Limites {: #change-limits }

- **Par compte** : 5 e-mails de confirmation par heure, et « Renvoyer » pas dans les 60 secondes suivant le dernier.
- **Par nouvelle boîte aux lettres** : 3 par heure, quelle que soit l'écriture de l'adresse ([Mots de passe oubliés](forgot_password.md#forgot-password)).
- **Par ancienne boîte aux lettres** : 3 avis « un changement a été demandé » par heure, en dehors des avis d'un changement terminé.
- La [limite horaire](../email/index.md) de l'instance.

Au-delà d'une limite, la demande est refusée (`429`, avec le délai) et rien n'est écrit.

### ⚠️ Quand l'e-mail ne part pas {: #change-email-fails }

Le refus ou le silence du serveur met fin à la demande : le lien est révoqué et rien n'attend (`502`) ; une limite épuisée est un `429`. **Jamais** de fallback vers le changement immédiat : cela sauterait la vérification. Les e-mails qui ne sont pas partis ne comptent pour aucune limite.

### 🏢 Le propriétaire d'une instance gérée {: #change-managed-owner }

Inchangé : il ne peut pas changer son adresse depuis le Profil, et le changement de l'hôte est confirmé par un lien qu'il reçoit à la nouvelle adresse, sans session nécessaire ([Changements d'adresse e-mail](#email-change-notice)).

Si l'e-mail contenant ce lien n'est pas parti, ou si le lien a expiré, la personne qui gère le serveur en envoie un nouveau avec [`user owner-link`](../users/command_line/owner_link.md#owner-link). Le lien n'est jamais dans le journal.

---

## 🔔 Changements d'adresse e-mail {: #email-change-notice }

Lorsque l'adresse e-mail d'un compte a changé, dans le [Profil](../../user/settings/profile/index.md), LibreFolio écrit deux courts e-mails, dans la langue du compte : un **avis** à l'adresse que le compte avait **avant**, et une **confirmation** à la **nouvelle** adresse, qui est désormais celle du compte. Lorsque le changement a attendu une [confirmation](#email-change-verified), ces deux e-mails partent une fois le clic effectué.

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
| **Ce qu'ils ne disent pas** | L'avis ne montre rien de la nouvelle adresse, pas même le domaine ; la confirmation rien de l'ancienne. Aucun ne mentionne le nom d'utilisateur : les deux commencent par un simple « Bonjour, » ([Notes de sécurité](../email_troubleshooting/security.md#security)). |
| **Ce que dit l'avis** | Que l'adresse a changé. Si le propriétaire n'est pas à l'origine du changement, quelqu'un utilise peut-être son compte : il doit changer le mot de passe immédiatement s'il le peut encore, et vous prévenir. Pas de lien. |
| **Ce que dit la confirmation** | Que cette adresse est désormais celle du compte : il se connecte avec elle et y reçoit ses e-mails. Quiconque n'a pas de compte sur l'instance est informé que quelqu'un a saisi l'adresse par erreur, et est invité à vous prévenir. Pas de lien. |
| **Nom de l'instance** | L'hôte de `LIBREFOLIO_PUBLIC_URL`, avec son port s'il en a un, ou « LibreFolio » lorsque la variable n'est pas définie ou ne peut pas être utilisée : sans lien, l'avis n'en a pas besoin. |
| **Limite horaire** | Compte comme n'importe quel e-mail. |
| **3 par heure par compte et par boîte aux lettres** | 3 changements avec e-mails par heure et par compte, et 3 e-mails par heure et par boîte aux lettres, quelle que soit l'écriture de l'adresse ([Mots de passe oubliés](forgot_password.md#forgot-password)). Une boîte aux lettres au-delà de sa limite ne reçoit rien, l'autre adresse reçoit quand même son e-mail. Sans ces limites, un compte pourrait pointer son e-mail vers n'importe quelle adresse et le changer à nouveau, pour faire écrire votre instance là. |
| **Majuscules** | `Anna@example.com` pour `anna@example.com` n'est pas un changement d'adresse : aucun e-mail ne part. Les lettres accentuées comptent comme différentes : `Émile@example.com` pour `émile@example.com` est un changement, avec son avis. |
