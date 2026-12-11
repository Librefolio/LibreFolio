# 🔎 Préférences de recherche : JustETF et Borsa Italiana {: #search-preferences }

Deux paramètres **Personnels** déterminent les lignes que vos propres recherches affichent. Les deux affichent tout tant que vous n'avez pas choisi d'autre option.
Ni les changements de prix, ni un actif que vous possédez déjà, ni aucun instrument ne disparaît : chacun existe dans chaque devise ou
langue, et une préférence ne conserve qu'une seule de ses lignes.

| Plugin | Paramètre | Choix | Ce que cela change dans **Rechercher en Ligne** |
|---|---|---|---|
| **JustETF** | **Devise préférée** | **Toutes les devises** (par défaut), 🇪🇺 EUR, 🇺🇸 USD, 🇨🇭 CHF, 🇬🇧 GBP | Avec une devise, chaque fonds apparaît une fois, dans cette devise. Avec **Toutes les devises**, chaque fonds apparaît quatre fois, une fois par devise |
| **Borsa Italiana** | **Langue préférée** | **Les deux langues** (par défaut), 🇮🇹 italien, 🇬🇧 anglais | Avec une langue, chaque instrument apparaît une fois, avec son nom et ses détails dans cette langue. Avec **Les deux langues**, l'italien d'abord, puis l'anglais. Le site web de Borsa Italiana est interrogé de la même manière |

Définissez-les ici, sous **JustETF** et **Borsa Italiana**, ou avec **Configurer** dans la boîte de dialogue de l'actif
lorsque ce fournisseur est sélectionné.

!!! info "La devise préférée de CoinGecko fonctionne autrement"

    **CoinGecko** dispose aussi d'une **Devise préférée** personnelle. Sa recherche affiche toujours chaque cryptomonnaie une fois, dans cette devise
    (EUR par défaut), et cette devise devient la devise de cotation d'un actif que vous créez à partir d'un résultat. Voir
    [CoinGecko](../../assets/providers/coingecko.md#preferred-currency).

---

## 👑 La couronne dans les résultats de JustETF {: #crown }

👑 indique la devise propre d'un fonds, celle dans laquelle sa NAV est calculée : pas nécessairement celle dans laquelle vous négociez. Une ligne en
bas des résultats l'indique : *👑 la devise du fonds*.

Avec une devise préférée, 👑 n'apparaît que sur les fonds calculés dans cette devise : avec 🇪🇺 EUR, un fonds calculé en
dollars américains n'affiche que le drapeau 🇪🇺.

Fonctionnement de la devise d'un actif justETF : [Choisir la devise dans la recherche](../../assets/providers/justetf.md).

---

## 🔗 Voir aussi {: #related }

- 📡 **[justETF](../../assets/providers/justetf.md)** et 🇮🇹 **[Borsa Italiana](../../assets/providers/borsa-italiana.md)** — Les deux fournisseurs
- 🛠️ **[Configurer, depuis un actif](configure.md)** — Les mêmes paramètres, depuis la boîte de dialogue de l'actif
