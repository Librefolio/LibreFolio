# 🗺️ Définir la description, les secteurs et les pays {: #set-sector-and-country-distributions }

La description ainsi que les distributions sectorielle et géographique font partie du **profil** de l'actif. Les
enrichisseurs de l'actif les remplissent lorsqu'ils le peuvent ; pour les autres actifs, définissez-les vous-même. Les
distributions alimentent les graphiques d'allocation du tableau de bord et l'export IA. Pour choisir les enrichisseurs (le
bouton **Enrichisseurs** à côté d'**Interroger le fournisseur**) et pour le reste du profil, voir
[Profil](../detail/profile/index.md).

- **La description** est le champ **Description** du formulaire de l'actif. Ce que vous y saisissez est
  enregistré avec l'actif, comme une modification de son profil.
- **Les secteurs et les pays** se trouvent dans la fenêtre **Données du profil** :
    - dans le formulaire de l'actif, cliquez sur la ligne **Données du profil**, sous la description. La fenêtre s'ouvre par-dessus le formulaire ;
      **Conserver les modifications** renvoie vos modifications au formulaire, qui les enregistre avec l'actif,
      et la ligne les compte d'ici là ;
    - sur la page de l'actif, cliquez sur **Modifier les données** dans l'onglet **Profil**. Là, **Tout enregistrer** les enregistre
      en une fois.

Dans la fenêtre, **Distribution sectorielle** et **Distribution géographique** listent chacune une ligne par secteur
ou pays, avec son poids en pourcentage.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-distribution-editors" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="distribution-editor-sector" data-title="🏭 Distribution sectorielle" alt="Éditeur de distribution sectorielle dans la fenêtre Données du profil">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="distribution-editor-geographic" data-title="🌍 Distribution géographique" alt="Éditeur de distribution géographique dans la fenêtre Données du profil">
</div>

- **Ajouter un secteur** / **Ajouter un pays** ajoute une ligne : choisissez l'entrée, puis saisissez son poids.
- Le **Total** passe au vert à 100 %, à l'ambre lorsqu'il manque quelque chose, au rouge lorsque vous dépassez.
- **Équilibrer à 100 %**, une action de ligne, reporte tout l'écart sur cette ligne. Cochez plusieurs lignes et la
  barre de la ligne de titre de la section propose **Équilibrer** avec leur nombre : elle répartit l'écart entre
  elles, proportionnellement à leurs poids. À un total de 100 %, il n'y a pas d'écart, et l'action n'apparaît pas.
  **Supprimer** dans la même barre retire les lignes cochées, après confirmation.
- **Retirer** supprime une ligne, **Interroger la source** récupère la distribution des enrichisseurs, et **Importer un CSV**
  en charge une depuis un fichier. Retirer la dernière ligne efface la distribution à l'enregistrement.

## 📥 Importer une distribution depuis un CSV {: #importing-a-distribution-csv }

**Importer un CSV** attend un en-tête `name,weight`, puis une ligne par pays ou secteur, avec des poids en
pourcentage :

```csv
name,weight
USA,60
Italy,40
```

- Les **noms** doivent correspondre exactement, sans tenir compte de la casse ni des espaces environnants. Pays : un code ISO
  (`IT`, `ITA`) ou le nom dans votre langue. Secteurs : la clé du secteur (comme `Government Bonds`)
  ou le nom dans votre langue.
- Les **poids** vont de `0` à `100` et doivent totaliser 100 (à 0,005 point près) ; chaque nom apparaît
  une fois.
- L'import est **tout ou rien** : une seule ligne erronée le bloque. En cas de succès, il **remplace** toute la
  distribution.

!!! warning "Virgules décimales"

    Le séparateur, `,` ou `;`, est lu dans l'en-tête. Avec `,`, la ligne `Italy,12,5` est lue
    silencieusement comme `12`. Utilisez `;` partout (`name;weight`, puis `Italy;12,5`), mettez la valeur entre guillemets
    (`Italy,"12,5"`), ou écrivez `Italy,12.5`.
