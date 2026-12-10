# ⌨️ Depuis la ligne de commande {: #command-line }

**Dans le terminal du serveur**, depuis le dossier contenant `docker-compose.yml` (Docker) ou depuis le dossier LibreFolio (installation sur l'hôte) :

```bash
# Docker: the archive appears in its own folder of ./LibreFolio-data/backups/ on the host
docker compose exec librefolio python dev.py backup create

# Host installation: the archive goes into its own folder of backups/ in the data directory
pipenv run ./dev.py backup create

# A secure backup (.lfbk): the password is asked twice
docker compose exec librefolio python dev.py backup create --encrypt
```

La commande affiche le chemin de l'archive et son `SHA-256:`.

- 🗃️ Sans `--output`, l'archive reste sur le serveur, dans un dossier qui lui est propre à l'intérieur de `backups/` ([Sauvegardes conservées sur le serveur](kept.md#kept-backups)).
- 📁 `--output` (`-o`) copie l'archive dans un autre dossier qui existe déjà, ou sous un nom de votre choix ; rien ne reste dans `backups/`. Avec Docker, le chemin se trouve à l'intérieur du conteneur : utilisez un dossier monté depuis l'hôte.
- 🔒 Seul le propriétaire de l'archive peut la lire (`0600`) : avec Docker, l'utilisateur du conteneur.
- 🔐 `--encrypt` crée une [sauvegarde sécurisée](secure.md#secure), `librefolio-backup-<date>-<time>.lfbk`, et demande le mot de passe deux fois au terminal. À la place : `--password-file FILE`, un fichier contenant uniquement le mot de passe (les sauts de ligne à la fin ne comptent pas), comme un secret Docker ; ou `--password-stdin`, une ligne de l'entrée standard provenant d'un pipe (au terminal, la commande le demande sans l'afficher). L'une ou l'autre rend la sauvegarde sécurisée à elle seule, avec ou sans `--encrypt` ; elles ne s'utilisent pas ensemble.
- 🙈 Il n'existe pas de `--password` : tous les utilisateurs du serveur lisent les commandes en cours d'exécution (`ps`), et le shell les conserve dans son historique.
- 📏 Règles de mot de passe, comme dans Paramètres › Administration › Sauvegarde : au moins 12 caractères, une lettre majuscule, une lettre minuscule, un chiffre et un symbole. Sinon, la commande s'arrête avant d'écrire quoi que ce soit : `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: min_length, digit)`.
- 🤖 Sans terminal (cron, script), `--encrypt` seul s'arrête : `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)`.
- 📖 Toutes les options, tous les avertissements et toutes les erreurs : [Sauvegarder l’instance](../cli_backup/index.md#backup) et [Sauvegarder avec Docker](../cli_backup/docker.md#backup-docker) dans Outils d’administration en ligne de commande : sauvegardes.

??? example "🐳 Le mot de passe des sauvegardes comme secret Docker"

    1. **À côté de `docker-compose.yml`**, écrivez uniquement le mot de passe dans un fichier, par exemple `backup_password.txt`, jamais dans `LibreFolio-data/` (quiconque aurait les données aurait aussi le mot de passe). Puis `chmod 600 backup_password.txt`, et conservez une copie du mot de passe ailleurs : perdu, il ne peut pas être récupéré.
    2. **Dans `docker-compose.yml`**, ajoutez les lignes indiquées et laissez le reste du service tel quel. Si le fichier contient déjà des listes `secrets:`, par exemple pour `JWT_SECRET_FILE` (« Secrets dans des fichiers » dans [Variables d'environnement](../configuration/index.md)), ajoutez-y les lignes.

        ```yaml
        services:
          librefolio:
            secrets:                              # added
              - backup_password                   # added
        secrets:                                  # added
          backup_password:                        # added
            file: ./backup_password.txt           # added
        ```

        Exécutez `docker compose up -d` : le conteneur est recréé avec le secret.

    3. **Dans le terminal du serveur**, créez la sauvegarde avec le chemin du secret dans le conteneur :

        ```bash
        docker compose exec librefolio python dev.py backup create --password-file /run/secrets/backup_password
        ```
