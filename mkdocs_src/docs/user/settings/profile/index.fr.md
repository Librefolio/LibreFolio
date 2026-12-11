# 👤 Profil

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile" alt="Profil">
</div>

L'onglet **Profil** gère votre **identité** dans LibreFolio — qui vous êtes et comment vous vous connectez. Les choix d'affichage (langue, devise, thème) se trouvent plutôt dans **[Préférences](../preferences.md)** ; les options propres à l'instance se trouvent dans **[Paramètres › Administration › Paramètres globaux](../../../admin/settings/index.md)**.

---

## 🔒 Verrouillage des modifications

L'onglet s'ouvre **verrouillé** : les champs sont en lecture seule jusqu'à ce que vous cliquiez sur le ✏️ **bouton crayon** dans l'en-tête. Cela évite les modifications accidentelles. Si vous reverrouillez l'onglet alors que des modifications ne sont pas enregistrées, une boîte de dialogue de confirmation vous demande si vous souhaitez les abandonner.

Lorsque l'onglet est déverrouillé, chaque champ modifié affiche ses propres boutons **enregistrer** / **annuler**, et l'en-tête propose **tout enregistrer** et **tout annuler** pour les actions groupées.

---

## 🖼️ Avatar

Survolez votre avatar (une fois l'onglet déverrouillé) et cliquez sur la superposition d'appareil photo 📷 pour ouvrir le sélecteur d'image : choisissez une image existante dans la [bibliothèque de fichiers](../../files/index.md), une image partagée ou l'une des vôtres, ou téléversez-en une nouvelle. Les téléversements passent par l'**[outil de recadrage d'image](../../misc/image-crop.md)** avec le préréglage *avatar* (recadrage carré, aperçu circulaire).

L'avatar est enregistré immédiatement et est utilisé dans toute l'application partout où votre identité apparaît — barre latérale, partage de courtier et listes de collaborateurs. Les administrateurs le voient également dans **[Paramètres › Administration › Utilisateurs](../../../admin/users/accounts.md#accounts)**, à côté de votre nom d'utilisateur.

Étant donné que les autres utilisateurs voient votre avatar, son image est **partagée** : une image que vous téléversez ici est stockée en tant que partagée, et l'une de vos images personnelles devient partagée lorsque vous la choisissez, avec un avis (voir [Partagée ou personnelle](../../files/index.md#visibility)).

!!! note "Définissable aussi depuis la page de bienvenue"

    Les comptes tout nouveaux peuvent choisir la même image une fois, pendant la **[configuration d'accueil
    à la première connexion](../../getting-started/welcome.md#welcome-setup)** — c'est le
    même sélecteur, simplement accessible depuis un autre écran. Si vous sautez cette étape, vos initiales
    servent d'avatar ; vous pouvez toujours ajouter ou modifier une image plus tard depuis ici.

---

## ✏️ Nom d'utilisateur, e-mail, date de création du compte

- Le **nom d'utilisateur** et l'**adresse e-mail** sont modifiables (onglet déverrouillé requis). Un nouveau nom d'utilisateur s'applique immédiatement à vos identifiants de connexion. Une nouvelle adresse e-mail demande également votre mot de passe actuel et, lorsque votre instance peut envoyer des e-mails, attend que vous la confirmiez depuis la nouvelle adresse : voir [Modifier votre adresse e-mail](email-change.md#email-change) ci-dessous.
- La **date de création du compte** est un champ en lecture seule indiquant votre date d'inscription.

Modifier uniquement votre nom d'utilisateur ne demande aucun mot de passe et ne déconnecte aucun appareil. Le nouveau nom d'utilisateur ne peut pas contenir `@`, car lors de la connexion, LibreFolio interprète tout ce qui contient un `@` comme une adresse e-mail : l'onglet indique *Le nom d'utilisateur ne peut pas contenir @ : pour vous connecter, vous pouvez toujours utiliser votre adresse e-mail.*, et votre nom d'utilisateur actuel revient. Les espaces, les lettres accentuées et les signes tels que `.`, `_`, `-` ou `+` sont acceptés.

---

## 🔐 Sécurité

- **[📧 Modifier votre adresse e-mail](email-change.md){: #email-change }** — [✅ Confirmer la nouvelle adresse](email-change.md#email-change-verified){: #email-change-verified }
- **[🔑 Changer le mot de passe](password.md){: #change-password }**
- **[🗑️ Supprimer le compte](delete-account.md){: #delete-account }**

---

## 🔗 Voir aussi

- 🎛️ **[Préférences utilisateur](../preferences.md)** — Langue, devise de base et thème
- ⚙️ **[Vue d'ensemble des paramètres](../index.md)** — Résumé des paramètres généraux
- ℹ️ **[À propos](../about/index.md)** — Informations de version, plugins et journal des modifications
- 🛡️ **[Paramètres globaux](../../../admin/settings/index.md)** — Options propres à l'instance (admin)
