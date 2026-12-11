# 🔎 Préférences de recherche : JustETF et Borsa Italiana {: #search-preferences }

Tous deux sont des paramètres de type **Personnel**, et tous deux affichent tout jusqu’à ce que vous choisissiez autre chose. Ils choisissent seulement les lignes que vos propres recherches listent : aucun prix ne change, et un actif que vous possédez déjà ne change pas non plus. Aucun instrument ne disparaît non plus : chacun existe dans chaque devise ou langue, si bien qu’une préférence ne conserve qu’une de ses lignes.

| Plugin | Paramètre | Choix | Ce que cela change dans **Recherche en ligne** |
|---|---|---|---|
| **JustETF** | **Devise préférée** | **Toutes les devises** (par défaut), 🇪🇺 EUR, 🇺🇸 USD, 🇨🇭 CHF, 🇬🇧 GBP | Avec une devise, chaque fonds apparaît une fois, dans cette devise. Avec **Toutes les devises**, chaque fonds apparaît quatre fois, une fois par devise |
| **Borsa Italiana** | **Langue préférée** | **Les deux langues** (par défaut), 🇮🇹 Italien, 🇬🇧 Anglais | Avec une langue, chaque instrument apparaît une fois, dans cette langue : celle dans laquelle son nom et ses détails sont fournis. Avec **Les deux langues**, l’italien d’abord, puis l’anglais. Le site web de Borsa Italiana est recherché de la même manière quel que soit votre choix |

Définissez-les ici, sous **JustETF** et **Borsa Italiana**, ou avec **Configurer** dans la boîte de dialogue d’actif lorsque ce fournisseur est choisi.

**CoinGecko** possède aussi une **Devise préférée**, elle aussi de type **Personnel**, mais elle fonctionne autrement : sa recherche affiche toujours chaque crypto-monnaie une fois, dans cette devise (EUR par défaut), et cette devise devient la devise de prix d’un actif que vous créez à partir d’un résultat. Consultez [CoinGecko](../../assets/providers/coingecko.md#preferred-currency).

---

## 👑 La couronne dans les résultats JustETF {: #crown }

👑 marque la devise propre à un fonds, celle dans laquelle sa NAV est calculée — pas nécessairement celle dans laquelle vous négociez. Chaque fois qu’un résultat l’affiche, une ligne en bas de la liste l’indique : *👑 la devise propre du fonds*. Avec une devise préférée, 👑 n’apparaît que sur les fonds calculés dans cette devise : avec 🇪🇺 EUR, un fonds calculé en dollars américains affiche 🇪🇺 seul.

Fonctionnement de la devise d’un actif justETF : [Choisir la devise dans la recherche](../../assets/providers/justetf.md).
