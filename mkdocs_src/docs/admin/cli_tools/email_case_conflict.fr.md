# 🔤 Deux comptes avec la même adresse e-mail {: #email-case-conflict }

Une adresse e-mail n’appartient qu’à un seul compte, quelles que soient les majuscules.

Si la base de données d’une version antérieure contient deux comptes dont les adresses ne diffèrent que par les majuscules (`Anna@example.com` et `anna@example.com`), la mise à niveau s’arrête à la migration qui vérifie ce point et le serveur ne démarre pas.

Les migrations précédentes restent appliquées, aucun compte n’est modifié, le démarrage suivant reprend à partir de là. Le journal (ou la sortie de `db upgrade`) se termine par un résumé entre deux lignes de séparation : la raison, ce qu’il faut taper et la page du guide sur la base de données. Il nomme les comptes par id et nom d’utilisateur, jamais par adresse ; un `;` sépare un groupe du suivant :

```text
==============================================================================
LibreFolio did not start: its database could not be upgraded.

Email addresses must be unique regardless of case (release 1.3), and these
accounts share one apart from upper and lower case: #3 'anna', #8 'anna_work'.
…
```

LibreFolio ne fusionne jamais deux comptes : donnez une autre adresse à tous les comptes de chaque groupe sauf un, puis redémarrez LibreFolio.

=== "Sur l’hôte"

    Dans le terminal du serveur, dossier LibreFolio :

    ```bash
    pipenv run ./dev.py user set-email <username> <new_email>
    ```

=== "Docker"

    Dans le dossier de `docker-compose.yml`. Le serveur est le processus principal du conteneur, donc le conteneur ne reste pas actif et `docker compose exec` est inutile : utilisez un conteneur ponctuel.

    ```bash
    docker compose stop librefolio
    docker compose run --rm librefolio python dev.py user set-email <username> <new_email>
    docker compose start librefolio
    ```
