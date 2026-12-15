# <img src="https://cdn.prod.website-files.com/66289cd2c30bc8d40bd60733/66f526a076ad61485c78771c_favicon.png" alt=""> Freetrade

!!! info "Beta"

    Ce plugin est en **Bêta** — testé avec des fichiers d'exemple, mais des cas particuliers peuvent exister.

## 📥 Comment exporter

Pour exporter votre relevé de transactions depuis Freetrade :

1. Ouvrez l'**application Freetrade** sur votre appareil mobile (ou accédez au portail web si disponible).
2. Appuyez sur l'icône **Compte** dans le coin supérieur.
3. Faites défiler vers le bas et sélectionnez **Activité**.
4. Appuyez sur le bouton **Exporter** (généralement représenté par une icône de téléchargement ou de partage dans le coin supérieur).
5. Sélectionnez **CSV** comme format, choisissez votre plage de dates et exportez le fichier. Envoyez-le sur votre ordinateur.

<div class="screenshot-container" style="max-width: 600px; margin: 1rem auto;">
 <!-- [Screenshot Placeholder: Freetrade App - Account Activity Export CSV view] -->
</div>

## ⚠️ Pièges courants

!!! warning "Export Format"

    Assurez-vous de demander l'exportation **CSV** brute. Les PDF ou le scraping des transactions ne passeront pas la validation.

## 📝 Notes

- Courtier basé au Royaume-Uni.
- Prend en charge les transactions sur actions et d'ETF, les dividendes, les intérêts sur les liquidités (`INTEREST_FROM_CASH`, importés comme une transaction Intérêts), les dépôts d'espèces et les retraits.
- Sur un achat ou une vente, le `Stamp Duty` devient un **Impôt** et le `FX Fee Amount` des **Frais**, chacun [lié à la transaction](../form.md#linked-charges) et nommé dans sa description. La trésorerie de la transaction est le `Total Amount` du fichier sans eux. Cela vaut à partir de cette version : les transactions importées avant ne sont pas modifiées.
- Un dividende dans la devise de votre compte, avec impôt retenu, est importé brut, avec une ligne **Impôt**
  [liée](../form.md#linked-charges), même quand l'impôt en prend la totalité. Les deux chiffres sont ceux du fichier.
- Un dividende versé dans une autre devise est le `Total Amount` que vous avez reçu, net d'impôt, sans ligne Impôt.
- Une **action gratuite** (`FREESHARE_ORDER`) est importée comme une transaction **Récompense** : l'action que vous avez reçue, sans trésorerie, au
  `Price per Share in Account Currency` du fichier. Cette valeur est à la fois son coût d'achat et votre revenu. Si ce
  prix est vide, la valeur vous revient : la ligne reçoit une tâche bloquante demandant la valeur d'une seule unité le jour où
  elle a été reçue, et elle n'est pas importée tant que vous ne l'avez pas saisie.
- Une ligne avec un montant et sans devise est laissée de côté, avec un avertissement : la devise n'est jamais devinée.
- Prise en charge complète multi-devises pour les actifs en GBP, EUR et USD.

??? info "Données d'une version antérieure"

    Un dividende dans la devise du compte peut être le montant net, sans ligne **Impôt**. La trésorerie est juste. Pour obtenir les lignes séparées, supprimez ces transactions et importez à nouveau le fichier :
    importer la même période sans les supprimer ajoute ces opérations une seconde fois.
