# 🖥️ Paramètres › Administration › E-mail {: #email-tab }

**Dans LibreFolio** : **Paramètres** (icône d'engrenage dans la barre latérale) › **Administration** › l'onglet
**E-mail**, après **Sauvegarde** (sur un téléphone : l'icône de bouclier, puis l'icône d'enveloppe). Seuls les administrateurs
le voient. L'icône de livre en haut ouvre le guide [E-mail](index.md).

Si l'e-mail fonctionne, combien d'e-mails restent pour cette heure et un e-mail de test à vous-même.

<div class="screenshot-container" style="max-width: 700px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="email" alt="L'onglet E-mail avec l'e-mail qui fonctionne : l'état Prêt, 47 e-mails sur 50 restants pour cette heure et le bouton Envoyer un e-mail de test"
         style="width: 100%; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.1);">
</div>

---

## 🚦 L'état {: #state }

| État | Ce que cela signifie | Ce qu'affiche l'onglet |
| --- | --- | --- |
| **Désactivé** | `LIBREFOLIO_SMTP_HOST` n'est pas définie : rien n'est envoyé. C'est la valeur par défaut. | Une courte explication et un renvoi vers ce guide. |
| **Prêt** | Toutes les variables peuvent être utilisées. | Les e-mails restants cette heure-ci, les messages applicables, l'adresse à partir de laquelle commencent les liens envoyés par e-mail et [sa vérification](#links-check), ainsi que **Envoyer un e-mail de test**. |
| **Ne fonctionne pas** | Une variable ne peut pas être utilisée : l'e-mail reste désactivé jusqu'à ce qu'elle soit corrigée. | Le problème, avec le nom de la variable en cause, et un rappel de redémarrer après la correction. |

!!! note "✅ Prêt ne signifie pas qu'un e-mail a déjà été délivré"

    **Prêt** signifie que toutes les variables peuvent être utilisées. LibreFolio ne contacte le serveur qu'au moment d'envoyer
    un e-mail : seul un e-mail de test prouve que le serveur accepte votre courrier.

- **Ne fonctionne pas** nomme un problème à la fois, le premier qu'il trouve : corrigez-le dans `.env`, redémarrez, puis
  regardez de nouveau. [Problèmes de configuration](../email_troubleshooting/configuration.md#configuration-problems) indique quoi
  vérifier pour chacun.
- Avec **Prêt**, l'onglet compte les e-mails restants, par exemple **Il reste 48 e-mails sur 50 pour cette heure** : les
  60 dernières minutes, et non l'heure pleine. Lorsqu'il n'en reste aucun, il indique dans combien de minutes le prochain peut partir.
  Avec plusieurs processus serveur, chacun compte les siens : l'onglet affiche le compteur du processus
  qui a répondu.
- L'avertissement de chiffrement apparaît lorsque `LIBREFOLIO_SMTP_TLS=none` pointe vers un serveur extérieur à votre
  réseau local : [Notes de sécurité](../email_troubleshooting/security.md#security).
- Un message concernant `LIBREFOLIO_PUBLIC_URL` apparaît lorsqu'elle n'est pas définie (information : les e-mails fonctionnent, mais aucun
  e-mail contenant un lien ne peut partir) ou qu'elle ne peut pas servir de base à un lien (avertissement) :
  [E-mails avec un lien](../email_flows/public_url.md#public-url).

---

## 🧭 L'adresse dans les liens envoyés par e-mail {: #links-check }

Avec l'état **Prêt** et une `LIBREFOLIO_PUBLIC_URL` utilisable, l'onglet affiche *Les liens des e-mails commencent
par …*, suivi de cette adresse, et vérifie depuis ce navigateur que **cette** instance y répond. C'est la même
vérification signée que dans les boîtes de dialogue d'invitation et de réinitialisation ([L'adresse serveur d'un lien](../users/share_link.md#server-address)).

| Message | Ce que cela signifie |
| --- | --- |
| *Vérification depuis cet appareil que cette instance répond à cette adresse…* | La vérification est en cours. |
| *Cette instance répond à cette adresse, depuis cet appareil.* | Parfait : les liens atteignent cette instance de LibreFolio, au moins depuis ici. |
| *Depuis cet appareil, un autre serveur répond à cette adresse, pas cette instance.* … | Quelque chose y répond, mais pas cette instance de LibreFolio. |
| *Cet appareil ne parvient pas à joindre cette instance à cette adresse.* … | Aucune réponse que ce navigateur ait pu lire : une adresse erronée ou fermée, un nom que cet appareil ne résout pas, aucune réponse en 8 secondes, un navigateur qui bloque l'accès d'une page publique à une adresse locale ou qui demande d'abord votre autorisation, ou une version plus ancienne de LibreFolio qui ne sait pas répondre à la vérification. |
| *Cette page utilise https:// alors que LIBREFOLIO_PUBLIC_URL commence par http://* … | Ce navigateur ne peut pas vérifier une adresse `http://` depuis une page `https://`, et les liens des e-mails circuleraient sans chiffrement : définissez la variable avec l'adresse `https://`. |
| *Ce navigateur ne parvient pas à lire LIBREFOLIO_PUBLIC_URL comme une adresse* … | Le navigateur lit les adresses un peu plus strictement que le serveur : les liens risquent de ne pas s'ouvrir. Vérifiez la valeur. |

!!! warning "📱 Cet appareil uniquement"

    La vérification s'exécute depuis le navigateur que vous utilisez : elle indique donc ce que voit cet appareil. Un VPN,
    une adresse IP directe, son DNS ou son réseau peuvent différer de ceux de vos utilisateurs : après un
    avertissement, vérifiez depuis un autre appareil avant de modifier la variable. **Vérifier à nouveau** relance la
    vérification, par exemple après un changement de réseau.

- La vérification s'exécute une fois à l'ouverture de l'onglet, pas après chaque e-mail de test. **Vérifier à nouveau** apparaît
  avec un avertissement.
- Rien n'est vérifié avec l'état **Désactivé** ou **Ne fonctionne pas**, ni lorsque `LIBREFOLIO_PUBLIC_URL`
  n'est pas définie ou ne peut pas être utilisée, ce que signale le message ci-dessus.

---

## ✉️ L'e-mail de test {: #test-email }

**Dans LibreFolio**, **Paramètres › Administration › E-mail**, avec l'état **Prêt** : **Envoyer un e-mail de test**
vous envoie un e-mail.

- **À votre adresse** : l'e-mail de votre compte, comme dans [Profil](../../user/settings/profile/index.md). Aucun champ
  ne permet d'en saisir une autre.
- **Dans votre langue** : celle de vos [Préférences](../../user/settings/preferences.md), sinon la
  **Langue par Défaut** de l'instance ([Paramètres globaux](../settings/index.md)), sinon l'anglais.
- **Ce qu'il contient** : son objet est **LibreFolio test email** en anglais. Le message nomme votre instance par
  l'adresse avec laquelle votre navigateur l'a atteinte, et non par `LIBREFOLIO_PUBLIC_URL`, et indique que, si vous pouvez le
  lire, LibreFolio peut envoyer des e-mails. Il est fourni en texte brut avec une version HTML.
- **Il compte dans la limite horaire**, même lorsque le serveur le refuse.

Le résultat apparaît sous le bouton. **E-mail de test envoyé à votre adresse** : le serveur SMTP a accepté le
message ; vérifiez votre boîte de réception et le dossier de spam. Sinon, l'onglet indique ce qui a échoué :
[Erreurs d'envoi](../email_troubleshooting/sending.md#sending-errors).

Pendant que LibreFolio dialogue avec le serveur, le bouton
affiche **Envoi…** : LibreFolio attend jusqu'à 20 secondes à chaque étape, si bien qu'un serveur qui ne
répond pas met du temps à échouer.
