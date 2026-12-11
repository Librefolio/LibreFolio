# 🌐 Partager un lien

Un lien d'invitation ou de réinitialisation du mot de passe, une fois créé, s'affiche dans le même panneau : vous vérifiez d'où il part, puis vous le copiez ou laissez LibreFolio l'envoyer par e-mail.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="users-invite-link" alt="L'adresse du serveur, le lien et ses actions"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🌐 L'adresse du serveur d'un lien {: #server-address }

Les liens d'invitation et de réinitialisation du mot de passe s'affichent dans le même panneau :

- **Adresse du serveur** : le début du lien. Remplie avec `LIBREFOLIO_PUBLIC_URL` lorsque le serveur le définit, sinon avec l'adresse que votre navigateur utilise actuellement. *Modifiez-la si vos utilisateurs accèdent à LibreFolio à une autre adresse* : par exemple vous êtes sur `http://192.168.1.10:6040` chez vous, vos utilisateurs passent par `https://librefolio.example.com`.
- **Lien** : l'adresse du serveur suivie du chemin du lien. **Copier** le place dans le presse-papiers ; si le navigateur refuse, le lien est sélectionné afin que vous puissiez le copier à la main. *Valable jusqu'au …* donne son expiration.

Lorsque vous modifiez l'adresse, une demi-seconde après que vous avez cessé de taper, le navigateur vérifie que **cette** instance répond à cette adresse, et pas n'importe quel serveur : il charge `<address>/api/v1/auth/address-probe.png?nonce=…`. L'adresse saisie elle-même n'est pas vérifiée.

| Message | Signification |
|---|---|
| *Vérification que ce LibreFolio répond à cette adresse…* | La vérification est en cours |
| *Cette instance répond à cette adresse.* | Le lien atteint ce LibreFolio |
| *Quelque chose répond à cette adresse, mais pas cette instance : vérifiez avant de partager.* | Un autre LibreFolio y répond : probablement pas l'adresse que vous vouliez |
| *Cette adresse n'a pas pu être vérifiée depuis ce navigateur : vous pouvez tout de même partager le lien.* | Le navigateur n'a pas chargé l'image ([pourquoi](#probe-unverifiable)) |
| *Saisissez une adresse commençant par http:// ou https://, sans ? ni #.* | Ce n'est pas une adresse : **Copier** reste désactivé jusqu'à ce que vous la corrigiez |

Quel que soit le résultat, sauf une adresse qui n'en est pas une, vous pouvez copier le lien : la vérification n'est qu'un conseil. De retour sur l'adresse saisie, le message disparaît. Fonctionnement : [Sonde d'adresse](../../developer/architecture/security/address-probe.md#address-probe), pour les développeurs.

### ❓ Pourquoi une adresse ne peut pas être vérifiée {: #probe-unverifiable }

- Rien n'y répond : une adresse erronée ou fermée, ou pas de réponse en 8 secondes.
- Une page `https://` vérifie une adresse `http://`, ce que le navigateur bloque.
- Une page sur une adresse publique vérifie une adresse locale, ce que certains navigateurs bloquent ou n'autorisent qu'après avoir demandé votre permission.
- Une instance bloquée ne sert pas l'image, et un LibreFolio plus ancien ne peut pas être vérifié.

!!! tip "🌐 Définissez l'adresse une fois pour toutes"

    **Où :** dans le fichier `.env` de LibreFolio, l'adresse que vos utilisateurs ouvrent :

    ```bash
    LIBREFOLIO_PUBLIC_URL=https://librefolio.example.com
    ```

    Le panneau part de là : [Comptes et inscriptions](../configuration_accounts/sign_ups.md#accounts). La [ligne de commande](command_line/index.md) la place également devant les liens qu'elle affiche.

---

## 📧 Envoyer par e-mail {: #send-by-email }

Condition : e-mail **Prêt** et `LIBREFOLIO_PUBLIC_URL` défini sur une adresse que LibreFolio peut utiliser ([E-mails avec un lien](../email_flows/public_url.md#public-url)). Alors les deux boîtes de dialogue de lien proposent **Envoyer par e-mail** sous le lien. Sans e-mail, le bouton n'est pas là : copiez le lien.

| | Invitation | Lien de réinitialisation du mot de passe |
|---|---|---|
| **Destinataire** | **Envoyer à** part de l'adresse inscrite dans l'invitation ; vous pouvez la modifier. Vide, l'e-mail va à l'adresse de l'invitation ; s'il n'y en a pas, la boîte de dialogue demande une adresse | Aucun champ : il va à l'adresse du compte, et uniquement tant que le compte est actif |
| **Langue** | **Langue de l'e-mail** : la **Langue par défaut** de l'instance, sauf si vous en choisissez une autre | La langue du compte |

- 🌐 **Le lien dans l'e-mail commence par `LIBREFOLIO_PUBLIC_URL`**, quel que soit le contenu de l'**Adresse du serveur** ci-dessus : la boîte de dialogue le précise.
- 📨 **Le résultat** s'affiche dans la boîte de dialogue : *Envoyé à …* avec l'adresse et la langue de l'e-mail, et un rappel que le destinataire doit aussi vérifier le dossier de spam s'il n'arrive pas ; ou la raison pour laquelle l'e-mail n'est pas parti ([Erreurs d'envoi](../email_troubleshooting/sending.md#sending-errors)).

Règles et limites : [Liens envoyés par un administrateur](../email_flows/admin_links.md#admin-links).
