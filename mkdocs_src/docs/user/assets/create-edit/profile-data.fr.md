# 🗺️ Définir la description, les secteurs et les pays {: #set-sector-and-country-distributions }

La description ainsi que les distributions sectorielle et géographique font partie du **profil** de l'actif. Les
enrichisseurs de l'actif les remplissent lorsqu'ils le peuvent ; pour les autres actifs, définissez-les vous-même. Les
distributions alimentent les graphiques d'allocation du tableau de bord et l'export IA.

Pour choisir les enrichisseurs (le bouton **Enrichisseurs** à côté d'**Interroger le fournisseur**) et pour le reste
du profil, voir [Profil](../detail/profile/index.md).

---

## ✏️ Où les modifier

- **La description** est le champ **Description** du formulaire de l'actif. Elle est enregistrée avec l'actif.
- **Les secteurs et les pays** se trouvent dans la fenêtre **Données du profil**, qui s'ouvre à deux endroits :
    - dans le formulaire de l'actif, la ligne **Données du profil**, sous la description. **Conserver les modifications**
      renvoie vos modifications au formulaire, qui les enregistre avec l'actif ;
    - sur la page de l'actif, **Modifier les données** dans l'onglet **Profil**. Là, **Tout enregistrer** les enregistre
      en une fois.

<div class="lf-screenshot-carousel" data-carousel="carousel-assets-distribution-editors" data-carousel-interval="6000" data-show-titles="true" style="margin: 1rem 0 2rem 0;">
    <img class="gallery-img lf-screenshot-carousel-item is-active" data-category="assets" data-name="distribution-editor-sector" data-title="🏭 Distribution sectorielle" alt="Éditeur de distribution sectorielle dans la fenêtre Données du profil">
    <img class="gallery-img lf-screenshot-carousel-item" loading="lazy" data-category="assets" data-name="distribution-editor-geographic" data-title="🌍 Distribution géographique" alt="Éditeur de distribution géographique dans la fenêtre Données du profil">
</div>

## ⚖️ Remplir une distribution

**Distribution sectorielle** et **Distribution géographique** listent chacune une ligne par secteur ou pays, avec son
poids en pourcentage.

1. **Ajouter un secteur** / **Ajouter un pays** ajoute une ligne : choisissez l'entrée, puis saisissez son poids.
2. Surveillez le **Total** : vert à 100 %, ambre lorsqu'il manque quelque chose, rouge lorsque vous dépassez.
3. Comblez l'écart avec **Équilibrer à 100 %**, une action de ligne qui reporte tout l'écart sur cette ligne. Ou cochez
   plusieurs lignes et cliquez sur **Équilibrer** dans la barre du titre de la section : elle répartit l'écart entre
   elles, proportionnellement à leurs poids.

**Retirer** supprime une ligne, et **Supprimer** dans la même barre retire les lignes cochées, après confirmation.
Retirer la dernière ligne efface la distribution à l'enregistrement. **Interroger la source** récupère la distribution
des enrichisseurs.

!!! example "Équilibrer deux lignes"

    USA 50 % et Europe 30 % font 80 %. Cochez les deux et cliquez sur **Équilibrer** : les 20 points sont répartis
    proportionnellement, si bien que USA passe à 62,5 % et Europe à 37,5 %.

---

## 📥 Importer une distribution depuis un CSV {: #importing-a-distribution-csv }

**Importer un CSV** charge une distribution depuis un fichier avec un en-tête `name,weight`, puis une ligne par pays
ou secteur, avec des poids en pourcentage :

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

---

## 🔗 Voir aussi

- 👤 **[Profil](../detail/profile/index.md)** — le profil de l'actif et ses enrichisseurs
- ➕ **[Créer et modifier des actifs](index.md)** — le formulaire de l'actif
