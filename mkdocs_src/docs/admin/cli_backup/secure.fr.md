# 🔐 Une archive sécurisée {: #backup-secure }

**Où : terminal du serveur, dossier LibreFolio** (Docker, depuis cron : `-T` et un secret, [Sauvegarder avec Docker](docker.md#backup-docker)).

```bash
# The password is asked twice at the terminal
pipenv run ./dev.py backup create --encrypt

# The password read from a file that holds it alone (with Docker, a secret: /run/secrets/…)
pipenv run ./dev.py backup create --password-file ~/.librefolio-backup-password

# The password read from the standard input, such as from a password manager
pass show librefolio/backup | pipenv run ./dev.py backup create --password-stdin
```

Résultat : `librefolio-backup-20261015-121500.lfbk`, le zip que `backup create` écrit sans mot de passe, chiffré avec le vôtre.

```mermaid
flowchart LR
    Z["Le zip de<br/>backup create"] --> E["Chiffré avec<br/>votre mot de passe"]
    E --> L[".lfbk"]
    L -- backup decrypt --> Z2["Le zip à nouveau"]
    L -- backup restore --> R["Restauré tel quel"]
```

Le mot de passe est le seul chemin d’un `.lfbk` vers son zip : un mot de passe perdu ne peut pas être récupéré.

Seul ce mot de passe l’ouvre, et LibreFolio ne récupère pas un mot de passe perdu : la commande se termine comme une sauvegarde normale, avec le rappel `🔐 Encrypted with your password: only that password opens it, and LibreFolio cannot recover a lost one.` Ce qu’elle protège et ce qu’elle ne protège pas : [Sauvegardes sécurisées](../backup_restore/secure.md#secure).

---

## 🔑 D’où vient le mot de passe {: #secure-password }

Jamais de la ligne de commande, que chaque utilisateur du serveur peut lire (`ps`) et que le shell conserve dans son historique. Il n’existe pas de `--password`, et les options de mot de passe n’ont pas de forme abrégée.

### `--encrypt` {: #secure-encrypt }

Le mot de passe est saisi au terminal, deux fois.

**Valeur par défaut** : désactivé : sans l’une de ces trois options, `backup create` écrit un zip.

### `--password-file FILE` {: #secure-password-file }

Le texte du fichier, sans la marque d’ordre des octets au début ni les sauts de ligne à la fin, comme pour les [Secrets dans les fichiers](../configuration_secrets/secrets.md#secret-files) : un fichier contenant le mot de passe seul, par exemple un secret Docker.

**Valeur par défaut** : désactivé. Un chemin relatif part de la racine du projet.

### `--password-stdin` {: #secure-password-stdin }

Une ligne de l’entrée standard, sans son saut de ligne, par exemple depuis un tube.

**Valeur par défaut** : désactivé. Au terminal, il est demandé comme sans l’option, masqué, deux fois pour `create` : saisi là comme une ligne, il serait visible.

`--password-file` et `--password-stdin` s’excluent mutuellement, et l’une ou l’autre rend l’archive sécurisée sans `--encrypt`.

---

## 💡 Bon à savoir {: #secure-good-to-know }

- 📄 **Un fichier auquel la commande peut faire confiance.** Le fichier de `--password-file`, comme celui de `--instance-key-file` ([La clé d’instance d’une autre installation](instance_key.md#backup-restore-instance-key)), doit être un fichier régulier.
    - Un FIFO, un dossier ou un périphérique est refusé immédiatement, sans être lu : `❌ password file: <path> is not a regular file (password_unreadable)`.
    - En root, par exemple avec `docker compose exec`, un chemin qui passe par un lien à l’intérieur du répertoire de données est aussi refusé (l’utilisateur de LibreFolio pourrait le faire pointer vers un fichier que seul root lit) : `❌ password file: <path> goes through a link inside the data directory: give the file itself, from outside it (password_unreadable)`.
    - Un lien ailleurs est suivi, comme le sont les secrets Kubernetes ; les secrets Docker et Compose sont de simples fichiers.
    - Pour `--instance-key-file`, les mêmes lignes commencent par `instance key file:` et se terminent par `(instance_key_unreadable)`.
- 📏 **Les règles** : comme pour un mot de passe de compte, au moins 12 caractères avec une lettre majuscule, une lettre minuscule, un chiffre et un symbole (classes comptées en Unicode comme pour les comptes), au plus 1024. Vérifié avant le début de la sauvegarde : si un mot de passe enfreint l’une de ces règles, rien n’est écrit.
- 🗝️ **La clé d’instance** : `secrets/instance.key` est dans l’archive lorsque LibreFolio a généré la clé et peut l’utiliser ; jamais une clé issue de `LIBREFOLIO_INSTANCE_KEY` ou `LIBREFOLIO_INSTANCE_KEY_FILE`.
- ⚠️ Une clé générée qui ne peut pas être utilisée (endommagée, hors d’atteinte, de plus de 4096 octets, plus longue qu’une restauration ne relit) est laissée de côté avec `⚠️ The instance key cannot be used: the secure backup was made without it, so saved provider keys must be entered again after a restore` ; l’archive est écrite malgré tout.
- 💽 **Espace** : le chiffrement (`… encrypting`, après les phases habituelles) écrit le `.lfbk` à côté du zip dans le [dossier de travail](../filesystem.md#work-folder) : la taille du zip y est nécessaire de nouveau, plus 64 Mo, sinon `❌ Backup failed (backup_no_space): not enough free space`.
- 🧹 Le zip est supprimé une fois chiffré, ou si la sauvegarde échoue. Après une interruption brutale (coupure de courant, `kill -9`), le démarrage suivant de LibreFolio termine cette sauvegarde comme interrompue et vide son dossier de travail, zip et copie de la base de données compris.

??? note "❌ Erreurs de mot de passe — ce que signifient les messages"

    Rien n’est écrit, code de sortie `1`.

    - `❌ A password is needed: give it with --password-file or --password-stdin, or run the command at a terminal (password_required)` : `--encrypt` sans terminal où demander, par exemple dans cron. Mot de passe vide saisi au terminal : `❌ No password was typed (password_required)` ; ligne vide via un tube avec `--password-stdin` : `❌ The standard input carried no password (password_required)`.
    - `❌ The two passwords differ (password_mismatch)`.
    - `❌ The password of a backup needs at least 12 characters, with an uppercase and a lowercase letter, a digit and a symbol (password_too_weak: <rules>)` : les codes des règles enfreintes, dans cet ordre : `min_length`, `uppercase`, `lowercase`, `digit`, `special`.
    - `❌ The password is longer than 1024 characters (password_too_long)`.
    - `❌ password file: <path> does not exist (password_unreadable)`, ou `cannot be read (…)`, `is empty or blank`, `is not UTF-8 text`, `is larger than 65536 bytes, too large for a secret`, `is not a regular file`, `goes through a link inside the data directory: give the file itself, from outside it` (« Un fichier auquel la commande peut faire confiance » ci-dessus).

    Les deux options de mot de passe ensemble, ou une option qui n’existe pas comme `--password`, arrêtent la commande avant qu’elle ne démarre, avec la ligne d’utilisation et le code de sortie `2`.

## 🔓 Déchiffrer une archive sécurisée {: #backup-decrypt }

**Où : n’importe quelle installation**, serveur en cours d’exécution ou arrêté ; elle n’a pas besoin de répertoire de données. Docker : [dans le conteneur](docker.md#backup-docker), avec `-o` là où l’utilisateur du serveur peut écrire.

```bash
# The zip inside a secure archive, to use it by hand
pipenv run ./dev.py backup decrypt /mnt/nas/librefolio/librefolio-backup-20261015-121500.lfbk -o /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip
```

Résultat : le zip contenu dans l’[archive sécurisée](#backup-secure), celui que `backup create` écrit sans mot de passe, avec `secrets/instance.key` si l’archive sécurisée contient la clé.

- ✅ Elle se termine par `✅ Decrypted: <path> (<size>)` et `🔒 It holds every user's data in clear: keep it private, and remove it once used.` ; avec la clé d’instance, une dernière ligne : `🔑 It also holds the instance key: with it, every saved provider key can be read.`
- ♻️ `inspect` et `restore` prennent ce zip comme n’importe quel autre, et sa clé rechiffre encore les secrets enregistrés. Pour restaurer une archive sécurisée, ce zip n’est pas nécessaire : `backup restore` prend le `.lfbk` tel quel.
- 🔒 Le zip contient les données de chaque utilisateur en clair, et seul son propriétaire le lit (`0600`) : l’utilisateur qui a lancé la commande, ou l’utilisateur du serveur lorsque la commande a changé pour celui-ci.
- 👤 Lorsqu’il existe un répertoire de données et que vous l’exécutez en root, par exemple avec `docker compose exec`, elle lit d’abord `--password-file` en root (un secret Docker root fonctionne), puis passe au propriétaire du répertoire de données, comme le font les autres commandes.
- 📂 Le zip appartient donc à l’utilisateur du serveur, et `-o` doit être accessible en écriture à cet utilisateur ([Sauvegarder avec Docker](docker.md#backup-docker)). Si elle ne peut pas changer d’utilisateur, elle s’arrête avant de lire l’archive ou de demander le mot de passe : `❌ cannot switch to the owner of <path> (<uid>:<gid>): <reason>. Run the command as that user.`
- ❌ Elle sort avec `1` lorsque :
    - elle ne peut pas lire le fichier, par exemple un fichier que seul root lit une fois passé à l’utilisateur du serveur : `❌ Cannot read <path>: <reason> (archive_unreadable)`, avant le mot de passe ;
    - le fichier n’est pas une archive sécurisée : `❌ <path> is not a secure backup: a plain .zip needs no decrypting (not_an_envelope)` ;
    - le mot de passe ne l’ouvre pas (`wrong_password`), elle est endommagée (`envelope_damaged` : rien ne reste à `-o`) ou provient d’une version plus récente de LibreFolio (`envelope_unsupported`) ;
    - elle ne peut pas écrire à `-o` : `❌ Cannot write <path>: <reason>`, une fois le mot de passe donné ; rien n’y reste.

### `-o`, `--output FILE` {: #decrypt-output }

Le fichier du zip, qui ne doit pas encore exister. Un fichier existant est refusé avant le mot de passe, `❌ <path> already exists: choose another name`, rien n’est écrit.

**Valeur par défaut** : aucune, l’option est obligatoire. Un chemin relatif part de la racine du projet, comme avec `create`.

### `--password-file FILE`, `--password-stdin` {: #decrypt-password }

Le mot de passe, depuis un fichier ou depuis l’entrée standard ([D’où vient le mot de passe](#secure-password)).

**Valeur par défaut** : demandé une fois au terminal.

### `--identity-file FILE` {: #decrypt-identity }

La clé privée d’une [archive scellée](sealed.md#backup-sealed).

**Valeur par défaut** : aucune.
