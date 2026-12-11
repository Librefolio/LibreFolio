# 🚦 Configuré ou à configurer {: #configured }

Le badge à côté du nom de chaque plugin indique s’il peut fonctionner :

- **Configuré** : chaque paramètre obligatoire possède une valeur que LibreFolio peut utiliser.
- **À configurer** : un paramètre obligatoire n’a aucune valeur utilisable — jamais défini, ou un secret qui ne peut plus être lu — ou une variable serveur qui définit l’un de ses paramètres n’est pas valide.

LibreFolio n’appelle jamais un plugin **À configurer** :

- ses prix ou ses taux de change ne sont pas mis à jour ;
- une recherche indique qu’il doit être configuré, avec un bouton [Configurer](configure.md) ;
- **Tester la configuration** échoue avec ❌ *Ce fournisseur doit être configuré avant utilisation*.

Certains plugins fournis avec LibreFolio ne nécessitent aucun paramètre et sont toujours **Configurés**, comme **JustETF** et
**Borsa Italiana**. D’autres restent **À configurer** jusqu’à ce que leur clé soit définie : **CoinGecko** (la clé API du
compte), **Banxico** (le jeton) et **BOK** (la clé API).

---

## ⚠️ Quand un paramètre pose problème {: #problems }

| Le paramètre indique | Ce qui s’est passé | Que faire |
|---|---|---|
| *La variable serveur … n’est pas valide : le plugin reste non configuré jusqu’à sa correction.* | La variable qui le définit contient une valeur que le paramètre refuse, ou désigne un fichier qui ne peut pas être lu. LibreFolio n’applique jamais de fallback vers une valeur enregistrée ni vers la valeur par défaut. Les administrateurs voient le nom de la variable | Un administrateur corrige la variable et redémarre LibreFolio |
| *La valeur enregistrée n’est plus valide : la valeur par défaut s’applique.* | Le plugin n’accepte plus la valeur enregistrée précédemment, par exemple après une mise à jour | Choisissez de nouveau une valeur et enregistrez-la, ou laissez-la : la valeur par défaut s’applique entre-temps |
| *Enregistré, mais la clé de cette instance ne peut pas le lire. Si un administrateur peut remettre l’ancienne clé, c’est la priorité ; sinon, saisissez-le de nouveau.* | Un secret enregistré ne peut plus être lu, car la clé de chiffrement de l’instance a changé. LibreFolio le conserve, mais ne l’utilise jamais | Si un administrateur peut encore remettre l’ancienne clé de l’instance, c’est la priorité ([pourquoi](../../../admin/configuration_secrets/instance_key.md#instance-key)). Sinon, saisissez de nouveau le secret et enregistrez-le ; pour un secret propre à l’instance, c’est un administrateur qui le fait |

---

## 🔗 Voir aussi {: #related }

- 🔐 **[Secrets](secrets.md)** — Une clé saisie de nouveau après le changement de la clé de l’instance
- 🔒 **[Défini par le serveur](personal-and-instance.md#set-by-the-server)** — Un paramètre qu’un administrateur donne avec une variable
