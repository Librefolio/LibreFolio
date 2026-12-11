# 🧩 Diagnostics des plugins

La section dépliable **Diagnostics des plugins** indique l'état des registres de plugins — **Actifs**
(fournisseurs de prix), **Enrichisseurs**, **FX** (fournisseurs de taux de change), **BRIM** (importateurs de courtiers), **Signaux**
(indicateurs) et **Risque** (analyses des risques) — et, en dessous, celui des **Outils**.

Chaque registre est soit marqué **Tout est chargé** (en vert), soit liste les **plugins dont l'import a échoué** (en rouge), avec le nom du fichier et l'erreur sous-jacente. Si un fournisseur, un enrichisseur, un importateur, un indicateur ou une analyse des risques que vous attendiez est absent du reste de l'application, ce panneau vous en donne la raison — un plugin dont le chargement échoue au démarrage n'est tout simplement pas enregistré.
<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-plugin-diagnostics" alt="Section dépliable Diagnostics des plugins dans l'onglet À propos">
</div>

---

## 🧰 Outils et diagnostics des outils {: #tool-diagnostics }

Sous les registres, le panneau **Outils** liste le catalogue des [outils](../../tools/index.md). Il est
en lecture seule — aucun calcul, test ou réparation n'est exécuté — et il ne se charge que lorsque vous ouvrez
**Diagnostics des plugins** ; **Recharger** le relit. Pour chaque outil, vous voyez son nom et sa description,
un lien **Documentation**, son code et `Version: <contract_version>`, et si une interface compatible
est incluse dans le frontend que vous utilisez. La version de l'implémentation n'est pas affichée
ici, et la paire de versions `Backend/API · UI` n'apparaît que sur les cartes de la page Outils et dans
l'en-tête d'un outil ouvert.

Ouvrez **Diagnostics des outils** pour charger un instantané du processus serveur qui a répondu :

- le **périmètre de l'instantané** et l'**identifiant du processus API** ;
- l'**instantané du pool d'exécution** : si le pool est disponible, les tâches actives, en file d'attente, en attente,
  terminées et en échec, ainsi que les voies dégradées ;
- les **outils chargés dans ce processus API**, chacun avec son nom, son code et sa version de contrat, et
  les éventuels **échecs de découverte** ;
- les **limites effectives de la plateforme**, dans leur propre section dépliable.

L'instantané décrit un processus serveur, et non l'instance entière, et ne se met pas à jour tout seul :
rechargez-le pour le relire.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-tool-diagnostics" alt="Panneau Outils dans Diagnostics des plugins, avec l'allocateur PAC et Diagnostics des outils ouverts">
</div>
