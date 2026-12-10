# 🗝️ Secrets enregistrés et clé de l'instance {: #instance-key }

🗝️ **Secrets enregistrés et clé d'instance.** Ce que LibreFolio a chiffré avec la clé d'instance, comme la clé API d'une source de données enregistrée dans l'application, ne peut être lu qu'avec cette clé :

| Sauvegarde | La clé d'instance | Restaurée sur une installation disposant d'une autre clé |
| --- | --- | --- |
| [Sécurisée](secure.md#secure), clé générée par LibreFolio | Voyage avec les données | Les secrets sont rechiffrés avec la clé de l'installation qui la reçoit : rien à faire |
| En clair ; [scellée](../backup_sealed.md#sealed) ; sécurisée avec une clé issue de l'environnement (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) ou inutilisable | Reste à l'écart | Les secrets restent enregistrés mais illisibles ; LibreFolio n'utilise jamais une valeur erronée. **Paramètres › Plugins** indique sous chacun d'eux *Enregistré, mais la clé de cette instance ne peut pas le lire. Si un administrateur peut remettre l'ancienne clé, c'est à faire d'abord ; sinon, saisissez-le à nouveau.* |

Si vous avez encore l'ancienne clé, remettez-la en place **avant** que quiconque saisisse à nouveau un secret : un secret saisi avec la nouvelle clé deviendrait illisible dès que l'ancienne sera rétablie. Ne saisissez à nouveau les secrets que si l'ancienne clé est perdue.

1. Arrêtez LibreFolio.
2. **Sur le serveur, dans `secrets/` du répertoire de données** : placez votre copie de `secrets/instance.key` à la place de celle qui a été générée. Ou, **dans `.env`**, redéfinissez l'ancienne valeur de la variable (« La clé d'instance » dans [Variables d'environnement](../configuration/index.md)).
3. Redémarrez LibreFolio.

Si l'installation conserve sa propre clé, ou si ses secrets sont déjà chiffrés avec sa clé, elle utilise l'ancienne clé lors de la restauration : **depuis la ligne de commande**, restaurez avec `--instance-key-file` et votre copie de l'ancienne clé ; la vérification rechiffre ces secrets avec la clé de cette installation ([La clé d’instance d’une autre installation](../cli_backup/instance_key.md#backup-restore-instance-key)).

Pour les paramètres de toute l'instance, chaque démarrage journalise l'erreur *Secrets de plugin enregistrés que la clé d'instance ne peut pas lire : …*, avec leur nombre, jusqu'à ce qu'ils soient saisis à nouveau ou que l'ancienne clé soit rétablie. Aucun plugin livré avec LibreFolio n'en conserve aujourd'hui.
