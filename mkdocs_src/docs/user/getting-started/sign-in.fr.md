# 🔐 2. Connexion

Après votre inscription, vous revenez à la page de connexion. Connectez-vous avec votre nom d'utilisateur (ou votre e-mail) et votre
mot de passe. Saisissez votre nom d'utilisateur exactement comme vous l'avez choisi, majuscules comprises. Si votre nom d'utilisateur contient
un `@`, connectez-vous plutôt avec votre adresse e-mail.
Si LibreFolio vous a demandé de confirmer votre adresse e-mail, ouvrez d'abord le lien qu'il vous a envoyé par e-mail
: voir [Si LibreFolio vous demande de confirmer votre adresse e-mail](register.md#verify-email).

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="01-login" alt="Page de connexion" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Sous la carte, comme sur chaque page de connexion, une ligne affiche les [mentions légales](../settings/about/index.md#legal-notice)
de votre instance.

!!! note "Trop de tentatives de connexion"

    Après 10 mots de passe erronés en 15 minutes pour le même nom d'utilisateur ou la même adresse e-mail depuis une adresse IP, ou 50 depuis cette adresse IP,
    la page de connexion depuis celle-ci indique *Trop de tentatives de connexion : attendez quelques minutes et réessayez.*
    Jusqu'à la fin de l'attente, même le bon mot de passe est refusé : attendez jusqu'à 15 minutes, puis
    connectez-vous. Votre administrateur peut aussi vous laisser entrer immédiatement en redémarrant LibreFolio.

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
