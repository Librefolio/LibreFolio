# 🧠 Export IA

L'export IA copie vos données LibreFolio sous forme de texte prêt à coller, avec une question ciblée si vous le souhaitez, afin que vous puissiez interroger l'assistant IA de votre choix au sujet de votre portefeuille, d'un courtier, d'un actif ou d'une paire de devises. LibreFolio lui-même ne contacte jamais un service d'IA.

---

## 🎯 À quoi ça sert

- **Examiner avec des chiffres réels** : un courtier, une position, une paire de devises et votre exposition à celle-ci.
- **Planifier** : des investissements récurrents, un rééquilibrage, ou comment des pertes fiscales arrivant à échéance pourraient compenser des gains.
- **Gérer le risque** : si la protection de votre portefeuille a du sens maintenant, et quelle démarche de gestion des risques convient au marché du moment.
- **Expliquer** : ce qui a déterminé votre performance, avec des sources datées.
- **Conserver un instantané** : juste les faits, prêts pour votre propre question.

Ce que vous copiez est un contexte factuel, pas un conseil en investissement.

---

## 🚀 L'ouvrir

Sélectionnez **Export IA** (:material-brain:) dans la barre d'outils de l'une de ces pages :

| Page | Ce que couvre l'export | Guide |
| :--- | :--- | :--- |
| **Tableau de bord** | Votre portefeuille, tel que le tableau de bord l'affiche | [Portefeuille](portfolio.md) |
| Une page de détail d'un **courtier** | Ce courtier uniquement | [Courtier](broker.md) |
| Une page de détail d'un **actif** | Cet actif et, si vous le détenez, votre position | [Actif](asset.md) |
| Une page de détail **FX** | Cette paire de devises et votre exposition directe à celle-ci | [FX](fx.md) |

L'export est daté du **dernier jour de la plage de dates de la page** : déplacez cette date pour exporter un moment antérieur.

---

## 🧭 Choisir quoi exporter

Le panneau s'ouvre sur un choix prêt à l'emploi : ne modifiez que ce dont vous avez besoin.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="ai-export" data-name="dialog-dataset" alt="Panneau de l'export IA"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

### 📤 Étape 1 : Choisir le type d'export

Sous **Type d'export** :

- **Export de données** copie uniquement les faits, pour les conserver comme instantané ou pour poser votre propre question. Collez-les seuls et l'IA confirme simplement les avoir reçus, dans la langue de votre interface, en listant peut-être les principaux sujets ; posez une question dans le même message et elle y répond.
- **Demande d'analyse** ajoute une tâche ciblée, des règles pour l'IA et la manière de structurer la réponse.

### 🗂️ Étape 2 : Choisir un jeu de données ou une analyse

Ouvrez **Jeu de données ou analyse** : chaque entrée a une description en une ligne. Chaque page propose un export de données général, un historique de marché détaillé et de deux à six analyses, listées dans les guides ci-dessus.

### 🔍 Étape 3 : Régler le niveau de détail

Choisissez **Compact**, **Standard** (par défaut) ou **Complet**. Les trois couvrent les mêmes actifs et la même période ; ils diffèrent par le nombre de points que conservent les tableaux d'historique et par les indicateurs qu'ils contiennent :

- **Compact** regroupe les prix par intervalles pouvant atteindre 30 jours (jusqu'à 84 jours pour les indicateurs les plus lents) et ne contient que les principaux indicateurs techniques ;
- **Standard** regroupe les prix par intervalles pouvant atteindre 14 jours (28 pour les indicateurs les plus lents) et contient tous les indicateurs ;
- **Complet** regroupe les prix par intervalles pouvant atteindre 7 jours (14 pour les indicateurs les plus lents) et contient tous les indicateurs. Il peut être très long.

### 📅 Étape 4 : Régler la période de l'IA

Choisissez **3M** (par défaut), **6M**, **1Y** ou **Personnalisé** (jours, semaines, mois ou années), se terminant à la date de l'export. Si LibreFolio détient moins d'historique, l'export le signale comme partiel : il n'invente jamais de prix et n'utilise jamais de prix futurs.

### ❓ Étape 5 : Poser votre question (analyses uniquement)

Avec **Demande d'analyse**, le champ **Votre question** est facultatif. Posez votre propre question (« pourquoi mon portefeuille a-t-il baissé en mars ? »), ou ajoutez un contexte que l'IA devrait connaître : un budget mensuel, une allocation cible, ce qui vous préoccupe. Le prompt indique à l'IA que votre question oriente et restreint sa tâche, et que l'IA ne peut pas modifier les règles fixées par le prompt. Laissez-le vide et l'analyse répond à ses propres questions par défaut.

Le champ n'est pas affiché avec **Export de données** : dans ce cas, tapez votre question dans le chat au moment de coller.

### 📋 Étape 6 : Copier

Sélectionnez **Copier l'export IA**. Pendant **Préparation de l'export…**, une barre de progression suit trois étapes : *Calcul des données sur le serveur…*, *Rédaction du texte…* et *Copie dans le presse-papiers…*. Un message confirme ensuite la copie avec sa taille estimée.

Le serveur prépare un seul export à la fois : si plusieurs sont demandés ensemble, le vôtre attend son tour. Après une quinzaine de secondes, le panneau indique que c'est plus long que d'habitude ; la page attend jusqu'à 90 secondes. Fermer le panneau libère votre place.

??? warning "📏 Prompt volumineux — quand le texte est long"

    Le panneau affiche d'abord la **Taille finale du prompt** avec un avertissement. Choisissez **Utiliser Compact** pour un texte plus court (non affiché avec Compact), ou **Copier quand même** : les mêmes réglages copient alors sans redemander pendant un certain temps.

??? note "📋 Copier le texte prêt — quand le navigateur n'a pas copié"

    Si la fenêtre de LibreFolio n'était pas active lorsque le texte était prêt, le navigateur refuse de le copier et un message l'indique. Sélectionnez **Copier le texte prêt** dans le panneau : il copie le texte déjà préparé, sans le préparer à nouveau.

LibreFolio mémorise vos derniers choix sur chaque page pendant quelques minutes ; la déconnexion les réinitialise.

### ⚠️ L'avis d'acceptation {: #acceptance-notice }

Certaines analyses demandent à l'IA des suggestions financières : aujourd'hui, **Régime de marché et gestion des risques** dans le tableau de bord. Avant que LibreFolio n'en prépare une, un **Avertissement** vous demande d'accepter. Il indique que le prompt demandera à l'IA de votre choix des suggestions financières et lui donnera les données de votre portefeuille, que LibreFolio n'est pas un conseiller financier et ne peut pas vérifier ce que l'IA suggère, et que vous utilisez le prompt sous votre propre responsabilité.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="ai-export" data-name="acceptance-notice" alt="Avis d'acceptation de l'export IA"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

- **J'accepte, copier l'export IA** prépare l'export et le copie.
- **Annuler** (ou Échap) ne prépare rien et laisse le panneau ouvert.
- Votre acceptation n'est pas mémorisée : l'avis revient à chaque pression sur **Copier l'export IA**. Ce qui suit la même pression tant que le panneau reste ouvert (**Utiliser Compact**, **Copier quand même**, **Copier le texte prêt**) ne redemande pas.

---

## 🤖 Le coller dans votre assistant IA

Vous copiez du texte brut : un court en-tête (ce qui a été exporté, la date, la période, la devise et le niveau de détail) et vos données dans des tableaux compacts. **Demande d'analyse** ajoute la tâche et la manière de répondre autour de ceux-ci. Les instructions destinées à l'IA sont en anglais, sauf les chemins et les libellés LibreFolio vers lesquels elle peut vous orienter, rédigés dans la langue de votre interface ; la réponse arrive dans votre langue. Chaque export contient la [mention légale](../settings/about/index.md#legal-notice) de LibreFolio près de la fin, également en anglais et sans ses liens. Seule une courte conclusion la suit : avec **Export de données**, comment répondre ; avec **Demande d'analyse**, la ligne qui demande à l'IA de répondre dans la langue de votre interface LibreFolio et, dans les analyses à réponses courtes, votre question juste avant cette ligne.

1. Ouvrez un nouveau chat dans un assistant IA à qui vous confiez des données financières.
2. Collez le texte et envoyez-le. Avec **Demande d'analyse**, la tâche y figure déjà ; avec **Export de données**, ajoutez votre question au même message, ou envoyez les données seules et posez votre question une fois que l'IA confirme les avoir reçues.
3. Répondez aux questions de l'IA : on lui demande de ne poser que les questions dont la réponse change le résultat (un budget, un objectif, votre situation fiscale) et de ne jamais deviner cette information.

### 💬 Réponses courtes, puis questions de suivi {: #short-answers }

La plupart des analyses demandent une réponse courte : les six analyses du tableau de bord et, sur un courtier, **Performance du courtier et moteurs de marché** et **Stratégies de compensation des moins-values**. Le prompt demande à l'IA de :

- répondre dans les deux à quatre premières phrases, puis d'expliquer pourquoi dans un texte suivi, en s'articulant autour de ce qui détermine la réponse plutôt que tableau par tableau ;
- limiter la réponse à 700 mots maximum (environ une page), avec au plus un tableau, uniquement pour comparer des options ;
- lorsque la tâche demande une décision, énoncer sa conclusion et nommer les deux alternatives les plus raisonnables en une ligne chacune ;
- vous poser jusqu'à trois questions, uniquement celles dont la réponse changerait la conclusion (**Plan d'investissement récurrent** et **Stratégies de compensation des moins-values** peuvent en poser jusqu'à cinq) ;
- terminer par trois à cinq questions de suivi que vous pouvez poser ensuite, une ligne chacune, choisies parmi ce qu'elle a omis ; après une conclusion sur une décision, une ligne précise qu'il s'agit d'une IA, non d'un conseiller financier, et que la décision vous appartient.

Pour aller plus loin, posez l'une de ces questions de suivi dans le même chat. **Revue du courtier** et les analyses Actif et FX conservent une réponse plus longue en sections fixes.

### 📌 Bon à savoir

- L'IA est informée que vous avez déjà vu les chiffres dans LibreFolio : elle ne doit pas les répéter et ne doit en citer un qu'à titre de preuve étayant une conclusion.
- Avec **Export de données** et les analyses qui répondent en sections fixes, lorsque vos données ne suffisent pas, il est demandé à l'IA de rechercher aussi sur le web les dernières actualités et de préciser quelles conclusions s'appuient sur celles-ci. Les analyses à réponses courtes demandent les recherches web dont leur tâche a besoin : actualités datées, niveau de volatilité d'un marché, règles fiscales de votre pays.
- Les analyses **Performance et moteurs de marché**, **Stratégies de protection** et **Régime de marché et gestion des risques** nécessitent un assistant capable de rechercher sur le web ; sans cela, il est demandé à l'IA de l'indiquer au lieu d'inventer des sources.
- Différents assistants IA peuvent aboutir à des conclusions différentes à partir du même export. Les chiffres sont ceux de LibreFolio et restent les mêmes ; le raisonnement et les sources qu'il trouve sont ceux de l'assistant.
- Les actifs, courtiers, paires de devises et lots apparaissent sous forme de codes courts (A1, B1, F1, L1) expliqués dans le texte ; il est demandé à l'IA de répondre avec les vrais noms.
- Une analyse peut suggérer un export supplémentaire sous **Données LibreFolio supplémentaires**, en indiquant où le trouver. Si l'IA le demande, copiez aussi cet export et collez-le dans le même chat.
- Certaines analyses du tableau de bord comportent une section **Calculez-le dans LibreFolio** : où trouver l'outil LibreFolio qui transforme le plan en ordres, ou l'analyse à lancer ensuite. Voir le [guide Portefeuille](portfolio.md#calculate-it-in-librefolio).

---

## 🔒 Confidentialité {: #privacy }

- LibreFolio n'envoie l'export nulle part : il l'écrit uniquement dans votre presse-papiers.
- Le texte contient vos **chiffres réels** et les noms de vos courtiers et actifs, même lorsque le mode confidentialité est activé.
- Chaque page n'exporte que son propre périmètre :
    - **Tableau de bord** : les courtiers que vous détenez avec une part supérieure à 0 %, chacun à hauteur de votre part, restreints par le filtre courtier ;
    - **Courtier** : ce courtier uniquement, compté en entier, tel que la page courtier l'affiche ;
    - **Actif** et **FX** : les courtiers que vous détenez avec une part supérieure à 0 %, chacun à hauteur de votre part ; les courtiers qui ne sont que partagés avec vous sont exclus.
- **Avec un filtre courtier** sur le tableau de bord, l'export ne contient que les données des courtiers sélectionnés. Le prompt s'ouvre toujours en nommant chaque courtier que vous détenez, ceux inclus et ceux exclus, et indique à l'IA que ses totaux ne concernent que les courtiers inclus : le filtre restreint les données, il ne masque pas un nom.
- Un assistant capable de rechercher sur le web peut rechercher les noms de vos instruments et de vos courtiers, ainsi que la région qu'il déduit de votre devise. Dans les analyses à réponses courtes, le prompt lui demande de ne pas mettre vos quantités, montants, liquidités ou résultats, ni aucun détail de compte ou personnel, y compris votre question, dans ces recherches.
- Relisez le texte avant de le coller où que ce soit ; un rappel apparaît après chaque copie.

---

## 🛠️ Quand quelque chose ne va pas

- **L'export IA est grisé** : la page est encore en cours de chargement ou, dans le tableau de bord, vous ne détenez aucun courtier avec une part supérieure à 0 %.
- *Cette sélection ne s'applique pas aux données actuelles.* : choisissez une autre analyse. **Revue de position** nécessite une position sur l'actif ; **Impact de l'exposition FX** nécessite des liquidités ou une position liée à la paire.
- *Cette exportation lirait trop de jours de prix. Choisissez une période plus courte.* : raccourcissez la période
  de l'IA (Étape 4).
- *Vous ne détenez aucun courtier : cette sélection lit vos positions et vos liquidités, et celles des courtiers partagés avec vous ne sont pas incluses.* : sur une page Actif ou FX, choisissez un export qui ne lit que les données de marché, comme l'historique de marché.
- *L'export a pris trop de temps : d'autres exports sont peut-être en cours. Réessayez dans une minute.* : la réponse n'est pas arrivée à temps. Si cela arrive à chaque export, un proxy placé devant LibreFolio ferme peut-être la connexion trop tôt : voir [Votre proxy, étape par étape](../../admin/connection_proxy/per_proxy.md).
- Un message se terminant par *Actualisez et réessayez.* : rechargez la page.
- *L'accès au presse-papiers n'est pas disponible. Vérifiez les autorisations du navigateur.* : autorisez l'accès au presse-papiers pour LibreFolio dans votre navigateur.
- *Le texte est prêt, mais le navigateur ne l'a pas copié…* : sélectionnez **Copier le texte prêt**.

---

## 🔗 Voir aussi

- 🛠️ **[Comment fonctionne l'export IA](../../developer/architecture/patterns/ai_export_snapshot.md)** — pour les développeurs
