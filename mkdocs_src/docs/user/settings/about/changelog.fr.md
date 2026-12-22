# 📜 Modale Changelog {: #changelog-modal }

La **modale Changelog** affiche ce qui a changé dans chaque version de LibreFolio, dans la langue de votre interface. Ouvrez-la depuis le **numéro de version en bas de la barre latérale**, sur n'importe quelle page, ou depuis le **libellé de version sous le titre** de l'onglet [À propos](index.md).

<div class="lf-screenshot-carousel" data-carousel="changelog-modal" data-carousel-interval="3000" data-show-titles="true">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="settings" data-name="changelog-modal" data-title="Versions"
         alt="Modale Changelog avec des versions repliables et une recherche">
    <img class="gallery-img lf-screenshot-carousel-item" data-category="settings" data-name="changelog-modal-search" data-title="Recherche"
         alt="Recherche de la modale Changelog ouvrant les sections correspondantes">
</div>

- Seule la version la plus récente est ouverte au départ ; ses sections et sous-sections se replient aussi. **Tout déplier** et
  **Tout replier** permettent de toutes les ouvrir ou de toutes les fermer.
- Une puce de version en haut déplie cette version et fait défiler jusqu'à elle.
- La recherche ouvre les sections qui correspondent ; une puce de résultat mène directement à l'endroit exact.
- Une version pas encore traduite apparaît en anglais, marquée **Pas encore traduit**. Un lien ouvre le fichier du changelog sur
  GitHub.

---

## 🔄 Vérification des mises à jour {: #checking-for-updates }

L'en-tête de la modale comporte un bouton **Vérifier les mises à jour** : il compare la version en cours d'exécution ici à la dernière version **stable** sur GitHub, qu'il relit au lieu de reprendre le résultat mémorisé pendant une heure par la vérification automatique. C'est votre instance qui interroge GitHub, pas votre navigateur.

Lorsqu'un administrateur a désactivé la [vérification automatique](../../../admin/settings/what_each_setting.md#setting-check-for-a-new-version), seuls les administrateurs voient le bouton.

Une version n'est prise en compte que lorsque son image Docker est disponible sur le registre ; une version encore en cours de construction n'est donc pas encore proposée
([Notifications de mise à jour](../../../admin/index.md#update-notifications)).

Une vérification lancée ici vous indique toujours comment elle s'est déroulée :

- Si LibreFolio est **à jour**, un toast de confirmation apparaît, avec la version détectée en ligne.
- Si GitHub n'a **aucune version stable**, ou si l'**image Docker d'une version plus récente n'est pas encore disponible**,
  un avertissement l'indique.
- Si la vérification **échoue**, par exemple lorsque GitHub ou le registre est inaccessible, une erreur vous invite à réessayer.
  Une vérification échouée ne signale jamais que vous êtes à jour.
- Si une version plus récente existe et que vous êtes **administrateur**, la modale **Nouvelle version disponible** s'ouvre par-dessus le
  changelog, avec **Comment mettre à jour** (le [guide de mise à jour](../../installation.md#updating)) et **Notes de version sur GitHub**.

    <div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
        <img class="gallery-img" data-category="auth" data-name="update-available-modal" alt="La boîte de dialogue Nouvelle version disponible par-dessus le tableau de bord, comme à la connexion : la version en cours et la nouvelle côte à côte, Comment mettre à jour, Notes de version sur GitHub, Ignorer cette version et Me le rappeler plus tard">
    </div>

    **Me le rappeler plus tard** la fait réapparaître à la prochaine connexion ; **Ignorer cette version** empêche la vérification automatique de
    proposer à nouveau cette version, tandis qu'une vérification lancée ici l'affiche toujours. Les administrateurs font aussi l'objet d'une vérification
    automatique à la connexion ([Notifications de mise à jour](../../../admin/index.md#update-notifications)).
- Si une version plus récente existe et que vous **n'êtes pas administrateur**, la boîte de dialogue **Mise à jour disponible — contactez un administrateur**
  liste les administrateurs de l'instance, pour que vous sachiez à qui vous adresser. Leurs adresses e-mail, lorsqu'elles sont disponibles, sont accompagnées d'un
  lien mailto et d'un bouton de copie. Les utilisateurs qui ne sont pas administrateurs ne font jamais l'objet d'une vérification automatique.

---

## ✨ Quoi de neuf après une mise à jour {: #whats-new }

Lorsque LibreFolio a été mis à jour depuis votre dernière visite, la prochaine fois que vous l'ouvrez, une fenêtre **Nouveautés de LibreFolio**
affiche la partie du changelog correspondant à chaque version publiée depuis la dernière que vous avez vue.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="whats-new-modal" alt="La fenêtre Nouveautés de LibreFolio avec la partie changelog de la nouvelle version, Journal des modifications complet et J'ai compris">
</div>

- Chaque partie est dans la langue de votre interface lorsque sa traduction est prête ; sinon, elle est en anglais,
  marquée **Pas encore traduit**, comme dans le changelog.
- **Journal des modifications complet** ouvre le changelog complet sur GitHub, dans un nouvel onglet.
- **J'ai compris** ferme la fenêtre, tout comme <kbd>Esc</kbd> et un clic à l'extérieur. Elle ne réapparaît pas
  avant la prochaine mise à jour. Si LibreFolio ne peut pas enregistrer que vous l'avez fermée, par exemple parce que
  la connexion a été interrompue, la fenêtre s'affiche à nouveau la prochaine fois que vous ouvrez LibreFolio.
- Elle attend qu'aucun guide ni aucune autre fenêtre ne soit ouvert, et apparaît avant la
  [fenêtre de don](support.md#donation-popup) et l'avis de mise à jour.
- Un nouveau compte ne la voit jamais : il démarre avec la version sur laquelle il a été créé.

??? info "Données d'une version antérieure"

    Un compte qui existait avant cette fenêtre n'a pas de dernière version consultée : la fenêtre affiche la partie du changelog correspondant à la version en cours d'exécution.

---

## 🔗 Voir aussi

- ℹ️ **[À propos](index.md)** — Version, licence et informations système
- 🔔 **[Notifications de mise à jour](../../../admin/index.md#update-notifications)** — La vérification automatique, pour les administrateurs
