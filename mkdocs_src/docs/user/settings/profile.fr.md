# 👤 Profil

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="profile" alt="Profil">
</div>

L'onglet **Profil** gère votre **identité** dans LibreFolio — qui vous êtes et comment vous vous connectez. Les choix d'affichage (langue, devise, thème) se trouvent plutôt dans **[Préférences](preferences.md)** ; les options propres à l'instance se trouvent dans **[Paramètres › Administration › Paramètres globaux](../../admin/settings/index.md)**.

## 🔒 Verrouillage des modifications

L'onglet s'ouvre **verrouillé** : les champs sont en lecture seule jusqu'à ce que vous cliquiez sur le ✏️ **bouton crayon** dans l'en-tête. Cela évite les modifications accidentelles. Si vous reverrouillez l'onglet alors que des modifications ne sont pas enregistrées, une boîte de dialogue de confirmation vous demande si vous souhaitez les abandonner.

Lorsque l'onglet est déverrouillé, chaque champ modifié affiche ses propres boutons **enregistrer** / **annuler**, et l'en-tête propose **tout enregistrer** et **tout annuler** pour les actions groupées.

## 🖼️ Avatar

Survolez votre avatar (une fois l'onglet déverrouillé) et cliquez sur la superposition d'appareil photo 📷 pour ouvrir le sélecteur d'image : choisissez une image existante dans la [bibliothèque de fichiers](../files/index.md), une image partagée ou l'une des vôtres, ou téléversez-en une nouvelle. Les téléversements passent par l'**[outil de recadrage d'image](../misc/image-crop.md)** avec le préréglage *avatar* (recadrage carré, aperçu circulaire).

L'avatar est enregistré immédiatement et est utilisé dans toute l'application partout où votre identité apparaît — barre latérale, partage de courtier et listes de collaborateurs. Les administrateurs le voient également dans **[Paramètres › Administration › Utilisateurs](../../admin/users/accounts.md#accounts)**, à côté de votre nom d'utilisateur.

Étant donné que les autres utilisateurs voient votre avatar, son image est **partagée** : une image que vous téléversez ici est stockée en tant que partagée, et l'une de vos images personnelles devient partagée lorsque vous la choisissez, avec un avis (voir [Partagée ou personnelle](../files/index.md#visibility)).

!!! note "Définissable aussi depuis la page de bienvenue"

    Les comptes tout nouveaux peuvent choisir la même image une fois, pendant la **[configuration d'accueil
    à la première connexion](../getting-started.md#welcome-setup)** — c'est le
    même sélecteur, simplement accessible depuis un autre écran. Si vous sautez cette étape, vos initiales
    servent d'avatar ; vous pouvez toujours ajouter ou modifier une image plus tard depuis ici.

## ✏️ Nom d'utilisateur, e-mail, date de création du compte

- Le **nom d'utilisateur** et l'**adresse e-mail** sont modifiables (onglet déverrouillé requis). Un nouveau nom d'utilisateur s'applique immédiatement à vos identifiants de connexion. Une nouvelle adresse e-mail demande également votre mot de passe actuel et, lorsque votre instance peut envoyer des e-mails, attend que vous la confirmiez depuis la nouvelle adresse : voir [Modifier votre adresse e-mail](#email-change) ci-dessous.
- La **date de création du compte** est un champ en lecture seule indiquant votre date d'inscription.

### 📧 Modifier votre adresse e-mail {: #email-change }

Dès que l'adresse e-mail saisie dans le champ diffère de votre adresse actuelle, un champ **Mot de passe actuel** apparaît juste sous le champ e-mail, avec un rappel : *Pour modifier votre adresse e-mail, saisissez votre mot de passe actuel. Vos autres appareils seront déconnectés.* Le bouton d'enregistrement de l'e-mail, ainsi que **tout enregistrer**, restent désactivés tant que vous ne l'avez pas saisi.

- **Mot de passe incorrect** : l'onglet indique *Le mot de passe actuel est incorrect*. Votre nouvelle adresse e-mail reste dans son champ et seul le mot de passe est vidé : saisissez-le à nouveau, puis enregistrez.
- **Mot de passe incorrect, encore et encore** : les mots de passe erronés saisis ici et les tentatives de connexion échouées avec votre nom d'utilisateur depuis la même adresse sont comptabilisés ensemble. Après 10 échecs en 15 minutes, la modification est refusée même avec le bon mot de passe, tout comme la connexion avec votre nom d'utilisateur depuis cette adresse, pendant 15 minutes au maximum. L'onglet indique alors *Trop de mots de passe erronés : patientez quelques minutes et réessayez.*, et conserve à la fois votre nouvelle adresse e-mail et le mot de passe que vous avez saisi : enregistrez à nouveau une fois l'attente terminée.
- **Adresse e-mail refusée pour une autre raison**, par exemple parce qu'un autre compte l'utilise déjà, comme adresse e-mail ou comme nom d'utilisateur, même avec d'autres majuscules : l'onglet affiche la raison, et votre adresse e-mail actuelle revient.
- **Adresse e-mail enregistrée** (sur une instance qui ne peut pas envoyer d'e-mails avec liens : lorsqu'elle le peut, voir [Confirmer la nouvelle adresse](#email-change-verified) ci-dessous, où l'adresse attend votre confirmation) : vous restez connecté sur cet appareil. Tous les autres appareils connectés à votre compte sont déconnectés et doivent se reconnecter. Tout lien de réinitialisation de mot de passe qui vous a été envoyé avant la modification cesse de fonctionner, même celui qui attend encore dans votre ancienne boîte mail.
- **Un e-mail à chaque adresse** : lorsque votre instance peut envoyer des e-mails, LibreFolio écrit à l'adresse que vous aviez auparavant, pour vous informer de la modification, et à votre nouvelle adresse, pour confirmer qu'elle est désormais celle de votre compte. Le premier ne mentionne rien de la nouvelle adresse et indique quoi faire si vous n'êtes pas à l'origine de la modification ; le second ne mentionne rien de l'ancienne. Si l'un d'eux n'arrive pas, vérifiez aussi le dossier des spams.
- **Seules les majuscules ont changé**, par exemple `Anna@example.com` au lieu de `anna@example.com` : il s'agit toujours de votre adresse, donc l'onglet ne demande pas de mot de passe, vous l'enregistrez directement, aucun appareil n'est déconnecté et elle reste vérifiée. Seules les lettres A à Z sont comparées de cette manière, les lettres accentuées ne le sont pas : `Émile@example.com` et `émile@example.com` sont deux adresses différentes.

#### ✅ Confirmer la nouvelle adresse {: #email-change-verified }

Lorsque votre instance peut envoyer des e-mails avec liens, une nouvelle adresse **n'est pas utilisée avant que vous ne l'ayez confirmée** : quelle que soit la personne qui saisit une adresse, elle doit être joignable, et c'est vous qui devez l'ouvrir. (Sans configuration e-mail, l'adresse change immédiatement, comme décrit ci-dessus.)

1. Enregistrez la nouvelle adresse avec votre mot de passe actuel, comme ci-dessus. Votre compte conserve son adresse e-mail actuelle et vous restez connecté sur chaque appareil. Un encadré bleu apparaît sous la ligne **E-mail** avec l'adresse en attente, **écrite en entier** (afin qu'une faute de frappe se voie), la date d'expiration de son lien, et deux boutons : **Renvoyer** et **Annuler la demande**. Un message temporaire indique où le lien a été envoyé.
2. LibreFolio envoie par e-mail un lien valable **24 heures** à la **nouvelle** adresse, et envoie à l'adresse que vous avez actuellement un avis indiquant qu'un changement a été demandé. L'avis ne mentionne rien de la nouvelle adresse et indique de changer votre mot de passe si vous n'êtes pas à l'origine de la demande.
3. Ouvrez le lien et appuyez sur **Confirmer la nouvelle adresse**. L'adresse devient celle vers laquelle le lien a été envoyé, déjà vérifiée. **Vous restez connecté dans le navigateur où vous avez confirmé** : LibreFolio ouvre votre Profil, avec un message indiquant que l'adresse a changé. Tous les autres appareils connectés à votre compte sont déconnectés et se reconnectent avec la nouvelle adresse.

**Le lien ne confirme que depuis l'intérieur de votre compte.** Dès qu'il s'ouvre, avant tout clic, la page vérifie le lien sans l'utiliser et indique ce que ce navigateur peut en faire :

- **Connecté avec le compte qui a demandé la modification** : le bouton **Confirmer la nouvelle adresse**, et un seul clic suffit.
- **Non connecté** (une fenêtre privée, un autre navigateur) : la page vous demande de vous connecter avec le compte qui a demandé la modification, et son bouton ouvre la connexion. Une fois connecté, vous revenez à la page, où un clic confirme.
- **Un autre compte connecté dans ce navigateur** : la page indique que le lien appartient à un autre compte, sans jamais dire lequel, et que rien n'a changé. Son bouton déconnecte ce compte et ouvre la connexion, afin que le bon compte puisse se connecter et revenir.
- **Un lien qui ne fonctionne plus** (la demande a été annulée ou remplacée, le lien a déjà été utilisé ou a expiré, ou il est incomplet) : la page l'indique aussitôt, sans bouton **Confirmer la nouvelle adresse** et avec le chemin de retour vers la connexion. Rien n'a changé : redemandez la modification depuis votre Profil.

Une personne qui reçoit le lien par erreur ne peut rien en faire : sans votre compte, il ne confirme rien, et le lien reste valable pour vous. Un programme de messagerie qui ouvre de lui-même les liens d'un message ne confirme rien non plus : seul le clic sur **Confirmer la nouvelle adresse** le fait.

- **Renvoyer** : un nouveau lien vers la même adresse, avec une nouvelle date d'expiration ; le lien précédent cesse de fonctionner une fois le nouvel e-mail envoyé. Au moins 60 secondes d'intervalle, et 5 e-mails de confirmation par heure au maximum.
- **Annuler la demande** : le lien cesse de fonctionner et votre adresse reste telle quelle. La demande est également annulée en changeant ou en réinitialisant votre mot de passe, en désactivant le compte, en demandant une autre adresse, et lorsqu'un administrateur révoque le lien depuis l'onglet Utilisateurs.
- **Si l'envoi échoue** : l'onglet l'indique (*L'e-mail n'a pas pu être envoyé*, ou que l'instance ne peut pas envoyer d'e-mails pour le moment, ou que trop de demandes ont été faites) et votre adresse reste inchangée, sans rien en attente. LibreFolio ne recourt jamais à un fallback pour modifier l'adresse sans la confirmation.
- **Si l'adresse a été prise entre-temps** : le lien cesse de fonctionner, et *Ce lien ne fonctionne plus* s'affiche lorsque vous appuyez sur **Confirmer la nouvelle adresse**.

Modifier uniquement votre nom d'utilisateur ne demande aucun mot de passe et ne déconnecte aucun appareil. Le nouveau nom d'utilisateur ne peut pas contenir `@`, car lors de la connexion, LibreFolio interprète tout ce qui contient un `@` comme une adresse e-mail : l'onglet indique *Le nom d'utilisateur ne peut pas contenir @ : pour vous connecter, vous pouvez toujours utiliser votre adresse e-mail.*, et votre nom d'utilisateur actuel revient. Les espaces, les lettres accentuées et les signes tels que `.`, `_`, `-` ou `+` sont acceptés.

!!! info "Pourquoi votre mot de passe"

    Votre adresse e-mail est le moyen de récupérer votre compte : un lien de réinitialisation de mot de passe qui y est envoyé permet à quiconque le lit de choisir un nouveau mot de passe. Sans cette vérification, une personne ayant un instant accès à votre session ouverte (un ordinateur laissé déverrouillé, un cookie de session volé) pourrait mettre sa propre adresse sur votre compte et le conserver définitivement. Sans votre mot de passe, elle ne peut pas modifier l'adresse.

## 🔐 Sécurité

### 🔑 Changer le mot de passe

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="password-modal" alt="Changer le mot de passe">
</div>

Le bouton **Changer le mot de passe** (toujours disponible, aucun déverrouillage nécessaire) ouvre une **modale** exigeant :

1. Votre **mot de passe actuel** (pour vérification)
2. Un **nouveau mot de passe** qui respecte toutes les règles de la liste de vérification sous le champ : au moins 8 caractères, une lettre majuscule, une lettre minuscule, un chiffre et un caractère spécial — et il doit être différent du mot de passe actuel
3. La **confirmation** du nouveau mot de passe

La liste de vérification suit ce que vous tapez, et le serveur applique exactement les mêmes règles. Les lettres et les chiffres de n'importe quel alphabet comptent : `É` est une lettre majuscule, `é` une minuscule. Un caractère spécial est tout ce qui n'est ni une lettre, ni un chiffre, ni un espace, comme `!`, `_` ou `€`. Si le serveur refuse encore le nouveau mot de passe, la **modale** indique *Le mot de passe ne respecte pas les exigences de sécurité*, et la liste de vérification montre les règles manquantes.

Les mots de passe actuels erronés et les tentatives de connexion échouées avec votre nom d'utilisateur depuis la même adresse sont comptabilisés ensemble, comme pour [l'adresse e-mail](#email-change) : après 10 échecs en 15 minutes, la modification est refusée même avec le bon mot de passe actuel, tout comme la connexion avec votre nom d'utilisateur depuis cette adresse, pendant 15 minutes au maximum. La **modale** indique alors *Trop de mots de passe erronés : patientez quelques minutes et réessayez.*, et conserve ce que vous avez saisi dans ses trois champs : réessayez une fois l'attente terminée.

Après la confirmation, votre session reste active — vous n'avez pas besoin de vous reconnecter. Tous les autres appareils connectés à votre compte sont déconnectés. Tout lien de réinitialisation de mot de passe qui vous a été envoyé avant la modification cesse de fonctionner.

### 🗑️ Supprimer le compte

Le bouton **Supprimer le compte** supprime définitivement votre compte et ses paramètres. Sa boîte de dialogue montre d'abord ce que votre suppression emporterait avec elle, puis vous demande de saisir votre **nom d'utilisateur**. **Supprimer définitivement** agit immédiatement : vous êtes déconnecté et renvoyé à la page de connexion.

Vos courtiers suivent la même règle que [quitter un courtier partagé](../brokers/sharing.md), et la boîte de dialogue les liste avant que vous ne confirmiez :

- **Supprimés, avec toutes leurs transactions et fichiers** : les courtiers dont vous êtes le **seul propriétaire**, chacun avec son nombre de transactions. Leurs fichiers de rapport importés disparaissent aussi, et ils disparaissent également pour les utilisateurs avec qui vous les avez partagés. S'il n'y en a aucun, la boîte de dialogue indique *Aucun courtier n'est supprimé* ;
- **Courtiers partagés qui restent (seul l'accès disparaît)** : tous les autres courtiers que vous pouvez ouvrir, avec votre rôle sur chacun. Ils restent pour leurs autres utilisateurs : seul votre accès est supprimé ;
- un avertissement lorsque des transactions sur d'autres courtiers constituent les moitiés de transferts avec les courtiers qui disparaissent : elles restent, sans leur autre moitié. Un transfert reçu devient un ajustement à son coût, et un transfert envoyé vers l'un de ces courtiers un ajustement qui sort les actifs du courtier qui les a envoyés, sans valeur : leur coût y compte comme une perte réalisée (voir [Modifier ou supprimer un courtier](../brokers/index.md)).

Si la boîte de dialogue ne peut pas charger cette liste, elle ne vous laisse pas supprimer : fermez-la et réessayez. Si la suppression échoue pour une raison technique, rien n'est supprimé.

!!! warning "Irréversible"

    La suppression de votre compte est irréversible. Si vous êtes le **seul administrateur actif** de l'instance, la suppression est refusée : commencez par faire d'un autre compte un administrateur, depuis l'onglet [Utilisateurs](../../admin/users/index.md).

---

## 🔗 Voir aussi

- 🎛️ **[Préférences utilisateur](preferences.md)** — Langue, devise de base et thème
- ⚙️ **[Vue d'ensemble des paramètres](index.md)** — Résumé des paramètres généraux
- ℹ️ **[À propos](about.md)** — Informations de version, plugins et journal des modifications
- 🛡️ **[Paramètres globaux](../../admin/settings/index.md)** — Options propres à l'instance (admin)
