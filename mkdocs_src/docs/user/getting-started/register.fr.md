# 📝 1. Créez votre compte

Votre compte se compose de votre nom d'utilisateur, de votre adresse e-mail et de votre mot de passe : vous les choisissez dans le formulaire d'inscription.

<div class="lf-screenshot-carousel" data-carousel="register-form" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="auth" data-name="02-register-empty" data-title="Formulaire vide"
         alt="Le formulaire d'inscription, vide : E-mail, Nom d'utilisateur, Mot de passe et Confirmer le mot de passe, le bouton S'inscrire et le lien Se connecter">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="auth" data-name="03-register-filled" data-title="Force du mot de passe"
         alt="Le formulaire d'inscription rempli, avec la barre de force sur Très fort et toutes les exigences de mot de passe cochées">
</div>

1. Ouvrez l'adresse de votre instance LibreFolio (par exemple `http://localhost:6040`) : la page de connexion s'affiche.
2. Cliquez sur **Inscrivez-vous ici**.
3. Renseignez vos informations, puis cliquez sur **S'inscrire**.

| Champ | Règle |
|---|---|
| 👤 **Nom d'utilisateur** | Unique, de 3 à 50 caractères, sans `@` : c'est avec lui que vous vous connectez. Les espaces, les lettres accentuées et les signes tels que `.`, `_`, `-` ou `+` sont acceptés |
| 📧 **E-mail** | Une adresse valide ; elle sert aussi à se connecter |
| 🔑 **Mot de passe** et **Confirmer le mot de passe** | Toutes les exigences de la liste sous le champ ; la barre de force indique quand il est suffisamment robuste |

Un nom d'utilisateur contenant un `@` est refusé : lors de la connexion, LibreFolio interprète tout ce qui contient un `@` comme une adresse e-mail. Le formulaire indique *Le nom d'utilisateur ne peut pas contenir @ : pour vous connecter, vous pouvez toujours utiliser votre adresse e-mail.*

!!! info "Premier utilisateur = Admin"

    Le tout premier compte à s'inscrire devient l'**administrateur** : il gère les
    **[Paramètres globaux](../../admin/settings/index.md)** de l'instance et toutes les fonctionnalités d'administration.

??? note "Pas de **Inscrivez-vous ici** sur la page de connexion"

    Votre administrateur n'autorise l'accès que par lien d'invitation, ou a fermé les inscriptions : demandez-lui une
    invitation, ou un compte. Avec une invitation, voir [ci-dessous](#invitation-link).

---

## ✉️ Si vous avez reçu un lien d'invitation {: #invitation-link }

Un administrateur peut vous inviter avec un lien qui vous est propre, par message ou par e-mail (*Une invitation à LibreFolio*,
avec un bouton **Créer votre compte**).

1. Ouvrez le lien. Le formulaire d'inscription affiche une note indiquant que vous avez été invité, et une seconde lorsque
   l'invitation vous confère le rôle d'administrateur.
2. Votre adresse e-mail est déjà renseignée si l'administrateur l'a indiquée dans l'invitation : vous pouvez la modifier.
3. Choisissez votre nom d'utilisateur et votre mot de passe, puis cliquez sur **S'inscrire**.
4. De retour sur la page de connexion, avec une confirmation : connectez-vous avec votre nouveau compte.

- ⏱️ Un lien d'invitation ne fonctionne qu'une fois, pendant 7 jours. Si la page indique qu'il a expiré, qu'il a été utilisé ou retiré, ou qu'il
  n'est pas valide, demandez-en un nouveau à votre administrateur.
- 🔒 Dès que la page s'ouvre, la barre d'adresse perd la partie secrète du lien. Conservez le message : si la page indique
  que le lien est incomplet, rouvrez-le depuis ce message.
- 🚪 Si la page indique que les inscriptions sont désactivées, c'est que l'administrateur les a suspendues pour le moment : demandez-lui.
- 🪪 Si la page a un bouton portant le nom d'un fournisseur de connexion, appuyez dessus pour utiliser le compte que vous y avez : vous
  ne choisissez pas de mot de passe, et votre adresse e-mail est celle du fournisseur.
- 📬 Si l'instance vous demande de confirmer votre adresse e-mail, faites-le avant de vous connecter ([ci-dessous](#verify-email)).

---

## 📬 Si LibreFolio vous demande de confirmer votre adresse e-mail {: #verify-email }

Certaines instances demandent à chaque nouveau compte de confirmer son adresse e-mail avant la première connexion. Dans ce cas, après **S'inscrire** :

1. La page de connexion indique que votre compte est créé et qu'un e-mail contenant un lien est en route, valable 24 heures.
   Vous ne pouvez pas encore vous connecter.
2. Ouvrez l'e-mail *Confirmez votre adresse e-mail* et cliquez sur **Confirmer mon adresse e-mail**. Si le bouton ne fonctionne pas,
   copiez dans votre navigateur l'adresse indiquée en dessous.
3. La page LibreFolio qui s'ouvre vous demande de confirmer : cliquez également sur **Confirmer mon adresse e-mail**. Vous revenez sur
   la page de connexion, avec une confirmation : connectez-vous.

Ce second clic est nécessaire parce que certains services de messagerie ouvrent eux-mêmes les liens d'un message pour les vérifier : il
garantit que c'est bien vous qui confirmez. Si vous ne vous êtes pas inscrit sur cette instance, fermez la page : rien ne
se passe.

### 📭 Aucun e-mail, ou un lien qui ne fonctionne pas {: #no-email }

Regardez d'abord dans le dossier des spams. Ensuite, connectez-vous avec votre nom d'utilisateur et votre mot de passe : LibreFolio indique que votre adresse n'est pas
encore vérifiée, et propose **Renvoyer le lien**.

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="auth" data-name="login-verify-email"
         alt="La page de connexion après une connexion avec une adresse e-mail pas encore vérifiée : un encadré bleu invitant à ouvrir le lien de l'e-mail d'activation ou à en demander un nouveau, avec le bouton Renvoyer le lien, au-dessus des champs nom d'utilisateur et mot de passe">
</div>

| La page indique | Que faire |
|---|---|
| L'e-mail d'activation n'a pas pu partir pour le moment (trop d'inscriptions depuis votre réseau dans l'heure, ou trop d'e-mails envoyés par l'instance) | Votre compte existe, mais aucun e-mail n'est en route. Attendez le nombre de minutes indiqué sur la page, puis connectez-vous : **Renvoyer le lien** vous est proposé |
| Le lien a expiré | Connectez-vous de la même manière : un nouveau lien vous est proposé. Si l'instance n'a plus de place disponible entre-temps, demandez à votre administrateur |
| Le lien a déjà été utilisé | Votre compte est probablement déjà actif : connectez-vous |
| Vous avez demandé trop souvent, ou après trop de mots de passe erronés | La page indique dans combien de minutes vous pouvez refaire une demande |

Le lien ne fonctionne qu'une fois ; un nouveau lien remplace les précédents. Comme pour une invitation, la barre d'adresse perd la partie secrète
du lien dès que la page s'ouvre : conservez l'e-mail jusqu'à ce que votre compte soit actif.

---

## 🔗 Voir aussi

- ✉️ **[Invitations](../../admin/users/invitations.md)** — Comment un administrateur vous invite

<nav class="lf-step-nav" markdown>
[← Premiers pas](index.md){ .lf-step-nav__prev }
[2. Se connecter →](sign-in.md){ .lf-step-nav__next }
</nav>
