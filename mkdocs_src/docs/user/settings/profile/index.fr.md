# 👤 Profil

L'onglet **Profil** gère votre **identité** dans LibreFolio : qui vous êtes et comment vous vous connectez.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile"
         alt="L'onglet Profil, verrouillé : les icônes crayon et livre en haut à droite, l'avatar, les champs Nom d'utilisateur et E-mail, la date de création du compte, et le bloc Sécurité avec les boutons Changer le mot de passe et Supprimer le compte">
</div>

Les choix d'affichage (langue, devise, thème) se trouvent dans les **[Préférences](../preferences.md)** ; les options
propres à l'instance dans les **[Paramètres › Administration › Paramètres globaux](../../../admin/settings/index.md)**.

---

## 🔒 Verrouillage de l'édition

L'onglet s'ouvre **verrouillé**, pour que rien ne change par accident.

1. Cliquez sur le **bouton crayon** ✏️ dans l'en-tête : les champs deviennent modifiables.
2. Modifiez un champ : il affiche ses propres boutons **enregistrer** et **annuler**. L'en-tête propose **tout enregistrer** et **tout annuler**.

Si vous verrouillez à nouveau l'onglet alors que des modifications ne sont pas enregistrées, une boîte de dialogue vous demande si vous souhaitez les abandonner.

---

## 🖼️ Avatar

1. Déverrouillez l'onglet, survolez votre avatar et cliquez sur l'icône appareil photo 📷.
2. Choisissez une image dans la [bibliothèque de fichiers](../../files/index.md), une image partagée ou l'une des vôtres, ou téléversez-en une nouvelle. Un téléversement passe par l'**[outil de recadrage d'image](../../misc/image-crop.md)**, avec un recadrage carré et un aperçu rond.

L'avatar est enregistré immédiatement et s'affiche partout où votre identité apparaît : la barre latérale, le partage
avec les courtiers, les listes de collaborateurs. Les administrateurs le voient également dans **[Paramètres › Administration › Utilisateurs](../../../admin/users/accounts.md#accounts)**.

Comme d'autres utilisateurs le voient, l'image est **partagée** : un téléversement est stocké comme partagé, et une image
personnelle que vous choisissez devient partagée, avec une mention ([Partagée ou personnelle](../../files/index.md#visibility)).

!!! note "Également depuis la page de bienvenue"

    Un nouveau compte peut choisir la même image une seule fois, dans la
    **[configuration d'accueil à la première connexion](../../getting-started/welcome.md#welcome-setup)**, avec le même sélecteur. Sauter cette
    étape laisse vos initiales comme avatar.

---

## ✏️ Nom d'utilisateur, e-mail, Compte Créé

- Le **nom d'utilisateur** et l'**e-mail** se modifient une fois l'onglet déverrouillé. Un nouveau nom d'utilisateur s'applique immédiatement à votre connexion.
- Un nouvel **e-mail** demande votre mot de passe actuel et, lorsque votre instance peut envoyer des e-mails, attend votre
  confirmation depuis la nouvelle adresse : voir [Modifier votre e-mail](email-change.md).
- **Compte Créé** affiche votre date d'inscription, en lecture seule.

Changer uniquement votre nom d'utilisateur ne demande aucun mot de passe et ne déconnecte aucun appareil. Le nouveau nom d'utilisateur ne peut pas contenir `@` :
LibreFolio interprète tout ce qui contient un `@` comme une adresse e-mail lorsque vous vous connectez. L'onglet affiche alors *Le nom d'utilisateur ne peut pas
contenir de @ : pour vous connecter, vous pouvez toujours utiliser votre adresse e-mail.*, et votre nom d'utilisateur actuel est rétabli.

Les espaces, les lettres accentuées et les signes tels que `.`, `_`, `-` ou `+` sont acceptés.

---

## 🔐 Sécurité

- **[📧 Modifier votre e-mail](email-change.md){: #email-change }** — le mot de passe demandé, et
  [✅ Confirmer la nouvelle adresse](email-change.md#email-change-verified){: #email-change-verified } depuis le lien
  que LibreFolio envoie par e-mail
- **[🔑 Changer le mot de passe](password.md){: #change-password }** — toujours disponible, aucun déverrouillage nécessaire
- **[🗑️ Supprimer le compte](delete-account.md){: #delete-account }** — ce qui disparaît avec votre compte, et ce qui reste

---

## 🔗 Voir aussi

- 🎛️ **[Préférences utilisateur](../preferences.md)** — Langue, devise de base et thème
- ⚙️ **[Vue d'ensemble des paramètres](../index.md)** — Résumé des paramètres généraux
- ℹ️ **[À propos](../about/index.md)** — Informations de version, plugins et journal des modifications
- 🛡️ **[Paramètres globaux](../../../admin/settings/index.md)** — Options propres à l'instance (admin)
