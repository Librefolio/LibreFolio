# 🗝️ Secrets enregistrés et clé d'instance {: #instance-key }

LibreFolio chiffre avec la **clé d'instance** les secrets que vous enregistrez dans l'application, comme la clé API d'une source de données. Seule cette clé peut les lire : lorsqu'une sauvegarde arrive sur une installation dotée d'une autre clé, ce qui compte est de savoir si la clé a voyagé avec les données.

---

## 🧳 Quelles sauvegardes transportent la clé {: #key-travels }

| Sauvegarde | La clé d'instance | Restaurée sur une installation dotée d'une autre clé |
| --- | --- | --- |
| [Sécurisée](secure.md#secure), clé générée par LibreFolio | Voyage avec les données | Les secrets sont rechiffrés avec la clé de l'installation qui la reçoit : rien à faire |
| En clair ; [scellée](../backup_sealed.md#sealed) ; sécurisée avec une clé issue de l'environnement (`LIBREFOLIO_INSTANCE_KEY`, `LIBREFOLIO_INSTANCE_KEY_FILE`) ou non utilisable | Ne voyage pas | Les secrets restent enregistrés mais illisibles ; LibreFolio n'utilise jamais une valeur erronée |

L'installation qui reçoit une sauvegarde conserve toujours sa propre clé : une restauration ne lit que celle que porte l'archive. Un secret illisible apparaît sous son plugin dans **Paramètres › Plugins** : *Enregistré, mais la clé de cette instance ne peut pas le lire. Si un administrateur peut remettre l'ancienne clé, c'est à faire d'abord ; sinon, saisissez-le à nouveau.*

!!! example "Un déménagement avec une sauvegarde en clair"

    Votre ancien serveur avait enregistré les clés API de deux fournisseurs de données. Vous restaurez une sauvegarde en clair sur un nouveau serveur : le rapport de restauration indique *2 clés enregistrées de fournisseurs de données ne peuvent pas être lues avec la clé de cette instance*. Remettez l'ancienne clé en place comme indiqué ci-dessous, et les deux fonctionnent à nouveau ; ne les saisissez à nouveau que si l'ancienne clé est perdue.

---

## 🔑 Remettre l'ancienne clé en place {: #old-key-back }

Faites-le **avant** que quiconque saisisse à nouveau un secret : un secret saisi sous la nouvelle clé devient illisible une fois l'ancienne remise en place.

1. Arrêtez LibreFolio.
2. **Sur le serveur, dans `secrets/` du répertoire de données** : placez votre copie de `secrets/instance.key` à la place du fichier généré. Ou, **dans `.env`**, rétablissez l'ancienne valeur de la variable (« La clé d'instance » dans [Variables d'environnement](../configuration/index.md)).
3. Redémarrez LibreFolio.

---

## 🔁 Conserver la clé de cette installation {: #keep-own-key }

Lorsque l'installation conserve sa propre clé, ou possède déjà des secrets chiffrés avec elle, fournissez plutôt l'ancienne clé à la restauration : **en ligne de commande**, restaurez avec `--instance-key-file` et votre copie de l'ancienne clé. La vérification rechiffre ces secrets avec la clé de cette installation ([La clé d'instance d'une autre installation](../cli_backup/instance_key.md#backup-restore-instance-key)).

??? info "🧾 Secrets de toute l'instance"

    Pour un secret enregistré dans les paramètres de toute l'instance, chaque démarrage journalise l'erreur *Stored plugin secrets that the instance key cannot read: …*, avec leur nombre, jusqu'à ce qu'ils soient saisis à nouveau ou que l'ancienne clé soit de retour. Aucun plugin livré avec LibreFolio n'en conserve aujourd'hui.
