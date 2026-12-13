# <img src="https://www.directa.it/favicon.ico" alt=""> Directa SIM

## 📥 Comment exporter

LibreFolio prend en charge les formats **CSV** et **XLSX** (Excel) exportés depuis Directa SIM. Les captures d'écran ci-dessous proviennent de la version bureau, mais les étapes sont similaires sur mobile.

### Step 1 — Ouvrir la liste des mouvements

Connectez-vous à [Directa](https://www.directatrading.com) et cliquez sur l'onglet **CONTO** (❶). Cliquez ensuite sur l'icône filtre/mouvements à gauche (❷) et sélectionnez la période souhaitée — ex. **6M** (❸).

![Directa SIM — onglet CONTO, liste des mouvements, sélecteur de période](../../../static/broker-guides/directa/Directa_1.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

### Step 2 — Exporter en CSV ou Excel

Cliquez sur l'icône d'exportation (l'icône du tableur avec le **X** vert) en haut du tableau. Dans la boîte de dialogue, sélectionnez **File separato da virgole (csv)** (ou l'option Excel) et cliquez sur **ESTRAI**.

![Directa SIM — boîte de dialogue d'exportation, option CSV sélectionnée](../../../static/broker-guides/directa/Directa_2.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

Enregistrez le fichier et importez-le dans LibreFolio. Si vous choisissez le CSV, ne l'ouvrez pas et ne le réenregistrez pas dans Excel au préalable, car cela peut altérer le formatage des nombres.

## 📝 Notes

- Prise en charge des transactions d'actions, d'obligations et d'ETF, des dividendes, des impôts (*ritenute fiscali*) et des frais de transaction.
- Importe aussi les coupons d'obligations (*Cedola*) comme **Intérêts**, les lignes *Coupon* comme **Dividende**, les versements (*Conferimento*, *Bonifico*) comme **Dépôt** et les retraits (*Prelievo*) comme **Retrait**.
- **Frais liés à leur opération.** Chaque charge est [liée](../form.md#linked-charges) à l'unique ligne pour laquelle elle a été payée :
    - une commission (*Commissioni*) ou une taxe Tobin, à l'achat ou à la vente portant la même référence d'ordre (*Riferimento ordine*) ;
    - une retenue libellée « Rit.… » avec une référence d'ordre, comme « Rit. etf », à la vente de cet ordre ;
    - une retenue libellée « Rit.… » sans référence d'ordre, comme « Rit.cedola obb. » ou « Rit.provento etf », au dividende ou au coupon de la même date et du même titre.

    Sans une telle ligne, ou avec plusieurs, la charge reste des **Frais** ou un **Impôt** à part entière, comme le droit de timbre (*Bollo*) et les autres impôts. Charges déjà enregistrées sans lien : [Frais issus d'un import](../linked-charges/index.md#import).
- **« Rit.provento etf » est un Impôt**, lié à son dividende comme ci-dessus.
- Les formats **CSV** et **XLSX** (Excel) sont pris en charge — pas ods.
- Les opérations de compte sont libellées en EUR.
- Les lignes que LibreFolio ne peut pas lire (trop peu de colonnes, une date qu'il ne comprend pas, un type d'opération manquant ou inconnu) ne sont pas importées : elles sont listées dans un avertissement ambre lors de l'import, avec un lien pour ouvrir une issue sur GitHub.
- L'exportation couvre jusqu'à 3 000 lignes par fichier. Pour des historiques plus longs, exportez plusieurs périodes et importez-les successivement.

??? info "Données d'une version antérieure"

    Une ligne « Rit.provento etf » importée par une version antérieure est un dividende au montant positif. Supprimez une fois ces dividendes et importez à nouveau le fichier : l'**Impôt** arrive comme une ligne à part entière, puisque son dividende est déjà enregistré, et vous pouvez le lier depuis la barre de sélection.

## 🚧 Limitations connues

- **Autres retenues sans référence d'ordre.** Le rattachement d'une retenue à son dividende ou à son coupon par date et titre n'a été vérifié sur des relevés réels que pour « Rit.cedola obb. » et « Rit.provento etf ». Un autre libellé « Rit.… » sans référence d'ordre suit la même règle, mais n'a pas encore été vu sur un export réel : vérifiez-le dans l'aperçu de l'import.
- **Quelque chose ne va pas ?** [Ouvrez une issue](https://github.com/Librefolio/LibreFolio/issues) avec un fichier d'exemple anonymisé.

