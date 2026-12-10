# 🔌 Fournisseurs : ordre dans la recherche et fournisseurs actifs

## 🥇 L’ordre des fournisseurs de cours dans la recherche {: #provider-order }

Lorsque vous créez un actif, la recherche interroge tous les fournisseurs de cours en même temps et liste les résultats fournisseur par fournisseur. Chaque fournisseur déclare son niveau, **premium** (une source pour laquelle une instance se porte garante, comme des données sous licence) ou **communautaire** (par défaut), ainsi que sa priorité au sein de ce niveau. Les résultats des fournisseurs premium viennent en premier. Aucun des fournisseurs livrés avec LibreFolio n’est premium, donc, sans fournisseur premium, la recherche conserve son ordre.

**Où** : dans le fichier `.env` de LibreFolio. Redémarrez LibreFolio après une modification : le serveur reçoit les variables de `.env` à son démarrage et les applique à partir de la recherche suivante.

| Variable | Valeur par défaut | Ce qu’elle fait |
| --- | --- | --- |
| `LIBREFOLIO_ASSET_PROVIDERS_PREMIUM` | _non définie_ | Les fournisseurs à considérer comme premium, par code, séparés par des virgules, par exemple `yfinance,justetf` : exactement ceux-ci, quelles que soient leurs déclarations. Non définie : ce que chaque fournisseur déclare. |
| `LIBREFOLIO_ASSET_PROVIDERS_ORDER` | _non définie_ | Les fournisseurs à lister en premier, dans cet ordre, par code, séparés par des virgules ; les autres suivent dans leur ordre déclaré. Les fournisseurs premium viennent toujours avant les autres. Non définie : ce que chaque fournisseur déclare. |

- Les codes des fournisseurs livrés avec LibreFolio sont `yfinance`, `justetf`, `borsa_italiana`, `coingecko`, `css_scraper` et `scheduled_investment` ; un fournisseur que vous ajoutez possède le sien. La casse et les espaces autour des codes n’ont pas d’importance.
- Un code qu’aucun fournisseur ne possède est ignoré, et le serveur le journalise une fois.

---

## 🔌 Les fournisseurs actifs {: #enabled-providers }

Par défaut, tous les fournisseurs de cours, tous les fournisseurs de taux de change et tous les enrichisseurs (une source du profil de l’actif) livrés avec LibreFolio, ou qui lui sont ajoutés, sont actifs. Une instance peut n’en conserver que quelques-uns : les autres n’existent alors pas pour elle. Ils ne sont pas listés, pas interrogés, pas proposés lorsque vous affectez un fournisseur à un actif ou à une route de taux de change, et leurs paramètres ne sont pas affichés. Un fournisseur apporté par une mise à jour reste désactivé jusqu’à ce que vous le listiez.

**Où** : dans le fichier `.env` de LibreFolio. Redémarrez LibreFolio après une modification : le serveur reçoit les variables de `.env` à son démarrage.

| Variable | Valeur par défaut | Ce qu’elle fait |
| --- | --- | --- |
| `LIBREFOLIO_ASSET_PROVIDERS_ENABLED` | _non définie_ | Les fournisseurs de cours à conserver, par code, séparés par des virgules, par exemple `yfinance,justetf`. Non définie : tous. |
| `LIBREFOLIO_FX_PROVIDERS_ENABLED` | _non définie_ | Les fournisseurs de taux de change à conserver, par code, séparés par des virgules, par exemple `ecb,fed`. Non définie : tous. Les taux saisis manuellement (`MANUAL`) restent toujours. |
| `LIBREFOLIO_ENRICHERS_ENABLED` | _non définie_ | Les enrichisseurs à conserver, les sources du profil de l’actif, par code, séparés par des virgules, par exemple `justetf`. Non définie : tous. Un actif lié à un enrichisseur laissé de côté conserve sa liaison et son profil, et n’est plus alimenté par celui-ci. |

- La casse et les espaces autour des codes n’ont pas d’importance. Un code qu’aucun fournisseur ne possède est ignoré, et le serveur le journalise une fois. Une liste composée uniquement de tels codes ne laisse aucun fournisseur actif (sauf `MANUAL`) : vérifiez le journal après une modification.
- Rien n’est supprimé. Un actif déjà affecté à un fournisseur que vous laissez de côté conserve son affectation et les cours enregistrés, et n’en reçoit pas de nouveaux. Un fournisseur laissé de côté n’est jamais interrogé pour les taux de change : une paire prend ses taux depuis sa route suivante, et ils sont enregistrés sous le nom du fournisseur qui les a fournis.
- Les paramètres partagés par plusieurs fournisseurs ou enrichisseurs (comme une clé API) disparaissent avec le dernier qui les lit.
