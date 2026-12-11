# 🗝️ La clé d’instance d’une autre installation {: #backup-restore-instance-key }

**Où : terminal du serveur, dossier LibreFolio**, avec le fichier de clé en dehors du répertoire de données (Docker : un secret que seul root lit, [Sauvegarder avec Docker](docker.md#backup-docker)).

```bash
# A clear archive of another installation, with the instance key of that installation
pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip --instance-key-file ~/old-instance.key
```

Résultat : le contrôle rechiffre sur la copie les secrets de plugin enregistrés (comme la clé API d’une source de données) avec la clé de cette instance, qui reste telle quelle.

Cette option est nécessaire parce qu’une archive en clair exclut la clé d’instance, et une archive sécurisée dont la clé vient de l’environnement aussi : ses secrets enregistrés ne s’ouvrent qu’avec la clé de l’installation qui l’a créée. Cette option fonctionne avec ou sans `--dry-run`.

- 📁 Le rapport indique `Instance key: not included; given with --instance-key-file`, puis `Saved provider keys: <n> re-encrypted with this instance's key`.
- 📄 **Le fichier** : une copie du `secrets/instance.key` de l’ancienne installation, le fichier de son `LIBREFOLIO_INSTANCE_KEY_FILE` tel quel, ou la valeur de son `LIBREFOLIO_INSTANCE_KEY` écrite dans un fichier comme elle était dans la variable, espaces compris.
- ✂️ Seule une marque d’ordre des octets au début et les sauts de ligne à la fin sont retirés, comme pour `--password-file` : une clé qui fonctionnait comme variable fonctionne de la même manière dans le fichier.
- 🔑 Lu d’abord, en tant qu’utilisateur qui a lancé la commande, avant le changement vers le propriétaire du répertoire de données, comme `--password-file` : avec `docker compose exec`, un secret Docker que seul root lit fonctionne. Même règle que `--password-file`, « Un fichier auquel la commande peut faire confiance » dans [Une archive sécurisée](secure.md#backup-secure) : gardez-le en dehors du répertoire de données.
- 🙈 La clé n’est jamais affichée. Seule la ligne de commande l’accepte : l’interface web ne le fait pas, et une restauration depuis **Paramètres › Administration › Sauvegarde** compte ces secrets comme illisibles.
- ℹ️ Une archive avec sa propre clé est restaurée avec celle-ci, quel que soit le contenu du fichier : `ℹ️ The archive carries its own instance key: --instance-key-file is not used`.
- ⚠️ Une clé qui ne lit aucun secret enregistré n’est pas la clé de l’installation qui a créé la sauvegarde : `⚠️ The key given with --instance-key-file reads none of the saved provider keys: it is not the key of the instance this backup came from`, avant la ligne qui les compte.
- ⚠️ Si la clé de cette instance ne peut pas être utilisée, ou s’il n’y en a pas et que le contrôle ne peut pas la créer (`secrets/` non accessible en écriture), rien n’est rechiffré, quelle que soit la clé fournie : `⚠️ This instance's own key cannot be used, so nothing was re-encrypted with the key given: <problem>`.
    - `<problem>` est le `The instance key cannot be used: …` du journal de démarrage (voir [Contrôles de démarrage](../configuration_security/startup_checks.md#startup-checks)) ou, sans clé, `<path>: there is no instance key yet, and it could not be created`.
- ♻️ Les secrets déjà sous la clé de cette instance, comme dans une archive de cette même instance, restent tels quels.
- ❌ Elle sort avec `1`, avant de vérifier quoi que ce soit, lorsque le fichier ne donne pas la clé : `❌ instance key file: <path> does not exist (instance_key_unreadable)`. À la place de `does not exist`, le message peut dire :
    - `cannot be read (…)`, `is empty or blank`, `is not UTF-8 text`, `is not a regular file` ;
    - `is larger than 65536 bytes, too large for a secret` ;
    - `goes through a link inside the data directory: give the file itself, from outside it`.
- ❌ Une clé de moins de 32 caractères l’arrête avant que la copie ne soit faite : `❌ The instance key given is too short: an instance key has at least 32 characters (instance_key_invalid)`.
