# 📨 Liens envoyés par un administrateur {: #admin-links }

Un lien d'invitation ou de réinitialisation de mot de passe créé par un administrateur peut être envoyé par e-mail, au lieu d'être copié à la main.

Condition : e-mail **Prêt** et un `LIBREFOLIO_PUBLIC_URL` utilisable ([E-mails avec un lien](public_url.md#public-url)).
Alors les boîtes de dialogue d'invitation et de réinitialisation de mot de passe de [Utilisateurs & invitations](../users/share_link.md#send-by-email) affichent **Envoyer par e-mail** sous le lien.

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
| **La langue de l'instance** | L'e-mail est dans la **langue par défaut** de l'instance ([Paramètres globaux](../settings/index.md)). |
| English, Italiano, Français, Español | Pour quelqu'un qui en lit une autre. |

La langue de l'e-mail est celle de l'e-mail uniquement : elle ne devient pas la langue du compte que crée l'invitation.

Pour définir la **langue par défaut** avant qu'un administrateur ne l'ait enregistrée, **dans le fichier `.env`** (`en`, `it`, `fr` ou `es`) :

```bash
LIBREFOLIO_DEFAULT_LANGUAGE=it
```

Voir [Variables d'environnement](../configuration_accounts/sign_ups.md#accounts).

- **Le lien dans l'e-mail commence par `LIBREFOLIO_PUBLIC_URL`**, quelle que soit l'**Adresse du serveur** affichée dans la boîte de dialogue : seule la partie secrète du lien transite depuis la boîte de dialogue. La boîte de dialogue l'indique au-dessus du bouton.
- Avec un fournisseur de connexion, la page du lien de réinitialisation du mot de passe peut aussi associer l'utilisateur que la personne y a ([Un lien pour revenir](../users/reset_links.md#way-back)).
- Pourquoi un e-mail n'est pas parti : [Erreurs d'envoi](../email_troubleshooting/sending.md#sending-errors).
- Chaque e-mail compte dans la limite horaire.
