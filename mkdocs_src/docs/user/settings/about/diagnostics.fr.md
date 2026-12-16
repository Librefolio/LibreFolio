# 🧩 Diagnostics des plugins

Un plugin dont le chargement échoue au démarrage n'est pas enregistré et manque tout simplement dans le reste de
l'application. La section dépliable **Diagnostics des plugins** de l'onglet [À propos](index.md) vous dit pourquoi.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-plugin-diagnostics" alt="Section dépliable Diagnostics des plugins dans l'onglet À propos">
</div>

Elle indique l'état de chaque registre de plugins : **Actifs** (fournisseurs de prix), **Enrichisseurs**, **FX**
(fournisseurs de taux de change), **BRIM** (importateurs de courtiers), **Signaux** (indicateurs) et **Risque**
(analyses des risques), puis les **Outils**. Chaque registre est soit marqué **Tout est chargé** (en vert), soit liste
les **plugins dont l'import a échoué** (en rouge), avec le nom du fichier et l'erreur.

---

## 🧰 Outils et diagnostics des outils {: #tool-diagnostics }

Sous les registres, le panneau **Outils** liste le catalogue des [outils](../../tools/index.md). Il est en lecture
seule : il n'exécute aucun calcul, test ou réparation. Il se charge lorsque vous ouvrez **Diagnostics des plugins** ;
**Recharger** le relit.

Pour chaque outil : son nom et sa description, un lien **Documentation**, son code et `Version: <contract_version>`, et
si le frontend que vous utilisez inclut une interface compatible. La paire de versions `Backend/API · UI` n'est pas
ici : elle apparaît sur les cartes de la page Outils et dans l'en-tête d'un outil ouvert.

Ouvrez **Diagnostics des outils** pour charger un instantané du processus serveur qui a répondu :

- le **périmètre de l'instantané** et l'**identifiant du processus API** ;
- l'**instantané du pool d'exécution** : si le pool est disponible, les tâches actives, en file d'attente, en attente,
  terminées et en échec, ainsi que les voies dégradées ;
- les **outils chargés dans ce processus API**, chacun avec son nom, son code et sa version de contrat et, dans un bloc repliable **Opérations**, chaque opération : si elle est déterministe, sa durée maximale du moteur et sa mémoire maximale, dans les unités des limites de la plateforme ; et
  les éventuels **échecs de découverte** ;
- les **limites effectives de la plateforme**, dans leur propre section dépliable.

L'instantané décrit un processus serveur, et non l'instance entière, et ne se met pas à jour tout seul :
rechargez-le pour le relire.

<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="about-tool-diagnostics" alt="Panneau Outils dans Diagnostics des plugins, avec l'allocateur PAC et Diagnostics des outils ouverts">
</div>

---

## 🔗 Voir aussi

- ℹ️ **[À propos](index.md)** — Version, licence et informations système
- 🧰 **[Outils](../../tools/index.md)** — Les outils eux-mêmes
