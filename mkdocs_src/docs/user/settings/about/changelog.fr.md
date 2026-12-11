# 📜 Modale du journal des modifications {: #changelog-modal }

La **modale du journal des modifications** intégrée à l'application affiche le journal fourni avec LibreFolio, dans la langue de votre interface. Vous pouvez y accéder de deux endroits :

- le **numéro de version en bas de la barre latérale** (sur n'importe quelle page), et
- le **libellé de version juste sous le titre de cette page À propos** (Paramètres → À propos).

Chaque version est affichée dans votre langue lorsque sa traduction est disponible ; une version non encore traduite apparaît en anglais, marquée d'une petite étiquette **Pas encore traduite**.

- Un **panneau repliable par version** — seule la version la plus récente est ouverte au départ ; les sections et sous-sections se replient aussi.
- Un **index des versions** sous forme de puces en haut : cliquer sur une version la déplie et fait défiler directement jusqu'à elle.
- Une **zone de recherche** qui descend dans les replis : les sections correspondantes s'ouvrent automatiquement, et les puces de résultat cliquables mènent à l'endroit exact.
<div class="screenshot-container" style="max-width: 620px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="changelog-modal-search" alt="Recherche dans la modale du journal des modifications ouvrant les sections correspondantes">
</div>

- Des boutons **Tout déplier / Tout replier**, et un lien vers le fichier du journal des modifications sur GitHub.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="changelog-modal" alt="Modale du journal des modifications avec versions repliables et recherche">
</div>

---

## 🔄 Vérifier les mises à jour

L'en-tête de la modale comporte aussi un bouton **Vérifier les mises à jour**. Il demande au serveur quelle version est
en cours d'exécution, relit la dernière version **stable** sur GitHub (au lieu de réutiliser le résultat
que la vérification automatique conserve pendant une heure), et compare les deux. Une version plus récente n'est prise en compte qu'une
fois son image Docker disponible sur le registre ; une version dont la construction est encore en cours
n'est donc pas encore proposée — voir [Notifications de mise à jour](../../../admin/index.md#update-notifications).

Une vérification lancée ici vous indique toujours comment elle s'est déroulée :

- Si LibreFolio est **à jour**, une notification de confirmation apparaît, avec la version détectée en ligne.
- Si GitHub n'a **aucune version stable**, ou si l'**image Docker d'une version plus récente n'est pas encore disponible**,
  un avertissement le signale.
- Si la vérification **échoue** — par exemple lorsque GitHub ou le registre est inaccessible —, une erreur
  vous invite à réessayer. Une vérification échouée ne vous indique jamais que vous êtes à jour.
- Si une version plus récente existe et que vous êtes **administrateur**, la modale **Nouvelle version disponible** s'ouvre
  aussitôt, par-dessus la modale du journal des modifications : les versions actuelle et la plus récente côte à côte, avec **Comment mettre à jour**
  (le [guide de mise à jour](../../installation.md#updating)) et **Notes de version sur GitHub**. Vous pouvez la fermer avec **Me le rappeler plus tard** (vous recevrez un rappel à la prochaine connexion) ou
  **Ignorer cette version** (la vérification automatique ne vous relancera plus pour cette version ; une vérification lancée
  ici l'affiche toujours). Les administrateurs sont aussi interrogés automatiquement à la connexion — voir
  [Notifications de mise à jour](../../../admin/index.md#update-notifications) pour le déroulement côté administrateur.
- Si une version plus récente existe et que vous **n'êtes pas administrateur**, la boîte de dialogue **Mise à jour disponible — contactez un administrateur** liste les **administrateurs** de l'instance — avec leurs adresses e-mail lorsqu'elles sont disponibles, chacune accompagnée d'un lien mailto et d'un bouton de copie — afin que vous sachiez à qui demander la mise à niveau. Les non-administrateurs ne sont jamais interrogés automatiquement.

---

## ✨ Nouveautés après une mise à jour {: #whats-new }

Lorsque LibreFolio a été mis à jour depuis votre dernière visite, une fenêtre **Nouveautés de LibreFolio** s'affiche à la prochaine ouverture et montre ce qui a changé : la partie du journal des modifications correspondant à chaque version
publiée depuis la dernière que vous avez vue. Si votre compte est plus ancien que cette fenêtre, elle affiche la partie correspondant à
la version actuellement en cours d'exécution.

- Chaque partie est dans la langue de votre interface lorsque sa traduction est prête ; sinon, elle est en anglais,
  marquée **Pas encore traduite**, comme dans le journal des modifications.
- **Journal des modifications complet** ouvre le journal complet sur GitHub, dans un nouvel onglet.
- **J'ai compris** ferme la fenêtre, tout comme <kbd>Esc</kbd> et un clic en dehors d'elle. Elle ne réapparaît
  pas avant la prochaine mise à jour. Si LibreFolio ne parvient pas à enregistrer que vous l'avez fermée, par exemple parce que
  la connexion a été interrompue, la fenêtre se réaffiche la prochaine fois que vous ouvrez LibreFolio.
- Elle attend qu'aucun guide ni aucune autre fenêtre ne soit ouvert, et passe avant la
  [fenêtre de don](support.md#donation-popup) et l'avis de mise à jour.
- Un nouveau compte ne la voit jamais : il démarre avec la version à laquelle il a été créé.
