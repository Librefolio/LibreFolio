# ⏳ Prix à jour et prix reportés

Un prix ou un taux de change reporté depuis une date antérieure est banal : les week-ends, les jours fériés et les instruments cotés selon leur propre calendrier de marché laissent constamment des lacunes. Cette page indique à partir de quand une valeur reportée commence à compter comme un défaut pour un chiffre, et quels prix stockés sont en réalité des valeurs reportées déguisées.

---

## ⏳ Le seuil d'obsolescence {: #staleness-threshold }

Une valeur reportée devient **obsolète** dès que sa date est antérieure de plus de **sept jours calendaires** à la date qu'elle remplace. Seule une valeur obsolète est comptabilisée comme un défaut dans la série par actif d'une analyse : elle est enregistrée comme un prix reporté ou un point FX reporté, et une seule suffit pour `carried_forward`.

Une valeur plus récente ne dégrade rien, mais elle n'est pas invisible pour autant. Un prix reporté produit toujours un rendement nul sur la période, et ce rendement entre dans l'échantillon (voir [Limites](index.md#limitations)). Le seuil détermine ce qui compte comme une imperfection, et non combien d'imperfections sont tolérables.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="risk" data-name="lab-notice" alt="Le laboratoire de corrélation de la page Actifs avec cinq actifs sélectionnés : un avertissement indique que certains résultats sont partiels car les prix datent de plus de 7 jours pour un actif, RE Loan Roma, et énumère les mesures concernées — jour défavorable, mois défavorable, replis par actif, risque et rendement par actif, indicateurs clés de risque par actif" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

Sept jours calendaires constituent l'unique seuil d'obsolescence du projet. Le [laboratoire de corrélation](../../../../user/assets/correlation/index.md) de la page Actifs et le rejeu historique évaluent l'âge d'un prix selon ces mêmes sept jours, et les avertissements qui signalent des prix ou des taux de change obsolètes le citent, comme le fait l'avertissement ci-dessus pour un actif.

---

## 🔁 Reports stockés {: #stored-carries }

Les prix reportés n'arrivent pas tous sous forme de lacune. Certaines sources fournissent une ligne pour chaque jour calendaire, en répétant la dernière clôture les jours où leur marché est fermé : justETF, par exemple, répète la clôture du vendredi le samedi et le dimanche. Interprétées comme des cotations, ces lignes ajouteraient un rendement nul qu'aucun marché n'a produit.

Ainsi, un prix stocké est un **report**, et non une cotation, lorsque les deux conditions suivantes sont réunies :

- il est daté d'un samedi ou d'un dimanche, ou d'un jour de semaine qui est férié sur au moins l'une des principales places boursières — l'union des calendriers que QuantLib fournit pour TARGET, Borsa Italiana, Xetra, Euronext Paris, le London Stock Exchange, la Suisse et le NYSE ;
- sa clôture, dans la devise propre de l'actif, est **exactement** la clôture de la ligne précédente, sans aucune tolérance.

Trois types de lignes restent des cotations :

- le premier prix d'une série, qui n'a pas de ligne précédente ;
- un prix inchangé un jour de semaine ordinaire, car une journée sans variation pour une obligation ou un fonds monétaire est bien réelle ;
- un prix qui a varié un week-end ou un jour férié, comme celui d'un crypto-actif.

!!! example "Un week-end dans une série justETF"

    La source stocke 100.00 le vendredi, 100.00 le samedi, 100.00 le dimanche et 101.00 le lundi. Le samedi et
    le dimanche répètent exactement le vendredi, lors d'un week-end : les deux sont des reports. Le lundi a varié ;
    c'est donc une cotation, et son rendement est de +1.00% par rapport au vendredi.

L'union des places boursières est sûre, car la règle exige également la répétition exacte. Un instrument qui s'est négocié alors qu'une autre place boursière était fermée a presque toujours varié, et un prix qui a varié reste une cotation. Au pire, une journée réellement sans variation à une telle date est interprétée comme un report.

??? info "Lorsque la table des jours fériés est absente"

    La table des jours fériés est construite au démarrage du serveur. Si elle n'a pas pu être construite, seuls les
    week-ends s'appliquent jusqu'à ce qu'une tentative ultérieure réussisse.

### 🧾 Ce que change un report {: #what-a-carry-changes }

Un report est la dernière cotation authentique reportée, daté de cette cotation : sur un week-end ordinaire, il a un ou deux jours d'ancienneté, bien en deçà du seuil d'obsolescence. Sa date n'est pas une date de cotation de l'actif ; par conséquent :

- il n'ajoute aucune date candidate au [calendrier partagé](alignment.md#alignment-what-missing-data-actually-costs) ;
- il n'ajoute aucun jour d'observation à la série de rendements d'un portefeuille (voir [Couverture](alignment.md#coverage)) ;
- il n'ajoute rien aux cotations qui déterminent si un actif peut participer à une analyse d'un ensemble d'actifs — au moins 20 sur la période, le minimum accepté par les analyses statistiques ;
- il n'ajoute rien à un [rejeu historique](../historical-replay/index.md), qui exige que l'actif soit valorisé aux deux extrémités de sa fenêtre.

Lorsque la cotation d'un autre actif fait malgré tout figurer cette date dans un calendrier partagé, l'actif y est valorisé à sa dernière cotation authentique. Ce point est considéré comme reporté dans la mesure de fraîcheur décrite sous [Couverture](alignment.md#coverage).
