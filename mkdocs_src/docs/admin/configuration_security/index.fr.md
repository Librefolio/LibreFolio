# 🛡️ Configuration : vérifications et protections

Ce que LibreFolio vérifie et comment il protège ses pages :

| Page | Ce qu'elle contient |
| --- | --- |
| [Vérifications au démarrage](startup_checks.md) | Ce que signifie chaque constat, où le corriger et avec quelle valeur |
| [La Content-Security-Policy](csp.md) | La politique que porte chaque page, et que faire lorsque le navigateur bloque quelque chose |
| [Protection des cadres](frame_protection.md) | Qui peut afficher LibreFolio dans un cadre |
| [La politique en mode rapport seul](report_only.md) | Une seconde politique, plus large, qui ne fait que signaler |
| [Arrêt du serveur](shutdown.md) | Comment LibreFolio s'arrête, et combien de temps il attend |

Les protections du navigateur sont résumées ci-dessous.

Les options que ces vérifications examinent sont expliquées dans [Configuration](../configuration/index.md) ; les secrets, dans
[Configuration : secrets et paramètres des plugins](../configuration_secrets/index.md).

---

## 🛡️ Protections du navigateur {: #browser-protections }

Chaque réponse de LibreFolio porte des en-têtes qui indiquent au navigateur comment protéger ses pages.

| En-tête | À définir ? | Ce qu'il fait |
| --- | --- | --- |
| `X-Content-Type-Options: nosniff` | Non, toujours présent | Le navigateur utilise le type que LibreFolio envoie : un fichier téléversé n'est jamais exécuté comme un script ni affiché comme une page. |
| `Referrer-Policy: strict-origin-when-cross-origin` | Non, toujours présent | Un autre site apprend au plus l'adresse de LibreFolio (`https://librefolio.example.com`), jamais la page d'où vient une requête. |
| `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()` | Non, toujours présent | Les pages de LibreFolio ne peuvent pas utiliser la caméra, le microphone, la position, le paiement ni l’USB. Envoyer une photo depuis un téléphone fonctionne toujours, tout comme le plein écran et les boutons de copie. |
| `Content-Security-Policy` | Non, sur chaque page dans chaque profil, sans interrupteur | [La Content-Security-Policy](csp.md#csp). |
| `X-Frame-Options` + `frame-ancestors` | `LIBREFOLIO_FRAME_PROTECTION` dans `.env`, désactivé sur une installation personnelle | [Protection des cadres](frame_protection.md#frame-protection). |
| `Content-Security-Policy-Report-Only` | `LIBREFOLIO_CSP_REPORT_ONLY` dans `.env`, désactivé sur une installation personnelle | [La politique en mode rapport seul](report_only.md#csp-report-only). |

Les deux interrupteurs sont lus au démarrage : après un changement, redémarrez LibreFolio. Avec Docker Compose,
exécutez `docker compose up -d`. Pour les développeurs : [En-têtes de réponse](../../developer/architecture/security/response-headers.md#response-headers).

---

## 🔗 Voir aussi {: #related }

- 📄 **[Configuration](../configuration/index.md)** — Créer le fichier `.env`, Options principales, Paramètres définis par les outils, …
- 📄 **[Configuration : secrets et paramètres des plugins](../configuration_secrets/index.md)** — Secrets, Paramètres des plugins
- 📄 **[Configuration : comptes et recherche d'actifs](../configuration_accounts/index.md)** — Comptes et inscriptions, L'ordre des fournisseurs de prix dans la recherche, Facultatif : recherche web pour de nouveaux actifs
- 📄 **[Paramètres globaux](../settings/security_tab.md#security-tab)** — L'onglet Sécurité
