# 🧾 Un plugin, un formulaire {: #form }

Chaque plugin possède son propre formulaire, enregistré séparément : modifiez ce qui est nécessaire, puis cliquez sur
**Enregistrer** en bas de ce formulaire.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugin-group-coingecko"
         alt="Le formulaire du compte CoinGecko : son icône et son nom, un badge À configurer, un champ Clé API marqué obligatoire et Toute l'instance, une liste Formule sur Demo (gratuit), le bloc Appels avec cinq cases, et les boutons Abandonner et Enregistrer">
</div>

À côté de son nom, le [badge](status.md) indique si le plugin peut fonctionner. Chaque paramètre indique s’il est obligatoire
(un **\*** rouge) et [à qui il appartient](personal-and-instance.md), **Personnel** ou **Toute l’instance** ; un plugin sans
icône affiche une pièce de puzzle.

---

## 💾 Enregistrer ou abandonner {: #save }

- **Enregistrer** conserve toutes les modifications du plugin, ou aucune : lorsqu’une modification est refusée, rien n’est enregistré, et le paramètre en cause indique pourquoi.
- **Abandonner** rejette les modifications que vous n’avez pas enregistrées.
- Avant d’enregistrer, LibreFolio vérifie chaque valeur par rapport aux règles du plugin (un nombre, un minimum, une longueur, l’une des options) et indique sous le paramètre ce qui ne va pas, par exemple *Au moins 8 caractères*. **Enregistrer** reste désactivé jusqu’à correction.
- Une modification enregistrée s’affiche dans le paramètre lui-même, sans message. Un plugin dont vous ne pouvez pas modifier les paramètres n’a aucun bouton.

??? note "💬 Quand un enregistrement échoue"

    | Message | Ce qui s’est passé |
    |---|---|
    | *Rien n’a été enregistré : vérifiez les paramètres ci-dessous.* | Un paramètre a été refusé. En dessous : *La valeur n’est pas valide pour ce paramètre.*, *Seul un administrateur peut modifier ce paramètre.*, *Une variable serveur le définit : il ne peut pas être modifié ici.* ou *Ce paramètre n’existe plus : rechargez la page.* |
    | *Ces paramètres ont changé entre-temps : ils ont été rechargés, enregistrez de nouveau.* | Quelqu’un a enregistré les mêmes paramètres au même moment : rien de ce que vous avez saisi n’a été enregistré. Vérifiez les valeurs affichées, puis enregistrez de nouveau. |
    | *Les secrets ne peuvent pas être enregistrés : la clé de cette instance ne peut pas être utilisée (voir les vérifications de configuration).* | Rien n’a été enregistré : un secret ne peut pas être chiffré. Un administrateur trouve la cause dans les [vérifications au démarrage](../../../admin/configuration_security/startup_checks.md#startup-checks). |
    | *Les paramètres n’ont pas pu être enregistrés.* | Aucune réponse du serveur : réessayez. |

---

## ↩️ Revenir à la valeur par défaut {: #use-the-default }

Une fois que vous avez enregistré une valeur qui vous est propre, **Utiliser la valeur par défaut** apparaît sous le paramètre :

1. Cliquez sur **Utiliser la valeur par défaut**. Le paramètre indique *La valeur enregistrée sera supprimée lors de l’enregistrement : la valeur par défaut s’applique.* ; **Annuler la suppression** conserve votre valeur.
2. Cliquez sur **Enregistrer** : la valeur enregistrée est supprimée, et la valeur par défaut du plugin s’applique.

Vider un champ texte qui affiche une valeur enregistrée produit le même effet. Un secret n’a pas de valeur par défaut : **Effacer** le supprime ([Secrets](secrets.md)).

---

## 🔗 Voir aussi {: #related }

- 🧩 **[Paramètres des plugins](index.md)** — L’onglet, son menu et sa recherche
- 🚦 **[Configuré ou à configurer](status.md)** — Le badge, et ce que dit un paramètre qui pose problème
