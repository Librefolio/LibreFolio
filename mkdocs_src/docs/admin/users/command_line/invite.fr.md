# ✉️ Inviter une personne {: #invite }

```bash
# Un lien d’invitation pour un compte ordinaire
pipenv run ./dev.py user invite

# Une invitation pour un administrateur, avec une note indiquant à qui elle est destinée
pipenv run ./dev.py user invite --admin --email anna@example.com
```

La commande affiche un lien qui fonctionne une seule fois, pendant 7 jours : envoyez-le à la personne, qui l’ouvre et crée son propre compte avec le nom d’utilisateur, l’adresse e-mail et le mot de passe de son choix ([ce qu’elle voit](../../../user/getting-started/register.md#invitation-link)).

- 👑 `--admin` : le nouveau compte est un administrateur ; sans cette option, un compte ordinaire.
- ✉️ `--email` : sert uniquement à indiquer à qui l’invitation est destinée ; la personne peut s’inscrire avec une autre adresse.
- 🌐 Avec [`LIBREFOLIO_PUBLIC_URL`](../../configuration_accounts/sign_ups.md#accounts) définie, le lien est complet (`https://librefolio.example.com/invite#token=…`). Sans elle, la commande affiche uniquement le chemin, `/invite#token=…`, et rappelle qu’il faut placer l’adresse du serveur devant (`http://192.168.1.10:6040`).

  Si la variable est définie mais ne correspond pas à une adresse `http://` ou `https://`, le rappel indique `LIBREFOLIO_PUBLIC_URL is not valid (…)`, avec la raison. Cela vaut pour tous les liens de cette page.
- 🔒 La partie secrète vient après `#` : les navigateurs ne l’envoient jamais au serveur, elle n’apparaît donc pas dans les journaux du serveur ni du proxy. Envoyez le lien dans son intégralité.
- 🚪 Les invitations fonctionnent avec **Inscription** **Ouverte** ou **Sur invitation**. Avec **Fermée**, la commande s’arrête avec `Registration is disabled: invitations cannot be created` et quitte avec le code de sortie `1` ; les liens déjà envoyés ne fonctionnent pas non plus.
- 📏 Une invitation occupe une place de la [limite d’utilisateurs](../../configuration_accounts/user_limit.md#user-limit) jusqu’à ce qu’elle soit utilisée, révoquée ou expirée. À la limite, la commande avertit, puis crée quand même l’invitation.
- ⏳ Aucune commande n’annule une invitation : un lien que personne n’a utilisé expire après 7 jours. Pour l’annuler plus tôt, utilisez **Révoquer** dans l’onglet [Utilisateurs](../account_links.md#account-links), ou passez par l’API : `GET /api/v1/users/account-links` liste tous les liens de compte avec leur état, `DELETE /api/v1/users/account-links/<id>` révoque un lien ouvert.
