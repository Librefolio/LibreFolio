# 🌐 E-mails avec un lien {: #public-url }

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

C'est la même variable que la ligne de commande place devant les liens qu'elle affiche : [Comptes et inscriptions](../configuration_accounts/sign_ups.md#accounts).

**La branche « non »** du diagramme (variable manquante, ou adresse qui enfreint ces règles), outre le refus `EMAIL_LINKS_UNAVAILABLE` :

- l'e-mail de test fonctionne toujours ;
- **Exiger la vérification de l'e-mail** ne peut pas être activé ([Vérification de l'e-mail](verification.md#verification)) ;
- les liens que vous copiez, depuis la [ligne de commande](../cli_tools/index.md) par exemple, restent tels quels.

**Durée de validité des liens**, indiquée dans l'e-mail :

| Lien | Valable pendant |
| --- | --- |
| Nouvelle invitation | 7 jours |
| Réinitialisation de mot de passe | 30 minutes |
| Vérification | 24 heures |
| Configuration de l'administrateur initial | 72 heures |

**La partie secrète** du lien vient après `#` : les navigateurs ne l'envoient jamais au serveur, elle reste donc hors des journaux du serveur et du proxy.

**Pour le vérifier :**

- Avec l'e-mail **Prêt**, Paramètres › Administration › E-mail affiche un avis lorsque `LIBREFOLIO_PUBLIC_URL` n'est pas défini ou ne peut pas être utilisé, et le journal de démarrage contient une ligne ([Ce que dit le journal](../email_troubleshooting/logs.md#logs)).
- Une fois qu'il peut être utilisé, l'onglet affiche l'adresse et vérifie, depuis votre navigateur, que cette instance y répond : [L'adresse dans les liens envoyés par e-mail](../email/email_tab.md#links-check).
- Depuis n'importe où, `/api/v1/system/instance` affiche `"links": true` lorsque l'e-mail et l'adresse sont tous deux corrects.
