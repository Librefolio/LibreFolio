# 🧾 Un plugin, un formulaire {: #form }

Chaque plugin possède son propre formulaire : son icône et son nom (une pièce de puzzle lorsque le plugin n’a pas d’icône), un [badge](status.md#configured) qui indique s’il peut fonctionner, puis ses paramètres. Chaque paramètre affiche son nom, un **\*** rouge lorsqu’il est obligatoire, à qui il appartient — **Personnel** ou **Toute l’instance** — et ce qu’il fait.

- Modifiez ce qui est nécessaire, puis cliquez sur **Enregistrer** en bas du formulaire de ce plugin : chaque plugin est enregistré séparément. **Abandonner** rejette les modifications que vous n’avez pas enregistrées.
- **Enregistrer** conserve toutes les modifications du plugin, ou aucune : lorsqu’une modification est refusée, rien n’est enregistré, et le paramètre en cause indique pourquoi.
- Avant d’enregistrer, LibreFolio vérifie ce que vous avez saisi par rapport aux règles du plugin — un nombre, un nombre entier, un minimum ou un maximum, une longueur, l’une des options — et indique sous le paramètre ce qui ne va pas, par exemple *Au moins 8 caractères*. **Enregistrer** reste désactivé jusqu’à correction.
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

Une fois que vous avez enregistré une valeur qui vous est propre dans un paramètre que vous pouvez modifier, **Utiliser la valeur par défaut** apparaît en dessous. Cela supprime la valeur enregistrée lorsque vous cliquez sur **Enregistrer**, et le paramètre revient à la valeur par défaut du plugin : *La valeur enregistrée sera supprimée lors de l’enregistrement : la valeur par défaut s’applique.*, avec **Annuler la suppression**. Vider un champ texte qui affiche une valeur enregistrée produit le même effet. Un secret n’a pas de valeur par défaut : **Effacer** le supprime ([Secrets](secrets.md#secrets)).
