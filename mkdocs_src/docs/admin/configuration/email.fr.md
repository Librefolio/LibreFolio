# 📧 E-mail {: #email-variables }

- **Variables `LIBREFOLIO_SMTP_*`** : toutes expliquées dans [E-mail](../email.md#variables).

## `LIBREFOLIO_SMTP_HOST` {: #librefolio-smtp-host }

Facultative. Le serveur SMTP qui envoie les e-mails de LibreFolio, comme `smtp.example.com`.

**Valeur par défaut**: _non défini_ : e-mail désactivé.

## `LIBREFOLIO_SMTP_TLS` {: #librefolio-smtp-tls }

Comment la connexion au serveur SMTP est chiffrée : `starttls`, `tls` ou `none`. Voir [Modes de chiffrement](../email.md#encryption-modes).

**Valeur par défaut**: `starttls`.

## `LIBREFOLIO_SMTP_PORT` {: #librefolio-smtp-port }

Le port du serveur SMTP, uniquement lorsqu'il ne s'agit pas du port habituel de son mode de chiffrement.

**Valeur par défaut**: `587` avec `starttls`, `465` avec `tls`, `25` avec `none`.

## `LIBREFOLIO_SMTP_USER` {: #librefolio-smtp-user }

L'identifiant de connexion au serveur SMTP, défini avec `LIBREFOLIO_SMTP_PASSWORD` ([Secrets](../configuration_secrets/secrets.md#secrets)).

**Valeur par défaut**: _non défini_ : pas d'identifiant de connexion.

## `LIBREFOLIO_SMTP_FROM` {: #librefolio-smtp-from }

L'expéditeur des e-mails, requis dès qu'un serveur est défini.

**Valeur par défaut**: _non défini_.

## `LIBREFOLIO_SMTP_REPLY_TO` {: #librefolio-smtp-reply-to }

Où vont les réponses aux e-mails de LibreFolio.

**Valeur par défaut**: _non défini_ : les réponses vont à l'expéditeur.

## `LIBREFOLIO_SMTP_MAX_PER_HOUR` {: #librefolio-smtp-max-per-hour }

Combien d'e-mails l'instance peut envoyer par heure, par processus serveur.

**Valeur par défaut**: `50`.

## `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` {: #librefolio-signup-emails-per-address }

Combien d'e-mails d'inscription une adresse cliente peut déclencher par heure, par processus serveur : un nombre entier, au moins 1. Voir [Limites sur les e-mails d'activation et de réinitialisation du mot de passe](../email_flows/activation_limits.md#activation-limits).

**Valeur par défaut**: `20`.

Un seul compteur pour les inscriptions, **Renvoyer le lien** et **Mot de passe oublié ?**. Au-delà de la limite, un nouveau compte est créé et attend, et son e-mail est retenu.
