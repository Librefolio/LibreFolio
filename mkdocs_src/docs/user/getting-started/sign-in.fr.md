# 🔐 2. Connexion

Après votre inscription, vous revenez à la page de connexion.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="01-login"
         alt="La carte de connexion : le champ Nom d'utilisateur ou Email, le champ Mot de passe, Mot de passe oublié ?, le bouton Connexion et le lien S'inscrire ici">
</div>

1. Saisissez votre nom d'utilisateur exactement comme vous l'avez choisi, majuscules comprises, ou votre adresse e-mail.
2. Saisissez votre mot de passe et cliquez sur **Connexion**.

Si LibreFolio vous a demandé de confirmer votre adresse e-mail, ouvrez d'abord le lien qu'il vous a envoyé par e-mail :
voir [Si LibreFolio vous demande de confirmer votre adresse e-mail](register.md#verify-email). Sous la carte, comme sur chaque page
de connexion, une ligne affiche les [mentions légales](../settings/about/index.md#legal-notice) de votre instance.

!!! note "Trop de tentatives de connexion"

    Après 10 mots de passe erronés en 15 minutes pour le même nom d'utilisateur ou la même adresse e-mail depuis une adresse IP, ou 50 depuis cette adresse IP, la page indique *Trop de tentatives de connexion : attendez quelques minutes et réessayez.* Même le bon mot de passe est alors refusé pendant 15 minutes au plus.

    Votre administrateur peut aussi vous laisser entrer immédiatement, en redémarrant LibreFolio.

??? info "Données d'une version antérieure"

    Un compte peut avoir un nom d'utilisateur contenant un `@`, comme `anna@example.com`. Connectez-vous plutôt avec votre adresse e-mail.

---

## 🪪 S'il y a un bouton « Se connecter avec … » {: #provider }

Votre administrateur a relié LibreFolio à un fournisseur de connexion : avec ce bouton, vous entrez avec le compte que vous y avez, sans mot de passe LibreFolio. S'il est seul sur la page, c'est le seul moyen d'entrer.

- ⏳ Vous restez connecté 24 heures au plus, puis vous appuyez de nouveau sur le bouton.
- 🔗 **Vous avez déjà un compte ici ?** Connectez-vous une fois avec votre mot de passe, puis associez-le depuis votre Profil : [Compte SSO](../settings/profile/sso.md#link).
- 🆘 **Il ne vous laisse pas entrer ?** La page dit pourquoi et à qui demander. Si vous n'y avez plus d'utilisateur, ou en avez un nouveau, un administrateur de LibreFolio vous donne un [lien pour revenir](#password-reset-link) : vos données sont toujours là.

---

## 📧 Si vous avez oublié votre mot de passe {: #forgot-password }

Sur la page de connexion, cliquez sur **Mot de passe oublié ?**. Lorsque votre instance peut envoyer des e-mails, la page affiche un
formulaire en haut :

1. Saisissez votre nom d'utilisateur ou votre adresse e-mail, puis cliquez sur **Envoyez-moi un lien de réinitialisation**.
2. La page répond *E-mail envoyé : vérifiez aussi vos spams.*, de la même manière, qu'un compte corresponde ou non : regardez dans votre boîte de réception et dans le
   dossier des spams.
3. Ouvrez l'e-mail *Réinitialisez votre mot de passe LibreFolio* et cliquez sur **Choisir un nouveau mot de passe**. La page
   qui s'ouvre est celle d'un lien envoyé par un administrateur : suivez
   [Si un administrateur vous a envoyé un lien de réinitialisation du mot de passe](#password-reset-link) à partir de l'étape 2.

- ⏱️ Le lien fonctionne une seule fois, pendant 30 minutes.
- 📭 Pas d'e-mail après quelques minutes ? Le compte est peut-être désactivé ou enregistré avec une autre
  adresse, ou les demandes ont été faites trop rapprochées : réessayez plus tard ou demandez à votre administrateur.
- ⏳ Après une demande, le bouton affiche un compte à rebours de 5 minutes avant que vous puissiez redemander : le serveur
  envoie au plus un e-mail toutes les 5 minutes pour le même compte. Recharger la page conserve le compte à rebours.
- 💻 Lorsque votre instance ne peut pas envoyer d'e-mails, la page affiche à la place la commande que votre administrateur
  exécute sur le serveur pour réinitialiser un mot de passe : demandez-lui.

---

## 🔑 Si un administrateur vous a envoyé un lien de réinitialisation du mot de passe {: #password-reset-link }

Votre administrateur peut aussi vous envoyer un lien pour choisir vous-même un nouveau mot de passe, par message ou par
e-mail.

1. Ouvrez le lien : la page affiche le compte auquel il appartient.
2. Saisissez deux fois le nouveau mot de passe : il doit respecter les règles indiquées sous le champ.
3. Cliquez sur **Définir le nouveau mot de passe**. Vous revenez à la page de connexion, avec une confirmation : connectez-vous avec
   le nouveau mot de passe.

- ⏱️ Le lien fonctionne une seule fois, pendant 30 minutes. Si la page indique qu'il a expiré, qu'il a déjà été utilisé ou
  qu'il a été retiré, demandez-en un nouveau : chaque nouveau lien retire ceux envoyés avant lui.
- 🚪 La définition du nouveau mot de passe déconnecte votre compte sur tous les appareils : reconnectez-vous avec le nouveau
  mot de passe sur chacun d'eux.
- 🪪 Si la page s'appelle **Revenir dans LibreFolio**, vous pouvez aussi associer votre utilisateur du fournisseur avec son
  bouton, ou seulement cela : aucun mot de passe n'est alors nécessaire.

---

## 🔗 Voir aussi

- 🔑 **[Changer le mot de passe](../settings/profile/password.md)** — Changez-le depuis votre Profil une fois connecté

<nav class="lf-step-nav" markdown>
[← 1. Créez votre compte](register.md){ .lf-step-nav__prev }
[3. Configuration d'accueil et visite rapide →](welcome.md){ .lf-step-nav__next }
</nav>
