# ⌨️ Faire une sauvegarde depuis la ligne de commande {: #command-line }

`backup create` écrit la même archive que l'application, depuis un terminal sur le serveur : la voie pour les scripts et les sauvegardes planifiées. Toutes les options, tous les avertissements et toutes les erreurs : [Sauvegarder l’instance](../cli_backup/index.md#backup) et [Sauvegarder avec Docker](../cli_backup/docker.md#backup-docker) dans Outils d’administration en ligne de commande : sauvegardes.

---

## ⬇️ La faire {: #make-it }

**Dans le terminal du serveur**, depuis le dossier contenant `docker-compose.yml` (Docker) ou depuis le dossier LibreFolio (installation sur l'hôte) :

```bash
# Docker: the archive appears in its own folder of ./LibreFolio-data/backups/ on the host
docker compose exec librefolio python dev.py backup create

# Host installation: the archive goes into its own folder of backups/ in the data directory
pipenv run ./dev.py backup create
```

La commande affiche le chemin de l'archive et son `SHA-256:`.

- 🗃️ Sans `--output`, l'archive reste sur le serveur, dans un dossier qui lui est propre à l'intérieur de `backups/` ([Sauvegardes conservées sur le serveur](kept.md#kept-backups)).
- 📁 `--output` (`-o`) copie l'archive dans un autre dossier qui existe déjà, ou sous un nom de votre choix ; rien ne reste dans `backups/`. Avec Docker, le chemin se trouve à l'intérieur du conteneur : utilisez un dossier monté depuis l'hôte.
- 🔒 Seul le propriétaire de l'archive peut la lire (`0600`) : avec Docker, l'utilisateur du conteneur.

---

## 🔐 Une sauvegarde sécurisée {: #secure-cli }

`--encrypt` crée une [sauvegarde sécurisée](secure.md#secure), `librefolio-backup-<date>-<time>.lfbk`, et demande le mot de passe deux fois au terminal :

```bash
docker compose exec librefolio python dev.py backup create --encrypt
```

Sans terminal, donnez le mot de passe de l'une de deux façons ; chacune rend la sauvegarde sécurisée à elle seule, avec ou sans `--encrypt` :

| Option | D'où vient le mot de passe |
| --- | --- |
| `--password-file FILE` | Un fichier contenant uniquement le mot de passe, comme un secret Docker ; les sauts de ligne à la fin ne comptent pas |
| `--password-stdin` | Une ligne de l'entrée standard, provenant d'un pipe ; au terminal, la commande le demande sans l'afficher |

- 🙈 Il n'existe pas de `--password` : tous les utilisateurs du serveur lisent les commandes en cours d'exécution (`ps`), et le shell les conserve dans son historique.
- 📏 Le mot de passe suit les règles de Paramètres › Administration › Sauvegarde : au moins 12 caractères, une lettre majuscule, une lettre minuscule, un chiffre et un symbole. Sinon, la commande s'arrête avant d'écrire quoi que ce soit : `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: min_length, digit)`.
- 🤖 Sans terminal (cron, script), `--encrypt` seul s'arrête : `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)`.

---

## 🐳 Le mot de passe comme secret Docker {: #docker-secret }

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

---

<nav class="lf-step-nav" markdown>
[← Vue d'ensemble](index.md){ .lf-step-nav__prev }
[2. Vérifier une sauvegarde →](check.md){ .lf-step-nav__next }
</nav>
