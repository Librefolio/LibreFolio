# 🗄️ Caches du serveur {: #server-caches }

LibreFolio conserve en mémoire les réponses récentes des fournisseurs et les résultats calculés.

**Où :** **Paramètres globaux › Mémoire › État des caches**, à la fin de la catégorie. Le panneau liste chaque cache avec **Taille / Max** et **TTL** (combien de temps une entrée est conservée). Cliquez sur un en-tête de colonne pour trier ; **Rafraîchir** met à jour les nombres.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="cache-panel" alt="Le panneau État du cache : chaque cache avec sa taille par rapport à son maximum, sa durée de vie et un bouton Vider, sous Actualiser et Tout vider">
</div>

Le panneau affiche ses nombres même lorsque l'onglet est verrouillé. Une fois l'onglet déverrouillé, **Vider** vide un cache et **Tout vider** les vide tous, pour forcer des données fraîches sans redémarrage. Un redémarrage vide aussi tous les caches.

!!! warning "Vider un cache ralentit la prochaine récupération"

    Les deux actions demandent d'abord une confirmation. Après un vidage, la prochaine requête pour ces données repart vers les fournisseurs : attendez-vous à un ralentissement semblable à un redémarrage du serveur jusqu'à ce que les caches se remplissent à nouveau.

??? note "🧵 Plusieurs workers — lorsque le serveur fonctionne avec `--workers`"

    Chaque processus worker possède ses propres caches. Le panneau affiche et vide ceux du worker qui a répondu ; redémarrez le serveur pour les vider tous.
