# 📝 1. Créez votre compte

Ouvrez l'adresse de votre instance LibreFolio (par exemple `http://localhost:6040`) : la page de connexion s'affiche. Cliquez sur
**S'inscrire ici** pour créer un compte.

Si la page de connexion n'affiche pas **S'inscrire ici**, votre administrateur n'autorise l'accès qu'avec un
lien d'invitation, ou a fermé les inscriptions : demandez-lui une invitation ou un compte. Si vous avez une
invitation, suivez [Si vous avez reçu un lien d'invitation](#invitation-link).

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="02-register-empty" alt="Formulaire d'inscription" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Remplissez vos informations :

- 👤 **Nom d'utilisateur** — unique, de 3 à 50 caractères, sans `@` : vous vous connectez avec celui-ci. Les espaces, les lettres accentuées
  et les signes tels que `.`, `_`, `-` ou `+` sont acceptés. Lorsque vous vous connectez, LibreFolio interprète
  tout ce qui contient un `@` comme une adresse e-mail ; c'est pourquoi le formulaire refuse un nom d'utilisateur contenant un `@` : *Le nom d'utilisateur ne peut pas contenir @ :
  pour vous connecter, vous pouvez toujours utiliser votre adresse e-mail.*
- 📧 **E-mail** — une adresse valide ; elle sert aussi à la connexion.
- 🔑 **Mot de passe** et **Confirmer le mot de passe** — l'indicateur de robustesse vous indique quand le mot de passe est
  suffisamment fort.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="03-register-filled" alt="Inscription avec indicateur de robustesse du mot de passe" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

!!! info "Premier utilisateur = administrateur"

    Le tout premier compte inscrit devient **administrateur** : il gère les **[paramètres globaux](../../admin/settings/index.md)** de l'instance
    et toutes les fonctionnalités d'administration.

---

## ✉️ Si vous avez reçu un lien d'invitation {: #invitation-link }

Un administrateur peut vous inviter avec un lien qui vous est propre, par message ou par e-mail : l'e-mail s'intitule
*Vous êtes invité à LibreFolio*, et son bouton **Créer votre compte** ouvre le lien.

1. Ouvrez le lien. LibreFolio le vérifie, puis affiche le formulaire d'inscription avec une note indiquant que vous avez
   été invité ; une seconde note vous précise si l'invitation fait de vous un administrateur.
2. Si l'administrateur a indiqué votre adresse e-mail sur l'invitation, elle est déjà remplie : vous
   pouvez la modifier.
3. Choisissez votre nom d'utilisateur et votre mot de passe, puis cliquez sur **S'inscrire**.
4. Vous revenez à la page de connexion, avec une confirmation : connectez-vous avec votre nouveau compte.

- ⏱️ Un lien d'invitation fonctionne une seule fois, pendant 7 jours. Si la page indique que le lien a expiré, a déjà
  été utilisé, a été retiré ou n'est pas valide, demandez-en un nouveau à votre administrateur.
- 📬 Si l'instance vous demande de confirmer votre adresse e-mail, ouvrez le lien qu'elle vous envoie par e-mail avant de vous
  connecter : voir [Si LibreFolio vous demande de confirmer votre adresse e-mail](#verify-email).
- 🔒 Dès que la page s'ouvre, la barre d'adresse perd la partie secrète du lien : conservez le message
  reçu au cas où vous auriez besoin de rouvrir le lien. Si la page indique que le lien est incomplet,
  rouvrez-le depuis ce message.
- 🚪 Si la page indique que l'inscription est désactivée, l'administrateur a fermé les inscriptions pour le moment :
  demandez-lui.

---

## 📬 Si LibreFolio vous demande de confirmer votre adresse e-mail {: #verify-email }

Certaines instances demandent à chaque nouveau compte de confirmer son adresse e-mail avant la première connexion. Dans ce cas,
après **S'inscrire** :

1. La page de connexion indique : *Compte créé. Nous vous envoyons un e-mail contenant un lien pour l'activer :
   ouvrez-le dans les 24 heures, puis connectez-vous. Pas d'e-mail après quelques minutes ? Vérifiez le dossier des spams, puis
   connectez-vous avec votre nom d'utilisateur et votre mot de passe : un nouveau lien vous sera proposé.* Vous ne pouvez pas encore vous connecter.
2. Ouvrez l'e-mail *Confirmez votre adresse e-mail* et cliquez sur **Confirmer mon adresse e-mail**. Si le
   bouton ne fonctionne pas, copiez dans votre navigateur l'adresse écrite en dessous.
3. Le bouton ouvre une page LibreFolio qui vous demande de confirmer. Cliquez sur **Confirmer mon adresse e-mail**
   à cet endroit : LibreFolio confirme alors votre adresse et vous ramène à la page de connexion, avec une
   confirmation : connectez-vous avec votre nom d'utilisateur et votre mot de passe.

- 🖱️ Pourquoi un clic de plus ? Certains services de messagerie ouvrent eux-mêmes les liens d'un message pour les vérifier
  : le clic permet de s'assurer que c'est bien vous qui confirmez.
- 🙋 Si vous ne vous êtes pas inscrit sur cette instance, fermez simplement la page : rien ne se passe.
- ⏱️ Le lien fonctionne une seule fois, pendant 24 heures.
- 📭 Pas d'e-mail ? Regardez dans le dossier des spams. Ensuite, sur la page de connexion, connectez-vous avec votre nom d'utilisateur et
  votre mot de passe : LibreFolio indique que votre adresse n'est pas encore vérifiée et propose **Renvoyer le lien**
  en dessous. Un nouveau lien remplace les précédents. Si vous demandez trop souvent, ou après trop de mots de passe erronés,
  la page vous indique dans combien de minutes vous pourrez redemander.
- 🚦 Si la page de connexion indique plutôt que l'e-mail d'activation n'a pas pu être envoyé pour le moment, parce qu'il y a
  eu trop d'inscriptions depuis votre réseau au cours de la dernière heure (ou que l'instance a envoyé trop d'e-mails),
  aucun e-mail n'est en route. Votre compte est tout de même créé : attendez le nombre de minutes indiqué par la page,
  puis connectez-vous avec votre nom d'utilisateur et votre mot de passe, et **Renvoyer le lien** vous sera proposé.
- ⌛ Si la page indique que le lien a expiré, connectez-vous de la même manière : un nouveau lien vous sera proposé.
  Si, entre-temps, l'instance n'a plus de place disponible, demandez à votre administrateur.
- ✅ Si la page indique que le lien a déjà été utilisé, votre compte est probablement déjà actif :
  connectez-vous.
- 🔒 Comme pour une invitation, la barre d'adresse perd la partie secrète du lien dès que la page
  s'ouvre : conservez l'e-mail jusqu'à ce que votre compte soit actif.
