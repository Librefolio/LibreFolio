# 🔁 Un nouveau lien de configuration pour l’administrateur initial {: #setup-link }

```bash
pipenv run ./dev.py user setup-link
```

La commande affiche un nouveau lien de configuration pour l’administrateur créé à partir de `LIBREFOLIO_ADMIN_EMAIL` au premier démarrage ([L’administrateur initial](../../configuration_accounts/initial_admin.md#initial-admin)), tant que personne n’a utilisé le sien : la personne l’ouvre, choisit le mot de passe et est connectée. Utilisez cette commande lorsque le lien a expiré, a été perdu ou a été annulé.

- ⏱️ Le lien fonctionne une seule fois, pendant 72 heures. Les liens de configuration précédents sont invalidés, y compris celui de `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN`.
- 🚫 Après une annulation — **Annuler le lien de configuration** dans [Utilisateurs et invitations](../waiting.md#cancel-setup), ou `user deactivate` sur l’administrateur en attente — l’administrateur attend toujours : cette commande lui donne un nouveau lien.
- 📮 Après une nouvelle adresse pour l’administrateur en attente — `LIBREFOLIO_ADMIN_EMAIL` modifiée avant un redémarrage, ou [`user set-email`](set_email.md#set-email) — ses liens, envoyés à l’ancienne adresse, sont invalidés : cette commande lui donne un lien pour la nouvelle. La même adresse avec d’autres majuscules parmi les lettres A-Z ne constitue pas un changement : le lien continue de fonctionner.
- 🔚 S’il a été configuré d’une autre manière — `user activate`, ou un mot de passe issu de `user reset` ou d’un [lien de réinitialisation](reset_link.md#reset-link) —, l’administrateur n’attend plus : ses liens sont invalidés définitivement et la commande s’arrête avec l’erreur ci-dessous.
- 🌐 Lien complet avec `LIBREFOLIO_PUBLIC_URL`, chemin seul (`/setup#token=…`) sans elle ([comme pour les invitations](invite.md#invite)).
- 📧 La commande affiche uniquement le lien : elle n’envoie aucun e-mail.
- ❌ Sans administrateur en attente, la commande s’arrête avec `No administrator account is waiting for its setup link` et quitte avec le code de sortie `1`. De même si l’administrateur termine la configuration pendant que la commande s’exécute : la commande vérifie à nouveau juste avant d’émettre le lien et n’en donne aucun à un compte déjà configuré.
