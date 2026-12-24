# 🛡️ Sécurité {: #security-tab }

**Où :** **Paramètres › Administration › Sécurité**. Seuls les administrateurs disposent de cet onglet. Il vérifie la configuration de l'instance et liste d'abord ce qui demande votre attention.
Ce n'est pas la catégorie 🛡️ **Sécurité** des paramètres globaux, qui contient **Inscription** et **Exiger la vérification de l'email**.

<div class="screenshot-container" style="max-width: 800px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="security" alt="L'onglet Sécurité : les constats, puis les contrôles réussis"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚦 Ce qu'il liste {: #security-findings }

Chaque constat indique ce qui ne va pas, avec une icône et une couleur : ❌ une **erreur**, ⚠️ un **avertissement** ou ℹ️ une **information**. Les erreurs d'abord, puis les avertissements, puis les informations ; à gravité égale, l'ordre de ce tableau.

| Contrôle | Un constat apparaît quand | Son lien |
|---|---|---|
| Clé de signature des sessions | ℹ️ La clé est aléatoire : chaque redémarrage déconnecte tout le monde ; définissez `JWT_SECRET` pour rester connecté. ⚠️ La clé fait moins de 32 caractères. ❌ Son `JWT_SECRET_FILE` ne peut pas être lu | — |
| Secrets définis deux fois | ⚠️ Un secret est défini à la fois directement et via sa variable `_FILE` : la valeur directe prime | — |
| Clé de l'instance | ❌ Elle ne peut pas être utilisée. ⚠️ Son dossier ou son fichier est accessible à d'autres utilisateurs | — |
| Cookie de session | ⚠️ `SESSION_COOKIE_SECURE=never` : le cookie circule aussi en HTTP non chiffré | — |
| Adresse du visiteur | ⚠️ Depuis le démarrage, des requêtes sont passées par un proxy inverse auquel LibreFolio ne fait pas confiance : les limites par adresse de visiteur ne s'y appliquent pas. ℹ️ Depuis le démarrage, des en-têtes de transfert provenant d'une adresse publique ont été ignorés. Que faire : [L'adresse du visiteur](../connection_proxy/visitor_address.md#client-address) | — |
| Protection des cadres | ℹ️ `LIBREFOLIO_FRAME_PROTECTION=false` : n'importe quel site peut afficher LibreFolio dans un cadre. ⚠️ La même chose alors que `LIBREFOLIO_FRAME_ANCESTORS` liste des pages : la liste n'a aucun effet | — |
| Niveau de journalisation | ℹ️ `DEBUG` ou `TRACE` | — |
| Mode test | ❌ `LIBREFOLIO_TEST_MODE` est activé en dehors des exécutions de test de LibreFolio : des fournisseurs de données qui n'existent que pour les tests sont servis et les données sont conservées dans le dossier de données de test | — |
| Limite de téléversement d'une restauration | ❌ `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` ne peut pas être utilisée (un nombre entier de mégaoctets, `0` pour aucune limite) : les téléversements de restauration sont refusés jusqu'à ce qu'elle soit corrigée. Validé avec une limite, par exemple *Une restauration accepte des archives allant jusqu'à 500 Mo.*, ou sans limite | — |
| Taille décompressée d'une restauration | ❌ `LIBREFOLIO_BACKUP_MAX_RESTORE_MB` ne peut pas être utilisée (un nombre entier de mégaoctets, `0` pour aucune limite) : les vérifications de restauration sont refusées jusqu'à ce qu'elle soit corrigée. Validé avec une limite, par exemple *Une vérification de restauration accepte des archives qui se décompressent jusqu'à 4000 Mo.*, ou sans limite | — |
| Échecs de connexion | ⚠️ La limite est désactivée : `LIBREFOLIO_LOGIN_LIMIT=off` | — |
| Serveur d'email | ❌ Une valeur `LIBREFOLIO_SMTP_*` ne peut pas être utilisée : l'email reste désactivé jusqu'à ce qu'elle soit corrigée | **Ouvrir l'onglet Email** |
| Chiffrement des emails | ⚠️ Les emails, leurs liens et le mot de passe SMTP circulent non chiffrés vers un serveur hors de votre réseau local | **Ouvrir l'onglet Email** |
| Liens dans les emails | ℹ️ L'email fonctionne, mais `LIBREFOLIO_PUBLIC_URL` n'est pas définie. ⚠️ `LIBREFOLIO_PUBLIC_URL` ne peut pas être utilisée au début d'un lien | **Ouvrir l'onglet Email** |
| Secrets des plugins | ❌ Les secrets de plugins à l'échelle de l'instance ne peuvent pas être lus avec la clé de l'instance | **Ouvrir les paramètres des plugins**, dans **Paramètres › Plugins** |
| Contrôle de la clé | ❌ La clé de l'instance n'est pas celle avec laquelle les données de cette instance ont été écrites : remettez la bonne clé, ou acceptez la nouvelle volontairement ([Le contrôle de la clé](../configuration_secrets/instance_key.md#instance-key-check)) | **Ouvrir les paramètres des plugins**, dans **Paramètres › Plugins** |
| Inscription ouverte, vérifiée par votre navigateur | ⚠️ L'**Inscription** est **Ouverte** et vous avez atteint LibreFolio à une adresse hors de votre réseau local, comme pour [l'avertissement au-dessus des pages](registration.md#open-registration-warning) | **Changer qui peut s'inscrire**, dans les **Paramètres globaux**. Aucun lien lorsque `LIBREFOLIO_REGISTRATION` fixe le mode : le constat nomme alors cette variable |
| Un script bloqué, vérifié par votre navigateur | ⚠️ Un script que LibreFolio n'a pas envoyé, ajouté par un proxy, un CDN ou une extension de navigateur, a été bloqué dans cet onglet du navigateur : le constat nomme ses sources. Il disparaît lorsque vous fermez l'onglet. À corriger non pas sur le serveur, mais dans le proxy, le CDN ou l'extension : [Un script que vous n'avez pas envoyé](../configuration_security/csp.md#csp-blocked-script) | — |

Chaque ligne possède un bouton d'aide, choisi selon qui peut résoudre le contrôle :

- 📖 **Guide** : vous pouvez le résoudre seul, sur le serveur. Le bouton, affiché aussi sur les contrôles réussis, ouvre la page de ce guide qui explique ce contrôle, dans un nouvel onglet et dans votre langue lorsqu'elle est traduite.

Un contrôle sans page dédiée et sans prise en charge n'a aucun bouton.

Les constats sans lien se corrigent dans la configuration du serveur (**fichier `.env`**) et nécessitent un redémarrage : ce qu'il faut faire pour chacun se trouve dans le tableau des [Vérifications au démarrage](../configuration_security/startup_checks.md#startup-checks), où le journal du serveur rapporte les mêmes contrôles.

---

## 🔢 Le nombre sur l'onglet {: #security-badge }

L'onglet **Sécurité** affiche combien d'erreurs et d'avertissements il liste ; **Administration** affiche le même nombre, visible depuis chaque onglet des Paramètres. Les informations sont listées mais jamais comptées : s'il n'y a que des informations, il n'y a pas de nombre, et l'onglet n'indique pas non plus *Rien ne requiert votre attention.*

En dehors des Paramètres, le même décompte vous suit sur chaque page, sous forme d'un point sur la ligne de connexion en bas de la barre latérale : rouge avec au moins une erreur, ambre avec seulement des avertissements, absent avec seulement des informations.

Cliquez sur la ligne : après sa raison, les détails renvoient vers cet onglet avec le décompte, par exemple **2 avertissements de sécurité**, erreurs comprises. Sur un téléphone, le bouton de menu porte aussi le point. À quoi cela ressemble : [Avertissements de sécurité pour les administrateurs](../../user/connection-security.md#security-warnings).

---

## 🔄 Quand il vérifie {: #security-refresh }

LibreFolio lit les contrôles une fois, dès qu'il s'ouvre dans votre navigateur, quelle que soit la page : la ligne de connexion de la barre latérale les demande, si bien que le point et le nombre sur l'onglet sont déjà là lorsque vous ouvrez les **Paramètres**. Si cette lecture échoue, l'ouverture des **Paramètres** réessaie.

Les contrôles restent les mêmes pendant que vous utilisez l'application : après avoir modifié la configuration du serveur (fichier `.env`) et redémarré, cliquez sur **Vérifier à nouveau**, en haut de l'onglet, ou rechargez la page.

Le constat d'inscription ouverte suit l'**Inscription** immédiatement : l'enregistrer dans les paramètres globaux met à jour la liste, le nombre et le point.

- ⏳ Jusqu'à la première réponse, l'onglet affiche des lignes de substitution.
- ⚠️ Lorsque les contrôles ne peuvent pas être lus, l'onglet indique *Les contrôles de sécurité n'ont pas pu être chargés.*, avec **Réessayer**. Après un **Vérifier à nouveau** qui échoue, les derniers résultats restent listés en dessous.

---

## ✅ Contrôles réussis {: #security-passed }

En l'absence de constat, l'onglet indique *Rien ne requiert votre attention.*

Sous les constats, une section repliée, **N contrôles réussis**, liste les contrôles réussis, chacun avec sa propre phrase (par exemple *Les sessions sont signées avec une clé définie par l'administrateur.*) : cliquez dessus pour la déplier. L'envoi d'emails désactivé, ou des emails envoyés non chiffrés vers un serveur de votre propre réseau, compte comme réussi et l'indique à cet endroit.
