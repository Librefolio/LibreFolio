# 🔐 Secrets {: #secrets }

Certains paramètres sont des secrets, comme une clé API. Un secret est en écriture seule :

- **Saisissez-le, puis cliquez sur Enregistrer.** Ce que vous avez saisi est envoyé une fois, puis retiré de la page : à partir de là, le paramètre affiche seulement *Défini le* avec la date et l’heure de son enregistrement, jamais le secret lui-même, pas même pour vous.
- Le champ est marqué comme nouveau mot de passe, afin que le navigateur ne le remplisse pas avec l’un de vos mots de passe enregistrés.
- **Remplacer** ouvre le champ pour une nouvelle valeur ; **Annuler** conserve celle qui est enregistrée.
- **Effacer** supprime le secret lorsque vous cliquez sur **Enregistrer** (*Il sera supprimé lors de l’enregistrement.*) ; **Annuler la suppression** le conserve.

Les utilisateurs qui ne sont pas administrateurs voient un secret propre à l’instance sous la forme *Défini le …* (*Défini* lorsque le [serveur le définit](personal-and-instance.md#set-by-the-server)) ou *Non défini*, et rien d’autre. LibreFolio conserve un secret enregistré sous forme chiffrée : consultez [Secrets enregistrés et clé de l’instance](../../../admin/configuration_secrets/plugin_settings.md#plugin-secrets).

---

## 🔗 Voir aussi {: #related }

- 🚦 **[Quand un paramètre pose problème](status.md#problems)** — Un secret enregistré que la clé de l’instance ne peut pas lire
- 🔑 **[Obtenir et définir la clé CoinGecko](../coingecko-key.md)** — Un exemple : la clé d’un compte partagé
