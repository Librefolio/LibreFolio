# ✏️ Modifier un paramètre {: #change-a-setting }

Chaque paramètre de l'onglet se modifie de la même façon : déverrouillez l'onglet, modifiez, enregistrez.

---

## 🔓 1. Déverrouiller l'onglet {: #1-unlock-the-tab }

**Où :** **Paramètres › Administration › Paramètres globaux**. Le panneau regroupe les paramètres par catégorie.
Cliquez sur l'**icône de verrou** (🔒) dans l'en-tête.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Paramètres globaux, onglet verrouillé : les catégories à gauche, chaque paramètre avec sa valeur, puis l'état du planificateur, sa planification et les caches du serveur" style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 💾 2. Modifier et enregistrer {: #2-edit-and-save }

- Rien n'est écrit tant que vous ne cliquez pas sur **Enregistrer** à côté d'un paramètre ou sur **Tout enregistrer** dans l'en-tête. **Annuler** et **Tout annuler** rétablissent les valeurs enregistrées.
- **Réinitialiser par défaut** et **Tout réinitialiser par défaut** remplissent les champs avec les valeurs par défaut, prêtes à être enregistrées.
- Les valeurs enregistrées s'appliquent immédiatement, sans redémarrage.

??? note "🔒 Verrouiller avec des modifications non enregistrées — quand une boîte de dialogue demande d'abord"

    Cliquez sur le verrou alors que des modifications ne sont pas enregistrées : il demande si vous voulez les abandonner. **Annuler** conserve vos modifications ; **Abandonner** rétablit les valeurs enregistrées et verrouille l'onglet.

??? tip "💻 Paramètres manquants — les recréer depuis la ligne de commande"

    Chaque démarrage du serveur recrée les paramètres manquants avec leur valeur par défaut. Pour le faire sans redémarrage, **dans le terminal du serveur**, avec l'[outil en ligne de commande](../cli_tools/index.md) :

    ```bash
    pipenv run ./dev.py user init-settings
    ```

    Les valeurs que vous avez modifiées sont conservées.
