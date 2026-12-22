# 🔏 Une archive scellée {: #backup-sealed }

Une archive scellée est un `.tar` dont le mot de passe est généré par LibreFolio et chiffré pour une ou deux clés publiques age : seule la clé privée correspondante l’ouvre, le serveur qui l’a créée ne le peut pas.

Elle est conçue pour les sauvegardes qui tournent seules, par exemple chaque nuit depuis cron. Ce qu’elle contient, comment conserver et changer la clé : [Sauvegardes scellées](../backup_sealed.md#sealed).

1. **Sur un de vos ordinateurs, pas sur le serveur** : la clé privée ne doit pas rester sur le serveur.

    ```bash
    # A key pair: the private key into a file of its own (0600, never over a file), the public key printed
    pipenv run ./dev.py backup keygen --identity-file ~/librefolio-backup-key.txt
    ```

    Résultat : la clé privée au format de `age-keygen` (`# created:`, `# public key: age1…`, puis `AGE-SECRET-KEY-1…`), lisible par son propriétaire uniquement, jamais par-dessus un fichier existant (`❌ <path> already exists: a key file is never written over`) ; puis `🔑 Public key, for --recipient or LIBREFOLIO_BACKUP_RECIPIENTS:` et la ligne `age1…`.

2. **Terminal du serveur, dossier LibreFolio** (Docker : `docker compose exec -T librefolio python dev.py backup create --sealed`).

    ```bash
    # A sealed archive for that public key (twice --recipient while a key is being changed)
    pipenv run ./dev.py backup create --recipient age1…

    # The same, for the keys of LIBREFOLIO_BACKUP_RECIPIENTS
    pipenv run ./dev.py backup create --sealed
    ```

    Résultat : `librefolio-backup-20261015-121500.tar`, avec les règles habituelles de `-o` et des noms ; après les phases d’une archive sécurisée, `… sealing`, puis `🔏 Sealed for 1 key: only the matching private key opens its password, and this server cannot.`

3. **Là où se trouve la clé privée** : vérifiez l’archive, restaurez-la ou déchiffrez-la avec `--identity-file`.

    ```bash
    # Check, restore or decrypt it where the private key is
    pipenv run ./dev.py backup inspect librefolio-backup-<date>-<time>.tar --identity-file ~/librefolio-backup-key.txt
    pipenv run ./dev.py backup restore librefolio-backup-<date>-<time>.tar --identity-file ~/librefolio-backup-key.txt --dry-run
    pipenv run ./dev.py backup decrypt librefolio-backup-<date>-<time>.tar --identity-file ~/librefolio-backup-key.txt -o backup.zip
    ```

    Résultat : `🔏 Sealed backup <path>: its password opened with <key file>`, puis la commande continue comme pour une archive sécurisée avec son mot de passe.

---

## ⚙️ Options {: #sealed-options }

### `--recipient age1…` {: #sealed-recipient }

Scelle pour cette clé ; deux fois pour deux clés, pendant un changement de clé.

**Valeur par défaut** : aucune.

### `--sealed` {: #sealed-sealed }

Scelle pour les clés de [`LIBREFOLIO_BACKUP_RECIPIENTS`](../configuration/backup_space.md#librefolio-backup-recipients) ; sans `--recipient`.

**Valeur par défaut** : désactivé.

### `--identity-file FILE` {: #sealed-identity }

Ouvre un `.tar` pour `inspect`, `restore` et `decrypt` : un fichier de clé tel que l’écrit `age-keygen`, lu avant tout changement d’utilisateur, comme `--password-file` : un secret Docker fonctionne.

**Valeur par défaut** : aucune : un `.tar` sans elle s’arrête avec `sealed_backup_needs_key`.

---

## 💡 Bon à savoir {: #sealed-good-to-know }

- 🔑 **Aucun mot de passe à fournir** : `--sealed` et `--recipient` s’utilisent sans `--encrypt`, `--password-file` et `--password-stdin`, sinon la commande s’arrête avant que quoi que ce soit ne soit écrit. Elle n’a pas besoin de terminal : elle s’exécute depuis cron telle quelle.
- 🗝️ **Jamais la clé d’instance**, même pas une clé générée par LibreFolio : contrairement à une [archive sécurisée](secure.md#backup-secure), une archive scellée exclut `secrets/instance.key`.
- 💽 **Espace** : le scellement écrit le `.tar` à côté du `.lfbk`, donc le [dossier de travail](../filesystem.md#work-folder) a de nouveau besoin de la taille du `.lfbk`, plus 64 Mo, sinon `backup_no_space`.
- 🔓 **Comment elle s’ouvre** : la commande vérifie le `.tar` et son manifeste, ouvre le mot de passe avec la clé, le vérifie par rapport à `backup.lfbk`, puis copie `backup.lfbk` dans un dossier privé du dossier temporaire du système, supprimé à la fin.
- ❌ Un `.tar` sans `--identity-file` s’arrête avec `sealed_backup_needs_key` ; `--identity-file` avec toute autre archive avec `❌ --identity-file opens a sealed backup (.tar) only: <path> is not one`.
- 🧾 **Les refus**, à la fin du message. Chaque message, avec quoi faire : [Créer ou ouvrir une sauvegarde scellée](../backup_moving.md#sealed-problems).

    | Code | Pourquoi |
    | --- | --- |
    | `sealed_identity_invalid` | Le fichier ne contient aucune clé age, ou ne peut pas être lu |
    | `sealed_no_identity` | Aucune clé du fichier n’ouvre le mot de passe |
    | `sealed_tar_invalid` | Il ne contient pas les trois fichiers d’une archive scellée, dans l’ordre, comme fichiers ustar simples |
    | `sealed_manifest_invalid` | Son `manifest.json` ne la décrit pas |
    | `sealed_password_invalid` | Ce que la clé a ouvert n’est pas un mot de passe écrit par LibreFolio |
    | `wrong_password` | Comme pour une archive sécurisée : le mot de passe n’ouvre pas `backup.lfbk` |
    | `envelope_damaged` | Comme pour une archive sécurisée : `backup.lfbk` est endommagé |
