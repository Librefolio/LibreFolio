# 📏 Quand l’instance est pleine {: #user-limit }

Lorsque les comptes actifs, les invitations en attente, les comptes en attente de la vérification de leur e-mail et un [administrateur initial](initial_admin.md#initial-admin) en attente de son initialisation atteignent `LIBREFOLIO_MAX_USERS` :

- personne ne peut s’inscrire sans invitation, quel que soit le mode d’[Inscription](../settings/registration.md) ;
- un lien d’invitation déjà envoyé fonctionne toujours : sa place a été comptée lors de sa création ;
- les administrateurs ne peuvent pas créer d’invitations ni réactiver de comptes, sauf depuis la [ligne de commande](../users/command_line/index.md) : `user create`, `user invite` et `user activate` affichent un avertissement, puis continuent.

    `user activate` n’en affiche aucun pour un compte qui occupe déjà sa place : un compte en attente de la vérification de son e-mail tant que son lien est valide, ou l’administrateur initial en attente de son initialisation.

Une place se libère lorsqu’un compte est désactivé ou supprimé, lorsqu’une invitation est révoquée ou expire, ou lorsque le lien d’un compte en attente de la vérification de son e-mail expire ([Vérification de l’e-mail](../email_flows/verification.md#verification)). Le premier compte d’une nouvelle instance peut toujours être créé.

---

## 📉 Quand la limite diminue {: #user-limit-over }

Si les comptes **actifs** sont plus nombreux que `LIBREFOLIO_MAX_USERS` — vous avez abaissé la limite et redémarré, ou vous avez restauré une sauvegarde contenant plus d’utilisateurs que la limite ne l’autorise — l’instance est *au-dessus de la limite*. LibreFolio ne supprime personne : il demande à un administrateur de choisir.

- **Qui est concerné** : uniquement `active > limit`. Avec exactement autant de comptes actifs que la limite, rien ne se passe. Les invitations et les comptes en attente de leur vérification occupent des places mais ne déclenchent jamais cet état.
- **Ce que voient tous les autres** jusqu’à ce que le choix soit fait : un message indiquant qu’un administrateur doit choisir qui conserve l’accès. Personne d’autre qu’un administrateur ne peut entrer, et les administrateurs ne voient rien d’autre que ce choix.
- **Avec un [fournisseur de connexion](sso.md#sso)**, son bouton fonctionne pour qui a déjà un compte associé, selon la même règle ; personne n’obtient de nouveau compte ni de nouvelle association tant que le choix n’est pas fait ([Sur une instance bloquée ou pleine](sso_people.md#closed)).
- **Une limite que LibreFolio ne peut pas lire** (`LIBREFOLIO_MAX_USERS=abc`, `0`) ne déclenche jamais cet état : le serveur ne démarre pas tant que vous n’avez pas corrigé la valeur, donc une faute de frappe ne peut pas bloquer tout le monde.

**Où** : dans l’application, en tant qu’administrateur.

1. Connectez-vous. Avant toute autre page, la liste des comptes actifs s’affiche, avec un compteur des comptes choisis par rapport à ceux que la limite autorise. Votre compte est coché et ne peut pas être décoché.

    Chaque ligne indique combien de courtiers le compte possède **seul** : ces courtiers restent, mais personne d’autre ne peut y accéder tant que le compte n’est pas réactivé.
2. Avant tout, effectuez la sauvegarde complète : la même page la propose, afin que les données puissent être emportées avant que quiconque soit désactivé.
3. Choisissez qui conserve l’accès, puis **Désactiver les autres et continuer**. La page indique combien d’invitations seront annulées avant que vous confirmiez.

   Résultat : les comptes non choisis sont **désactivés**, pas supprimés : ils sont déconnectés, ne peuvent plus se connecter et conservent toutes leurs données ; vous pouvez en réactiver un lorsqu’une place se libère ([Quand l’instance est pleine](#user-limit)). Les invitations en attente sont annulées, des plus récentes aux plus anciennes, seulement dans la mesure où les comptes choisis ont besoin de leurs places.

Aucune étape spéciale n’est nécessaire après une restauration : les comptes restaurés sont comptés de la même manière.
