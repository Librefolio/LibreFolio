# 🔑 Changer le mot de passe

<div class="screenshot-container" style="max-width: 500px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="password-modal" alt="Changer le mot de passe">
</div>

Le bouton **Changer le mot de passe** (toujours disponible, aucun déverrouillage nécessaire) ouvre une **modale** exigeant :

1. Votre **mot de passe actuel** (pour vérification)
2. Un **nouveau mot de passe** qui respecte toutes les règles de la liste de vérification sous le champ : au moins 8 caractères, une lettre majuscule, une lettre minuscule, un chiffre et un caractère spécial — et il doit être différent du mot de passe actuel
3. La **confirmation** du nouveau mot de passe

La liste de vérification suit ce que vous tapez, et le serveur applique exactement les mêmes règles. Les lettres et les chiffres de n'importe quel alphabet comptent : `É` est une lettre majuscule, `é` une minuscule. Un caractère spécial est tout ce qui n'est ni une lettre, ni un chiffre, ni un espace, comme `!`, `_` ou `€`. Si le serveur refuse encore le nouveau mot de passe, la **modale** indique *Le mot de passe ne respecte pas les exigences de sécurité*, et la liste de vérification montre les règles manquantes.

Les mots de passe actuels erronés et les tentatives de connexion échouées avec votre nom d'utilisateur depuis la même adresse sont comptabilisés ensemble, comme pour [l'adresse e-mail](email-change.md#email-change) : après 10 échecs en 15 minutes, la modification est refusée même avec le bon mot de passe actuel, tout comme la connexion avec votre nom d'utilisateur depuis cette adresse, pendant 15 minutes au maximum. La **modale** indique alors *Trop de mots de passe erronés : patientez quelques minutes et réessayez.*, et conserve ce que vous avez saisi dans ses trois champs : réessayez une fois l'attente terminée.

Après la confirmation, votre session reste active — vous n'avez pas besoin de vous reconnecter. Tous les autres appareils connectés à votre compte sont déconnectés. Tout lien de réinitialisation de mot de passe qui vous a été envoyé avant la modification cesse de fonctionner.
