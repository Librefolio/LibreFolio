# 📊 Appels et leurs limites {: #calls }

Chaque plugin qui appelle un service externe possède un bloc **Appels** dans son formulaire, après ses propres paramètres : le nombre d'appels
que ce LibreFolio a effectués vers ce service, et le nombre qu'il peut effectuer.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
    <img class="gallery-img" data-category="settings" data-name="plugin-group-coingecko"
         alt="La carte du compte CoinGecko vue par un administrateur : sous sa clé API et son forfait, le bloc Appels avec les cases Minute, Heure, Jour, Semaine et Mois, chacune avec 0 appel et un champ modifiable « Aucune limite »">
</div>

Chaque case compte les appels de sa fenêtre actuelle, à côté de sa limite : *412 / 2 000*, ou les appels seuls et
*Aucune limite*.

---

## 🕛 Fenêtres calendaires, en UTC {: #windows }

La journée recommence à 00:00 UTC, la semaine le lundi, le mois le 1er : une fenêtre correspond à un jour calendaire, et non aux dernières
24 heures. Les compteurs sont relevés à l'ouverture de la page et après un enregistrement : rechargez la page pour en voir de plus récents.

---

## ✏️ Définir une limite {: #set-a-limit }

Les limites sont des paramètres à l'échelle de l'instance : seul un administrateur les modifie. Les autres utilisateurs les voient en lecture seule, accompagnées de la mention
*Seul un administrateur peut changer les limites.*

1. Saisissez un nombre entier dans une case. Une case vide signifie l'absence de limite ; **0** arrête le plugin, et aucun appel n'est envoyé tant qu'un
   administrateur ne l'a pas modifiée.
2. Cliquez sur le bouton **Enregistrer** du formulaire.

!!! example "Une limite quotidienne"

    Vous définissez **Jour** sur *2 000*. Au 2 000e appel de la journée, la case devient ambre, avec *Limite
    quotidienne atteinte : 2 000 sur 2 000. Reprise le 18 novembre à 00:00 UTC.* Aucun appel n'est envoyé à ce
    service avant minuit UTC ; ensuite, les appels reprennent d'eux-mêmes.

    Les lignes des fenêtres Minute et Heure n'indiquent que l'heure.

---

## 🔒 Limites définies ailleurs {: #limits-elsewhere }

- **Définies par le serveur** : la case affiche sa valeur avec un cadenas, et sous les cases, *Mois — Défini par le serveur*
  ([Défini par le serveur](personal-and-instance.md#set-by-the-server)).
- **Une variable serveur dont la valeur est invalide** arrête le plugin : le formulaire l'indique en haut, en rouge, et la case indique
  *valeur non valide*. La variable doit contenir un nombre entier supérieur ou égal à 0, ou rien : un administrateur la corrige sur le
  serveur.
- **Un service hébergé** peut définir lui-même les limites : le bloc affiche alors uniquement les compteurs, et *Limite de l'instance atteinte : reprise …*
  lorsqu'une fenêtre est pleine.

---

## 🤝 Un compte partagé par plusieurs plugins {: #shared-account }

Les appels de chaque plugin qui utilise un compte partagé, comme celui de CoinGecko, sont imputés au compte. Ainsi, le bloc **Appels** se trouve sur la carte du compte, sous **Partagés**. Le formulaire de chaque plugin indique *Ses appels sont imputés au compte CoinGecko : le compteur
et les limites se trouvent là.*, et **Ouvrir** fait apparaître cette carte.

---

## 🔗 Voir aussi {: #related }

- 🔑 **[Obtenir et définir la clé CoinGecko](../coingecko-key.md)** — Le compte partagé et son forfait
- 🛠️ **[Paramètres des plugins pour les administrateurs](../../../admin/configuration_secrets/plugin_settings.md#plugin-settings)** — Les variables qui définissent les limites
