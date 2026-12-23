# 🐳 Sauvegarder avec Docker {: #backup-docker }

**Où : terminal du serveur, dossier de `docker-compose.yml`.** La commande s’exécute dans le conteneur, où le répertoire de données est `/app/backend/data/prod-docker`.

```bash
# Écrivez une archive : sur l’hôte, elle apparaît dans son propre dossier de ./LibreFolio-data/backups/
docker compose exec librefolio python dev.py backup create

# Contrôlez-la, avec son chemin dans le conteneur
docker compose exec librefolio python dev.py backup inspect /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# Essayez sa restauration sur une copie : l’instance reste telle quelle
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip --dry-run

# Restaurez-la : le même contrôle, puis tapez « restore » pour confirmer. LibreFolio redémarre et l’applique
docker compose exec librefolio python dev.py backup restore /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.zip

# Voyez comment s’est passée la dernière restauration, chaque fois que vous en avez besoin
docker compose exec librefolio python dev.py backup pending
```

Résultat : comme sur l’hôte ; l’archive de `backup create` se trouve dans un dossier qui lui est propre, comme `/app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/`, soit `./LibreFolio-data/backups/` sur l’hôte.

- 👤 `docker compose exec` s’exécute en root : la commande passe au propriétaire du répertoire de données, `backup decrypt` compris, et ce qu’elle écrit appartient à l’utilisateur du serveur.
- 🛑 Si elle ne peut pas changer d’utilisateur, elle s’arrête et vous demande de l’exécuter en tant que cet utilisateur : `docker compose exec --user <uid>:<gid> librefolio python dev.py backup create`, avec les numéros du message.
- 📂 `-o` et les archives de `inspect` et `restore` sont des chemins à l’intérieur du conteneur. Une archive qui se trouve sur l’hôte : copiez-la d’abord dans `LibreFolio-data/`, par exemple dans `LibreFolio-data/backups/`.
- 💾 Une archive à écrire en dehors de `LibreFolio-data/backups/` : un dossier monté depuis l’hôte, accessible en écriture à l’utilisateur du serveur ; partout ailleurs, elle reste dans le conteneur et est perdue lorsque le conteneur est recréé.
- 🔑 `restore` et `decrypt` lisent l’archive en tant qu’utilisateur du serveur : une archive écrite par `backup create` convient, une archive que vous avez copiée doit être lisible par cet utilisateur, sinon `archive_unreadable`. Avec l’image officielle, `sudo chown 1000:1000 <archive>` sur l’hôte.
- ⌨️ `docker compose exec` donne à la commande un terminal où demander. Sans terminal, par exemple `docker compose exec -T` dans un script, ajoutez `--yes`.
- 🔐 [Archive sécurisée](secure.md#backup-secure) : `--encrypt` demande le mot de passe sur ce terminal. Avec `-T`, par exemple depuis cron, utilisez `--password-file` et un secret Docker, comme `/run/secrets/backup_password` : [l’exemple](../backup_restore/create_cli.md#command-line) dans Sauvegarde, restauration et déplacement de votre instance montre les lignes à ajouter à `docker-compose.yml`.
- 🔓 Le zip de `backup decrypt` appartient à l’utilisateur du serveur : donnez-lui un `-o` que cet utilisateur peut écrire, dans `LibreFolio-data/backups/` ou dans un dossier monté depuis l’hôte. Par exemple :

    ```bash
    docker compose exec librefolio python dev.py backup decrypt /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500-cli-1a2b3c4d/librefolio-backup-20261015-121500.lfbk -o /app/backend/data/prod-docker/backups/librefolio-backup-20261015-121500.zip
    ```

- 🔏 [Archive scellée](sealed.md#backup-sealed), sans terminal : `docker compose exec -T librefolio python dev.py backup create --sealed` lit `LIBREFOLIO_BACKUP_RECIPIENTS` dans l’environnement du conteneur, que `env_file: .env` remplit ; après une modification de `.env`, `docker compose up -d` recrée le conteneur.
- 🗝️ Pour en ouvrir une dans le conteneur, donnez à `--identity-file` un chemin à l’intérieur ; mieux, ouvrez-la sur votre ordinateur, là où se trouve la clé privée ([Ouvrir une sauvegarde scellée](../backup_sealed.md#sealed-open)).
- 🔁 Après un premier démarrage qui échoue sur les données restaurées, le conteneur redémarre tout seul (`restart: unless-stopped`, dans les deux fichiers compose fournis par LibreFolio), et ce démarrage remet les données comme elles étaient, depuis la sauvegarde de sécurité.
- ♻️ Une restauration qui attend le prochain démarrage garde sa copie vérifiée à l’intérieur du conteneur : appliquez-la avec `docker compose restart librefolio`, jamais avec `docker compose down` ni avec un `up -d` qui recrée le conteneur.
- 🔒 Sur l’hôte, les archives appartiennent à l’utilisateur du conteneur, et seul cet utilisateur les lit : avec un autre utilisateur de l’hôte, copiez-les avec `sudo cp -a`.
- 💻 Depuis une copie des sources, `./dev.py docker exec backup create` fait la même chose.
