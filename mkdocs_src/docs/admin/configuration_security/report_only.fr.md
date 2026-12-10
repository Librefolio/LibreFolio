# 📋 La politique en mode rapport seul {: #csp-report-only }

`LIBREFOLIO_CSP_REPORT_ONLY` ajoute aux pages de l'application web une seconde politique, **plus large** que la
[Content-Security-Policy](csp.md#csp) appliquée : elle indique aussi d'où une page peut charger ses images, ses styles, ses
polices et ses cadres. Elle est en mode rapport seul : le navigateur ne bloque rien et liste ce qui sort de son
périmètre dans sa console de développement, et nulle part ailleurs. La politique appliquée reste active quelle que soit
la valeur.

| `LIBREFOLIO_CSP_REPORT_ONLY` | Effet |
| --- | --- |
| `false`, la valeur par défaut sur une installation personnelle | Aucune politique en mode rapport seul. |
| `true` | Les pages de l'application web portent `Content-Security-Policy-Report-Only`. |

**Quand l'activer :** sur une installation personnelle, ce n'est pas nécessaire : vos utilisateurs ne voient aucune
différence. Activez-la pour voir, dans la console de développement du navigateur, ce qu'une politique de ce type
bloquerait sur votre instance.

1. **Dans le fichier `.env`**, ajoutez :

    ```env
    LIBREFOLIO_CSP_REPORT_ONLY=true
    ```

2. Redémarrez LibreFolio. Avec Docker Compose, exécutez `docker compose up -d`.
   Les pages de l'application web portent désormais l'en-tête `Content-Security-Policy-Report-Only`.

Lorsque l'interrupteur est activé :

- la documentation (`/mkdocs`), tout ce qui se trouve sous `/api/`, y compris les pages de documentation de l'API, les
  fichiers que chargent les pages et une réponse `304 Not Modified` ne la portent pas ;
- la politique autorise ce qui vient de l'adresse propre à LibreFolio et quelques exceptions dont l'application a
  besoin : les images de n'importe quelle adresse `https://` (les icônes des actifs et des courtiers sont un lien), les
  styles inline et le WebAssembly du lecteur PDF. Pour les développeurs, directive par directive :
  [La Content-Security-Policy et la protection des cadres](../../developer/architecture/security/response-headers.md#managed-headers) ;
- les scripts inline de l'application web sont autorisés par leurs empreintes, comme dans la politique appliquée : après
  avoir reconstruit l'application web à partir des sources, vous n'avez pas besoin de redémarrer LibreFolio ;
- chaque ligne que cette politique ajoute à la console dit ce qu'elle **aurait** bloqué : rien ne l'a été. Un script que
  la politique appliquée bloque a sa propre ligne : [Un script que vous n'avez pas envoyé](csp.md#csp-blocked-script).

C'est la vérification `platform.csp_report_only` des [vérifications au démarrage](startup_checks.md#startup-checks). Elle passe
toujours, et le journal n'en dit rien ; **Paramètres › Administration › Sécurité** la liste parmi les
[vérifications réussies](../settings/security_tab.md#security-passed) :

| Interrupteur | L'onglet dit |
| --- | --- |
| Activé | Une ligne indiquant que les pages de l'application web portent une politique en mode rapport seul. |
| Désactivé, sur une installation personnelle | *Aucune Content-Security-Policy en mode rapport seul : le réglage par défaut d'une installation personnelle.* |
