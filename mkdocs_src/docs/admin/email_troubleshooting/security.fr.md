# 🔒 Notes de sécurité {: #security }

- **`starttls` ne retombe jamais en texte clair.** Un serveur qui ne propose pas le chiffrement ne reçoit ni le mot de passe ni le message : l'e-mail de test échoue avec `TLS_FAILED`.
- **Le certificat est toujours vérifié**, avec `starttls` et avec `tls` : aucune option ne l'ignore.
- **`none` envoie tout en clair** : les messages, les liens et le mot de passe SMTP. Utilisez-le uniquement pour un relais sur votre propre machine ou votre propre réseau.

    Vers tout autre serveur, Paramètres › Administration › Email affiche un avertissement : *Les e-mails, leurs liens et le mot de passe SMTP voyagent non chiffrés vers un serveur hors du réseau local* ; le journal de démarrage en contient un aussi ([Ce que dit le journal](logs.md#logs)).
- **Gardez le mot de passe dans un fichier secret** (`LIBREFOLIO_SMTP_PASSWORD_FILE`) que seul l'utilisateur exécutant LibreFolio peut lire, hors de `.env` et hors du dossier de données. Utilisez un mot de passe d'application, ou un compte réservé à LibreFolio, que vous pouvez révoquer séparément.
- **Les liens proviennent uniquement de `LIBREFOLIO_PUBLIC_URL`**, jamais d'une requête : personne ne peut faire envoyer par LibreFolio à l'un de vos utilisateurs un lien vers un site tiers ([E-mails avec un lien](../email_flows/public_url.md#public-url)).
- **Un lien de vérification ne va qu'à l'adresse propre au compte**, et personne ne le voit, administrateur compris. **Renvoyer le lien** demande le mot de passe du compte, comme la connexion, et un nouveau lien désactive les précédents.
- **Les noms restent sur une seule ligne.** Le nom d'utilisateur, le nom de l'invitant et le nom de l'instance entrent dans un e-mail sur une seule ligne : les caractères de contrôle et les sauts de ligne deviennent des espaces, les contrôles bidirectionnels sont supprimés. Un nom d'utilisateur fabriqué ne peut ni ajouter de lignes à un e-mail ni déguiser son texte.
- **Aucun mot d'un inconnu dans un e-mail.** La réinitialisation de mot de passe, la vérification d'e-mail et les deux e-mails d'un changement d'adresse peuvent être envoyés, par une personne qui n'est pas administratrice, à une adresse de son choix. Ces e-mails commencent par un simple « Bonjour, », sans le nom d'utilisateur.

    L'avis ne montre aucune partie de la nouvelle adresse, et la confirmation envoyée à la nouvelle adresse ne montre aucune partie de l'ancienne : LibreFolio ne résout pas les domaines, donc même la fin d'une adresse est choisie librement.

    Un lien de réinitialisation que vous envoyez par e-mail est rédigé de la même façon ; le nom d'utilisateur apparaît une fois le lien ouvert. Seuls l'e-mail de test et le lien de configuration de l'administrateur initial saluent le destinataire par son nom : c'est vous, ou la personne qui gère le serveur, qui les envoyez.
- **Les mots de passe oubliés ne révèlent à personne quels comptes existent** : la même réponse pour tout le monde, la recherche après la réponse, et des limites par adresse, par nom d'utilisateur ou adresse e-mail, par boîte aux lettres et par compte ([Mots de passe oubliés](../email_flows/forgot_password.md#forgot-password)).
- **Changer l'adresse e-mail d'un compte exige son mot de passe actuel.** Sans lui, un accès momentané à la session de quelqu'un (un cookie de session volé, un ordinateur laissé déverrouillé) suffirait pour mettre sa propre adresse sur le compte puis réinitialiser son mot de passe.

    La réinitialisation par e-mail n'existe qu'avec cette règle. Lorsque l'e-mail fonctionne, l'ancienne adresse reçoit aussi un avis, et la nouvelle une confirmation ([Changements d'adresse e-mail](../email_flows/email_change.md#email-change-notice)).
- **La limite horaire** plafonne ce que l'instance peut envoyer, quoi qu'il arrive : augmentez-la seulement autant que nécessaire.

??? info "🏠 Ce qui est considéré comme votre réseau local — quand l'avertissement apparaît"

    LibreFolio interprète `LIBREFOLIO_SMTP_HOST` tel qu'il est écrit, sans résoudre le nom. Sont considérés comme locaux :

    - `localhost`, ou un nom sans point, comme un service Docker Compose (`smtp-relay`) ou une
      machine de votre réseau local ;
    - un nom se terminant par `.local`, `.lan`, `.home.arpa`, `.internal` ou `.localhost` ;
    - une adresse de bouclage, privée ou link-local, comme `127.0.0.1`, `192.168.1.10` ou
      `fd00::25`, ou une adresse Tailscale (`100.64.0.0/10`, `fd7a:115c:a1e0::/48`).

    Tout autre serveur reçoit l'avertissement, même un serveur de votre réseau connu par un nom complet comme
    `relay.example.com`. Un nom Tailscale comme `relay.tailnet.ts.net` le reçoit aussi, alors que son
    adresse `100.x` ne le reçoit pas.
