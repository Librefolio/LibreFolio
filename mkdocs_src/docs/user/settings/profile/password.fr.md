# 🔑 Changer le mot de passe

Le bouton **Changer le mot de passe** de l'onglet [Profil](index.md) ne demande aucun déverrouillage. Vous vous connectez seulement depuis un fournisseur ? Vous n'avez alors peut-être pas de mot de passe à changer : [Compte SSO](sso.md#email-and-password).

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="password-modal"
         alt="La boîte de dialogue Changer le mot de passe par-dessus l'onglet Profil : les champs Mot de passe actuel, Nouveau mot de passe et Confirmer le nouveau mot de passe, ainsi que les boutons Annuler et Enregistrer">
</div>

1. Saisissez votre **mot de passe actuel**.
2. Saisissez un **nouveau mot de passe** qui respecte toutes les règles de la liste de vérification sous le champ :
   au moins 8 caractères, une lettre majuscule, une lettre minuscule, un chiffre et un caractère spécial. Il doit être
   différent de l'actuel.
3. Saisissez-le à nouveau dans **Confirmer le nouveau mot de passe**, puis cliquez sur **Enregistrer**.

Vous restez connecté ici. Tous les autres appareils connectés à votre compte sont déconnectés, et tout lien de
réinitialisation de mot de passe qui vous a été envoyé avant la modification cesse de fonctionner.

---

## ✅ La liste de vérification {: #checklist }

La liste de vérification s'actualise au fil de votre saisie, et le serveur applique exactement les mêmes règles.

- Les lettres de tout alphabet comptent : `É` est une lettre majuscule, `é` une lettre minuscule.
- Un caractère spécial est tout caractère qui n'est ni une lettre, ni un chiffre, ni un espace, comme `!`, `_` ou `€`.
- Si le serveur refuse toujours le nouveau mot de passe, la boîte de dialogue affiche *Le mot de passe ne répond pas aux
  exigences de sécurité*, et la liste de vérification indique quelles règles ne sont pas respectées.

---

## ⏳ Trop de mots de passe incorrects {: #too-many }

Les saisies incorrectes du mot de passe actuel et les tentatives de connexion échouées avec votre nom d'utilisateur
depuis la même adresse sont comptabilisées ensemble, comme pour [l'e-mail](email-change.md#type-password). Après
10 échecs en 15 minutes, la modification et la connexion avec votre nom d'utilisateur depuis cette adresse sont
toutes deux refusées pendant 15 minutes au maximum, même avec le bon mot de passe.

La boîte de dialogue affiche alors *Trop de mots de passe erronés : patientez quelques minutes et réessayez.* Elle
conserve ce que vous avez saisi dans ses trois champs : réessayez une fois l'attente terminée.

---

## 🔗 Voir aussi

- 📧 **[Modifier votre adresse e-mail](email-change.md)** — L'adresse vers laquelle est envoyé un lien de réinitialisation de mot de passe
- 📧 **[Si vous avez oublié votre mot de passe](../../getting-started/sign-in.md#forgot-password)** — Réinitialisez-le depuis la page de connexion
