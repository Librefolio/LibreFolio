# 📋 Ce que fait chaque paramètre {: #what-each-setting-does }

**Où :** la catégorie nommée de l'onglet **Paramètres globaux**.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="global-settings" alt="Paramètres globaux, onglet verrouillé : les catégories à gauche, chaque paramètre avec sa valeur, puis l'état du planificateur, sa planification et les caches du serveur"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

**Dans le fichier `.env`**, deux variables décident, si elles sont définies, uniquement jusqu'à ce que vous enregistriez le paramètre pour la première fois : dès le premier enregistrement, c'est votre valeur qui prime, même lorsqu'il s'agit à nouveau de la valeur par défaut (`EUR`, `en`). Voir [Variables d'environnement](../configuration_accounts/sign_ups.md#accounts).

```env
LIBREFOLIO_DEFAULT_CURRENCY=EUR
LIBREFOLIO_DEFAULT_LANGUAGE=en
```

Les nouveaux utilisateurs partent des trois valeurs par défaut : la [configuration d'accueil](../../user/getting-started/welcome.md#welcome-setup) affiche la langue et la devise déjà pré-remplies. Modifier une valeur par défaut plus tard ne touche pas les [Préférences](../../user/settings/preferences.md) des utilisateurs existants.

## ⏳ Durée de session {: #setting-session-duration }

Combien de temps les utilisateurs restent connectés. Raccourcissez-la sur les appareils partagés. Une nouvelle valeur s'applique à partir de la prochaine connexion de chaque utilisateur. Qui se connecte depuis un [fournisseur](../configuration_accounts/sso.md#sso) le reste 24 heures au plus.

**Où**: ⏳ Session · **Défaut**: 24 heures.

## 🛡️ Inscription {: #setting-registration }

Qui peut créer un compte : **Ouverte**, **Sur invitation** ou **Fermée**. **Ouverte** laisse entrer quiconque atteint la page de connexion : évitez-la si l'instance est joignable depuis internet. Modes, avertissement et `LIBREFOLIO_REGISTRATION` : [Qui peut s'inscrire](registration.md#registration).

**Où**: 🛡️ Sécurité · **Défaut**: Sur invitation.

## 🛡️ Connexion par mot de passe {: #setting-password-sign-in }

Qui peut se connecter avec un mot de passe LibreFolio : **Tout le monde**, **Administrateurs seulement** ou **Personne**. Elle ne s'affiche qu'avec un fournisseur de connexion défini. Ce que coûte chaque choix, et comment revenir : [Réserver ou désactiver le mot de passe](../configuration_accounts/password_login.md#password-login).

**Où**: 🛡️ Sécurité · **Défaut**: Tout le monde.

## 🛡️ Exiger la vérification de l'email {: #setting-require-email-verification }

Les nouveaux comptes doivent ouvrir un lien envoyé à leur adresse avant de pouvoir se connecter ; le premier compte n'attend jamais et les comptes existants ne sont pas affectés. L'option ne s'active que tant que l'email fonctionne et que `LIBREFOLIO_PUBLIC_URL` est utilisable : jusque-là, l'interrupteur est désactivé. Voir [Vérification de l'email](../email_flows/verification.md#verification).

**Où**: 🛡️ Sécurité · **Défaut**: Désactivé.

## 🔄 Planificateur activé {: #setting-scheduler-enabled }

Active ou désactive les mises à jour automatiques des prix et des taux de change, ainsi que la lecture hebdomadaire des profils d'actifs : [Planificateur de données de marché](scheduler.md#market-data-scheduler).

**Où**: 🔄 Tâche de mise à jour · **Défaut**: Activé.

## 🔄 Vérifier s'il existe une nouvelle version {: #setting-check-for-a-new-version }

Lorsqu'un administrateur ouvre LibreFolio, le serveur demande à GitHub la dernière version et garde la réponse pendant une heure. Si le réglage est désactivé, rien n'est demandé tant qu'un administrateur ne clique pas sur **Vérifier les mises à jour** dans le journal des modifications. Voir [Notifications de mise à jour](../index.md#update-notifications).

Sur une instance `managed`, il est désactivé et verrouillé : c'est l'hébergeur qui fait les mises à jour.

**Où**: 🔄 Tâche de mise à jour · **Défaut**: Activé.

## 🧠 Taille maximale de téléversement {: #setting-max-file-upload-size }

Le plus gros fichier que les utilisateurs peuvent téléverser, rapports de courtiers compris. Augmentez-la si un export volumineux est refusé.

**Où**: 🧠 Mémoire · **Défaut**: 10 Mo.

## 🧠 Espace total de LibreFolio (Mo) {: #setting-librefolio-total-space-mb }

Le nombre maximal de mégaoctets que l'instance peut occuper : c'est la limite par rapport à laquelle est dessinée la barre d'occupation de l'espace de **Fichiers**. `0` signifie aucune limite : la barre affiche alors le disque. Le même champ se trouve sous cette barre, dans **Avancé**.

`LIBREFOLIO_STORAGE_LIMIT_MB`, lorsqu'elle est définie, prime et verrouille le champ : celui-ci est en lecture seule et indique que c'est l'hébergeur de l'instance qui la définit ([Variables d'environnement](../configuration/backup_space.md#librefolio-storage-limit-mb)).

**Ouvrir les paramètres**, en cas de refus de la limite, ouvre cet onglet avec la ligne mise en évidence ; l'onglet reste verrouillé. Voir [La barre d'occupation de l'espace](../backup_restore/space.md#space-used).

**Où**: 🧠 Mémoire · **Défaut**: `0`, sans limite.

## 🌍 Devise par défaut {: #setting-default-currency }

La devise de référence des nouveaux utilisateurs. Avant le premier enregistrement, c'est `LIBREFOLIO_DEFAULT_CURRENCY` qui décide (ci-dessus).

**Où**: 🌍 Valeurs par défaut · **Défaut**: `EUR`.

## 🌍 Langue par défaut {: #setting-default-language }

🇬🇧 `en`, 🇮🇹 `it`, 🇫🇷 `fr` ou 🇪🇸 `es`. C'est aussi la langue des emails envoyés aux personnes qui n'ont pas encore de compte. Avant le premier enregistrement, c'est `LIBREFOLIO_DEFAULT_LANGUAGE` qui décide (ci-dessus).

**Où**: 🌍 Valeurs par défaut · **Défaut**: `en`.

## 🌍 Thème par défaut {: #setting-default-theme }

☀️ `light`, 🌙 `dark` ou 🖥️ `auto`, qui suit l'appareil. S'applique à chaque utilisateur qui n'a pas choisi son propre thème, pas seulement aux nouveaux utilisateurs ; un changement les atteint à leur prochaine connexion.

**Où**: 🌍 Valeurs par défaut · **Défaut**: `auto`.

## 🌍 Forme de ligne des graphiques par défaut {: #setting-default-chart-line-shape }

`segments`, `steps` ou `spline` (courbe lissée). S'applique à chaque utilisateur qui n'a pas choisi sa propre forme de ligne ; un changement les atteint au prochain chargement de page.

**Où**: 🌍 Valeurs par défaut · **Défaut**: `segments`.
