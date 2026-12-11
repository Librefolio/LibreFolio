# 👥 Paramètres personnels et propres à l’instance {: #personal-and-instance }

À côté de son nom, chaque paramètre indique à qui il appartient :

| | **Personnel** | **Toute l’instance** |
|---|---|---|
| **Sa valeur** | La vôtre : chaque utilisateur a la sienne | Une seule pour tout le monde sur ce LibreFolio |
| **Qui le modifie** | Vous | Un administrateur |
| **Qui le voit** | Vous seul : pas même un administrateur | Tout le monde ; les utilisateurs qui ne sont pas administrateurs le voient en lecture seule, avec *Seul un administrateur peut le modifier.* D’un secret, ils voient seulement s’il est défini |
| **Ce qu’il change** | Ce que LibreFolio fait pour vous seul : vos recherches et les vérifications de fournisseur de la boîte de dialogue d’actif, comme **Tester la configuration** | Tout ce que fait le plugin, prix et taux de change inclus |

Les prix, les historiques de prix et les taux de change sont partagés par tout le monde ; ils ne dépendent donc jamais du choix d’un seul utilisateur : pour eux, un paramètre personnel prend toujours la valeur par défaut du plugin.

!!! info "🛡️ Pour les administrateurs"

    Vous modifiez ici les paramètres propres à l’instance, comme tout le monde modifie ses paramètres personnels. Un
    paramètre propre à l’instance peut aussi être fourni par la configuration du serveur : consultez
    [Défini par le serveur](#set-by-the-server) et [Paramètres des plugins](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)
    dans le manuel des administrateurs pour les variables.

---

## 🔒 Défini par le serveur {: #set-by-the-server }

Un administrateur peut aussi fournir un paramètre propre à l’instance via la configuration du serveur, avec une variable d’environnement. Personne ne peut alors le modifier ici, pas même un administrateur.

Le paramètre affiche sa valeur en lecture seule, un secret uniquement comme *Défini*, avec :material-lock-outline: *Défini par le serveur*. Les administrateurs voient aussi le nom de la variable, affiché après *Défini par la variable serveur*.

Pour modifier un tel paramètre, un administrateur change la variable et redémarre LibreFolio : consultez [Une variable verrouille le paramètre](../../../admin/configuration_secrets/plugin_settings.md#plugin-variable-lock).

---

## 🔗 Voir aussi {: #related }

- 🔐 **[Secrets](secrets.md)** — Ce qu’un utilisateur non administrateur voit d’un secret propre à l’instance
- 🛠️ **[Paramètres des plugins pour les administrateurs](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Les variables du serveur
