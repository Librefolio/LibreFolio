# 🔑 Réinitialiser un mot de passe ou verrouiller un compte {: #reset-a-password-or-lock-an-account }

```bash
# Définir un nouveau mot de passe (mêmes règles que pour user create)
pipenv run ./dev.py user reset <username> <new_password>

# Verrouiller un compte, puis le réautoriser
pipenv run ./dev.py user deactivate <username>
pipenv run ./dev.py user activate <username>
```

`reset` change le mot de passe immédiatement ; `deactivate` refuse le compte à partir de sa requête suivante.

- ⏱️ `reset` met fin aux sessions ouvertes : chaque appareil est déconnecté à sa requête suivante. Pour verrouiller définitivement quelqu’un, `deactivate` : réactiver le compte ne rétablit pas ses anciennes sessions.
- 🔗 `reset` annule aussi tout [lien de réinitialisation](reset_link.md#reset-link) encore ouvert pour le compte, quel qu’en soit le créateur.
- 👑 `deactivate` refuse le dernier administrateur actif : `User '<username>' is the last active administrator: promote or activate another administrator first`, code de sortie `1`.
- 📏 À la [limite d’utilisateurs](../../configuration_accounts/user_limit.md#user-limit), `activate` sur un compte désactivé avertit `… the command line reactivates the account anyway`, puis le réactive. Aucun avertissement pour un compte qui occupe déjà sa place : un compte en attente de son e-mail avec un lien actif, ou l’administrateur initial en attente de son lien de configuration.
- 📬 Lorsque la vérification par e-mail est activée, `activate` fait entrer immédiatement un compte en attente de son e-mail et `deactivate` met fin à l’attente : dans les deux cas, ses liens de vérification cessent de fonctionner (*Vérification par e-mail* dans [E-mail](../../email/index.md)).
- 🏁 Sur l’[administrateur initial](../../configuration_accounts/initial_admin.md#initial-admin) encore en attente de son lien de configuration, `reset` et `activate` le configurent sans le lien et mettent définitivement fin à l’attente : ses liens de configuration sont invalidés, y compris celui de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, et ni [`user setup-link`](setup_link.md#setup-link) ni un nouveau `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` ne lui en donne un autre. `activate` seul laisse un compte actif dont personne ne connaît le mot de passe, jusqu’à ce que `reset` ou un [lien de réinitialisation](reset_link.md#reset-link) lui en donne un ; `reset` seul le laisse inactif, jusqu’à ce que vous interveniez avec `activate`.
- 🚫 Sur ce même administrateur en attente, `deactivate` ne configure rien : il annule le lien de configuration, comme le fait **Annuler le lien de configuration** dans [Utilisateurs et invitations](../waiting.md#cancel-setup). Il affiche `✅ User '<username>' deactivated` ; tous les liens de configuration du compte sont invalidés, y compris celui de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`, et le compte continue d’attendre : [`user setup-link`](setup_link.md#setup-link) lui en redonne un, tout comme un **nouveau** `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` au démarrage suivant. En revanche, le même jeton ne lui en redonne pas lors d’un redémarrage : l’instance l’a déjà vu.
- 💬 L’écran **Mot de passe oublié ?** de l’application affiche cette commande pour les deux installations : pour Docker, la ligne `docker compose exec librefolio sh -c 'exec gosu …' sh user reset …` (celle de [`docker exec`](../../docker_advanced/commands.md#docker-exec), exécutée en tant qu’utilisateur du serveur, et non root) ; pour l’hôte, `./dev.py user reset …`, après `pipenv shell` ou avec `pipenv run` devant. Lorsque l’instance peut envoyer un lien de réinitialisation par e-mail, l’écran n’affiche que le formulaire d’e-mail, sans les commandes ([Mots de passe oubliés](../../email_flows/forgot_password.md#forgot-password)).
