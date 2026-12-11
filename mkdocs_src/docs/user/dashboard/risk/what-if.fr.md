# 🔮 Et si… ? {: #what-if }

Quel effet une crise passée, ou un choc que vous imaginez, aurait-il sur le portefeuille que vous détenez aujourd'hui — et que pourrait-il se passer à l'avenir ? Le bloc est fermé au départ : cliquez sur son titre pour l'ouvrir.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="dashboard" data-name="risk-whatif" alt="Le bloc Et si… ? ouvert : le Rejeu historique : l'avertissement Partiel, les boutons Ajouter : Choc hypothétique et Simulation, et l'encadré Rejeu historique après Lancer le rejeu, avec le préréglage Crise financière mondiale et sa période, l'encadré de l'actif exclu, la phrase du total, et le tableau avec Poids, Rendement, Contribution, Impact et Effet" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Outils affichés**

- **Rejeu historique** — une période passée réelle, appliquée à votre portefeuille tel qu'il est aujourd'hui → [Rejeu historique](../../../financial-theory/technical-analysis/risk-metrics/historical-replay/index.md)
- **Choc hypothétique** — une baisse ou une hausse que vous supposez pour chaque classe d'actifs, secteur ou zone géographique → [Choc hypothétique](../../../financial-theory/technical-analysis/risk-metrics/hypothetical-shock.md)
- **Simulation** — une plage d'avenirs possibles, construite à partir de votre propre historique → [Modes de simulation](../../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md)

**Comment le lire**

- **Ajoutez un outil** avec les boutons **Ajouter :** ; son **×** le ferme et supprime son résultat. Les outils que vous laissez ouverts reviennent la prochaine fois, dans ce navigateur.
- **Rejeu historique** : choisissez une crise dans **Préréglage**, ou votre propre **Période**, puis **Lancer le rejeu**. Les positions sans prix pour cette période sont exclues, et un bouton peut proposer une période pour laquelle elles ont toutes des prix.
- **Choc hypothétique** : cliquez sur un scénario, comme *Krach actions*, pour l'exécuter ; **Afficher le choc par catégorie d'exposition** vous permet d'en modifier les hypothèses.
- **Simulation** : choisissez un mode — *Historique remélangé* est recommandé — et un horizon, en jours ou en années, mois et jours (`2y3m5d`), puis **Simuler**. Lisez le cône comme une plage de possibilités, pas comme une prévision.

!!! note "La simulation dépend de l'historique qu'elle lit"

    Elle ne lit pas la période de la page : par défaut, elle utilise tout l'historique commun à vos positions, jusqu'à aujourd'hui, et le résultat indique quelles dates et combien d'observations. Sous **Jours tirés de**, vous pouvez choisir à la place **Une période que je choisis** — une portion plus calme ou plus agitée de cet historique commun, jamais avant son début ni après aujourd'hui : un début trop précoce est déplacé là où commence l'historique commun, et le résultat l'indique. Une position dont l'historique est plus court que l'horizon est exclue — son poids compte comme des liquidités, et le résultat la nomme — sauf si aucune n'atteint l'horizon : elles participent alors toutes, et lorsque leur historique commun est plus court que l'horizon, une ligne ambre l'indique — voir [Combien d'historique la simulation lit](../../../financial-theory/technical-analysis/risk-metrics/simulation-modes/index.md#why-beta).

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="whatif-simulation" alt="L'encadré Et si… ? Simulation : l'avertissement sur le modèle, les cinq modes avec Historique remélangé recommandé, l'horizon, les trajectoires et la graine, et après Simuler les chiffres terminaux, le cône et Ce que cette simulation a supposé" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

*[⬅️ Retour à l'onglet Risque](index.md)*
