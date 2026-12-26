# 📧 Changer votre adresse e-mail {: #email-change }

Votre adresse e-mail est ce qui permet de récupérer votre compte ; c'est pourquoi une nouvelle adresse exige votre mot de passe actuel. Lorsque votre instance peut envoyer des e-mails contenant des liens, le changement attend également que vous le confirmiez depuis la nouvelle adresse.

??? info "Vous vous connectez seulement depuis un fournisseur"

    Sans mot de passe LibreFolio, votre adresse e-mail vient du fournisseur : vous la changez là-bas ([Compte SSO](sso.md#email-and-password)).

---

## 🔑 Saisir la nouvelle adresse et votre mot de passe {: #type-password }

1. Déverrouillez l'onglet [Profil](index.md) et saisissez la nouvelle adresse dans **E-mail**.
2. Un champ **Mot de passe actuel** apparaît en dessous : *Pour changer d'e-mail, saisissez votre mot de passe actuel. Vos autres appareils seront déconnectés.* Saisissez votre mot de passe ; tant que ce n'est pas fait, le bouton d'enregistrement de l'e-mail et **Enregistrer Tout** restent désactivés.
3. Enregistrez.

| Ce que dit l'onglet | Que faire |
|---|---|
| *Le mot de passe actuel est incorrect* | Votre nouvelle adresse e-mail reste dans son champ et le mot de passe est effacé : saisissez-le à nouveau, puis enregistrez |
| *Trop de mots de passe erronés : patientez quelques minutes et réessayez.* | Les mots de passe incorrects saisis ici et les échecs de connexion avec votre nom d'utilisateur depuis la même adresse sont cumulés : après 10 tentatives en 15 minutes, les deux types de tentative sont refusés pendant 15 minutes maximum. Les deux champs conservent ce que vous avez saisi : enregistrez à nouveau une fois l'attente terminée |
| Une autre raison, par exemple une adresse déjà utilisée par un autre compte (comme adresse e-mail ou comme nom d'utilisateur, quelle que soit la casse) | Votre adresse e-mail actuelle revient |

??? info "Seule la casse a changé"

    `Anna@example.com` à la place de `anna@example.com` reste votre adresse : pas de mot de passe, le changement est enregistré immédiatement, aucun appareil n'est déconnecté et l'adresse reste vérifiée. Seules les lettres A à Z sont comparées sans tenir compte de la casse : `Émile@example.com` et `émile@example.com` sont deux adresses différentes.

---

## ✅ Confirmer la nouvelle adresse {: #email-change-verified }

Lorsque votre instance peut envoyer des e-mails contenant des liens, une nouvelle adresse **n'est pas utilisée tant que vous ne l'avez pas confirmée** : elle doit être joignable, et c'est vous qui devez ouvrir le message de confirmation.

1. Enregistrez la nouvelle adresse avec votre mot de passe actuel. Votre compte conserve son adresse e-mail actuelle et vous restez connecté partout. Un encadré bleu sous **E-mail** affiche l'adresse en attente, **écrite en entier** pour qu'une faute de frappe se voie, le moment où son lien expire, ainsi que les boutons **Renvoyer** et **Annuler la demande**.
2. LibreFolio envoie par e-mail un lien, valable **24 heures**, à la **nouvelle** adresse. L'adresse que vous avez actuellement reçoit un avis indiquant qu'un changement a été demandé, sans aucune information sur la nouvelle adresse, ainsi que le conseil de changer votre mot de passe si vous n'êtes pas à l'origine de la demande.
3. Ouvrez le lien et appuyez sur **Confirmer la nouvelle adresse**. LibreFolio ouvre votre Profil avec la nouvelle adresse, déjà vérifiée. Vous restez connecté sur ce navigateur ; tous les autres appareils sont déconnectés.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile-email-pending"
         alt="L'onglet Profil avec un changement d'adresse en attente : sous E-mail, l'adresse actuelle, et un encadré bleu En attente de confirmation avec la nouvelle adresse en entier, le moment où son lien expire, ainsi que les boutons Renvoyer et Annuler la demande">
</div>

### 🔗 Ce qu'affiche la page du lien {: #link-page }

La confirmation par ce lien ne fonctionne que depuis votre compte connecté. Dès que la page s'ouvre, avant tout clic, elle vérifie le lien sans l'utiliser :

| Dans ce navigateur | La page affiche |
|---|---|
| Le compte qui a demandé le changement est connecté | **Confirmer la nouvelle adresse** : un seul clic suffit |
| Personne n'est connecté (fenêtre de navigation privée, autre navigateur) | Un bouton pour se connecter avec ce compte ; vous revenez ensuite sur la page, où un clic suffit pour confirmer |
| Un autre compte est connecté | Que le lien appartient à un autre compte, sans jamais dire lequel. Son bouton déconnecte ce compte et ouvre la page de connexion |
| Le lien ne fonctionne plus : annulé, remplacé, utilisé, expiré ou incomplet | Qu'il ne fonctionne pas, avec le moyen de revenir à la page de connexion. Rien n'a changé : refaites la demande depuis votre Profil |

Ainsi, une personne qui reçoit le lien par erreur ne peut rien en faire, et le lien reste valable pour vous. Un logiciel de messagerie qui ouvre les liens automatiquement ne confirme rien non plus : seul le clic sur **Confirmer la nouvelle adresse** le fait.

### ⏳ Pendant que l'adresse attend {: #while-waiting }

- **Renvoyer** : un nouveau lien, avec une nouvelle échéance ; le précédent cesse de fonctionner dès que le nouvel e-mail a été envoyé. Au moins 60 secondes d'écart, au plus 5 e-mails de confirmation par heure.
- **Annuler la demande** : le lien cesse de fonctionner et votre adresse reste inchangée.
- La demande est également annulée lorsque vous changez ou réinitialisez votre mot de passe, désactivez le compte ou demandez une autre adresse, et lorsqu'un administrateur révoque le lien depuis l'onglet Utilisateurs.
- **Si l'e-mail ne peut pas être envoyé** : l'onglet en indique la raison (*L'e-mail n'a pas pu être envoyé*, e-mail indisponible pour le moment, trop d'envois demandés). Votre adresse reste inchangée et rien n'est en attente : LibreFolio ne la change jamais sans la confirmation.
- **Si l'adresse est prise entre-temps** : *Ce lien ne fonctionne plus* s'affiche lorsque vous appuyez sur **Confirmer la nouvelle adresse**.

---

## 📬 Une fois l'adresse changée {: #changed }

Sans liens par e-mail, l'adresse change dès que vous enregistrez ; avec ces liens, elle change lorsque vous confirmez. Ensuite :

- vous restez connecté sur l'appareil où vous avez fait le changement ; tous les autres appareils sont déconnectés ;
- tout lien de réinitialisation de mot de passe envoyé avant le changement cesse de fonctionner, même celui qui se trouve encore dans votre ancienne boîte aux lettres ;
- lorsque votre instance peut envoyer des e-mails, l'ancienne adresse reçoit un avis du changement, sans aucune information sur la nouvelle adresse, et ce qu'il faut faire si vous n'êtes pas à l'origine de la demande ; la nouvelle adresse reçoit une confirmation qu'elle est désormais celle de votre compte, sans révéler l'ancienne adresse. Si l'un des deux n'arrive pas, vérifiez aussi le dossier des indésirables.

!!! info "Pourquoi votre mot de passe"

    Un lien de réinitialisation de mot de passe envoyé à votre adresse permet à quiconque le lit de choisir un nouveau mot de passe. Sans cette vérification, une personne qui aurait un bref accès à votre session ouverte (un ordinateur laissé déverrouillé, un cookie de session volé) pourrait mettre sa propre adresse sur votre compte et la conserver définitivement.

---

## 🔗 Voir aussi

- 🔑 **[Changer le mot de passe](password.md)** — La même limite sur les mots de passe incorrects
- 📬 **[Si LibreFolio vous demande de confirmer votre adresse e-mail](../../getting-started/register.md#verify-email)** — Confirmer une adresse lors de l'inscription
