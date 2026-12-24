# 🔗 Envoyer un lien de réinitialisation de mot de passe {: #reset-link }

```bash
pipenv run ./dev.py user reset-link <username>
```

La commande affiche un lien : la personne l’ouvre et choisit elle-même le nouveau mot de passe, au lieu de recevoir celui que vous avez choisi avec `user reset` ([ce qu’elle voit](../../../user/getting-started/sign-in.md#password-reset-link)).

- ⏱️ Le lien fonctionne une seule fois, pendant 30 minutes. Un nouveau lien pour le même compte annule les précédents ; un changement du mot de passe ou de l’adresse e-mail du compte — dans le profil de l’utilisateur, ou avec `user reset` ou `user set-email` — les annule tous.
- 🚪 Une fois le nouveau mot de passe défini, chaque appareil connecté est déconnecté, comme avec `user reset`. La création du lien ne déconnecte personne.
- 🌐 Lien complet avec `LIBREFOLIO_PUBLIC_URL`, chemin seul (`/reset-password#token=…`) sans elle ([comme pour les invitations](invite.md#invite)).
- 🪪 Avec un [fournisseur de connexion](../../configuration_accounts/sso.md#sso) : pour un compte sans mot de passe utilisable, la page associe aussi l’utilisateur de la personne chez le fournisseur ([Un lien pour revenir](../reset_links.md#way-back)). Pour tout autre compte, ce lien définit seulement un mot de passe.
