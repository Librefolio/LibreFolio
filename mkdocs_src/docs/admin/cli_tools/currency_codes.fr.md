# 💱 Codes de devise qui ne sont pas des codes ISO {: #currency-codes }

LibreFolio n’enregistre une devise que sous forme de code alphabétique ISO 4217 (`EUR`, `USD`). Une base de données d’une version antérieure peut aussi contenir un nom ou un code numérique, enregistré tel qu’écrit : `Euro`, `978`.

Une telle valeur est toujours lisible, mais une modification qui enregistre à nouveau sa ligne est refusée tant que le code n’est pas corrigé, et ses montants ne sont pas additionnés à ceux du code ISO : `978` et `EUR` forment deux soldes. Une sauvegarde restaurée peut réintroduire de telles valeurs.

Peu après chaque démarrage, le journal avertit lorsque la base de données en contient ; LibreFolio ne les modifie pas de lui-même :

```text
Stored currency codes that are not ISO 4217 codes: an edit of their rows is refused until they are corrected (./dev.py db currencies lists them)
```

**Sur l’hôte** ou **dans Docker avec le serveur en cours d’exécution** (`docker compose exec librefolio python dev.py db currencies`) :

```bash
# Où chaque valeur est stockée, combien de lignes la contiennent et le code ISO qu’elle représente
pipenv run ./dev.py db currencies

# Un autre fichier de base de données, par exemple une copie
pipenv run ./dev.py db currencies /path/to/copy/app.db
```

La commande liste les valeurs sans rien modifier.

- 🔎 Chaque ligne nomme l’emplacement (`transactions.currency`, `assets.currency`, les étapes d’une route FX, les paramètres d’un fournisseur, la devise de base d’un utilisateur…), la valeur, le nombre de lignes qui la contiennent et le code ISO qu’elle représente : `978` correspond à `EUR`, `US DOLLAR` à `USD`.
- ➖ Un tiret : aucun code unique. Un nom partagé par deux devises (`Bolívar Soberano` : `VED` ou `VES`), une valeur qui n’est pas une devise, ou un code qui compte des centimes plutôt que des unités (`GBX`, `ZAC`, `ILA`), à ne jamais renommer simplement.
- 🔤 Un code en minuscules ou avec des espaces (`eur`) est aussi listé : la bonne devise, sous une forme que les comparaisons exactes ne repèrent pas.
- 🧱 Une valeur enregistrée sous forme d’octets bruts ou de texte qui n’est pas de l’UTF-8 valide, ce que seule une base endommagée ou fabriquée à la main contient, apparaît dans la notation SQLite (`X'455552'`) avec un tiret : ce n’est jamais un code.
- 🚦 Code de sortie `0` lorsque tous les codes sont ISO, `1` lorsqu’elle en liste certains, `2` lorsqu’elle ne peut pas lire la base de données.
