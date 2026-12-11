# 📧 Changer l’adresse e-mail d’un compte {: #set-email }

```bash
pipenv run ./dev.py user set-email <username> <new_email>
```

Le même changement que celui effectué en saisissant une nouvelle adresse e-mail dans le [Profil](../../../user/settings/profile/email-change.md#email-change) de l’utilisateur, sans son mot de passe : pour une personne qui ne peut pas changer elle-même son adresse, ou pour séparer deux comptes qui en partagent une ([Deux comptes avec la même adresse e-mail](../../cli_tools/email_case_conflict.md#email-case-conflict)).

- 🔤 Une adresse n’appartient qu’à un seul compte, quelles que soient les majuscules : `Anna@example.com` et `anna@example.com` sont la même adresse. Seules les lettres A-Z sont comparées ainsi, pas les lettres accentuées : `Émile@example.com` et `émile@example.com` sont deux adresses différentes.
- 🚪 Une nouvelle adresse déconnecte le compte de tous les appareils, annule tous les liens de réinitialisation de mot de passe et tous les liens de changement d’adresse e-mail en attente, et est enregistrée comme non vérifiée ; le compte peut toujours se connecter. Elle ne touche pas au mot de passe. La même adresse avec d’autres majuscules change seulement son écriture : personne n’est déconnecté et elle reste vérifiée.
- 👑 Sur l’administrateur initial encore en attente de son lien de configuration, la nouvelle adresse invalide aussi ce lien : le compte attend toujours, et [`user setup-link`](setup_link.md#setup-link) lui en donne un nouveau.

  Tant que `LIBREFOLIO_ADMIN_EMAIL` est définie, chaque démarrage du serveur redonne cette adresse au compte en attente : modifiez aussi la variable, sinon le démarrage suivant rétablit l’ancienne adresse et invalide également le nouveau lien.
- ❌ Refusé, avec le code de sortie `1` et sans rien modifier :
    - une adresse qu’un autre compte possède déjà, quelles que soient les majuscules (`Email already registered`) ;
    - une adresse qui est le nom d’utilisateur d’un autre compte, quelles que soient les majuscules (même erreur). Un compte créé par une version antérieure peut avoir un `@` dans son nom d’utilisateur ([Noms d’utilisateur avec un @](../accounts.md#usernames-with-at)) : si ce nom est devenu l’adresse de quelqu’un, la connexion, qui lit d’abord une adresse, ne trouverait plus ce compte ;
    - une adresse invalide (`Not an email address`) ;
    - un nom d’utilisateur inconnu (`User '<username>' not found`).
- ✅ Le nom d’utilisateur du compte lui-même n’est pas un obstacle : il peut devenir son adresse.
