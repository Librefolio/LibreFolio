# <img src="https://www.xtb.com/favicon.ico" alt=""> XTB

!!! warning "Alpha — élaboré avec un utilisateur, en cours d'amélioration"

    Ce plugin est une **première version**, construite à partir d'un vrai rapport d'historique XTB, partagé dans
    [l'issue #86](https://github.com/Librefolio/LibreFolio/issues/86) : il contenait des dépôts et des achats d'ETF via un
    plan d'investissement. Les ventes, les dividendes, les impôts et les intérêts suivent les mêmes règles mais n'ont pas encore été
    observés dans un vrai rapport : vérifiez-les dans l'aperçu d'import, et signalez toute anomalie.

LibreFolio importe le **History report** d'XTB, le fichier Excel (`.xlsx`) qu'XTB génère depuis sa plateforme de
bureau et son application mobile.

## 📥 Comment exporter

XTB génère le rapport sur demande et le conserve dans une liste, depuis laquelle vous le téléchargez. Les étapes sont
les mêmes sur la plateforme de bureau et dans l'application : choisissez votre appareil ci-dessous. Les données
personnelles sont masquées dans les captures d'écran.

=== "Bureau"

    **Étape 1 — Ouvrez History et cliquez sur Export**

    Dans **My Trades**, ouvrez l'onglet **History** (l'élément entouré), puis cliquez sur **Export** en haut à
    droite (la flèche).

    ![XTB bureau — My Trades avec l'onglet History entouré et le bouton Export signalé par une flèche](../../../static/broker-guides/xtb/xtb_desktop_1.png){ style="border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Étape 2 — Créez un nouveau rapport**

    La fenêtre **History reports** liste les rapports que vous avez générés auparavant (chacun peut être
    téléchargé à nouveau). Cliquez sur **New report**.

    ![XTB bureau — fenêtre History reports, le bouton New report signalé par une flèche](../../../static/broker-guides/xtb/xtb_desktop_2.png){ style="max-height: 520px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Étape 3 — Choisissez la période et générez-le**

    Définissez **From** et **To**, laissez votre compte coché et cliquez sur **Generate**. Pour importer tout votre
    historique, indiquez en **From** le jour où vous avez ouvert le compte.

    ![XTB bureau — fenêtre New report avec les dates From et To soulignées et le bouton Generate signalé par une flèche](../../../static/broker-guides/xtb/xtb_desktop_3.png){ style="max-height: 520px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Étape 4 — Téléchargez-le**

    Lorsque le rapport est prêt, cliquez sur **Download report**. XTB enregistre un fichier `.xlsx` dont le nom
    commence par la devise du compte, par exemple `EUR_12345678_2025-01-01_2026-11-20.xlsx`.

    ![XTB bureau — Rapport prêt, le bouton Download report signalé par une flèche](../../../static/broker-guides/xtb/xtb_desktop_4.png){ style="max-height: 520px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

=== "Mobile"

    **Étape 1 — Ouvrez votre profil**

    Sur l'écran **Markets**, appuyez sur le bouton de profil en haut à gauche (la flèche).

    ![Application XTB — écran Markets, le bouton de profil en haut à gauche signalé par une flèche](../../../static/broker-guides/xtb/xtb_mobile_1.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Étape 2 — Ouvrez All operations history**

    Dans le menu du profil, appuyez sur **All operations history** (l'élément entouré).

    ![Application XTB — menu du profil, l'entrée All operations history entourée](../../../static/broker-guides/xtb/xtb_mobile_2.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Étape 3 — Appuyez sur le bouton de téléchargement**

    Sur l'écran **History**, appuyez sur le bouton de téléchargement en haut à droite (l'élément entouré).

    ![Application XTB — écran History, le bouton de téléchargement en haut à droite entouré](../../../static/broker-guides/xtb/xtb_mobile_3.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Étape 4 — Créez un nouveau rapport**

    **History reports** liste les rapports que vous avez générés auparavant. Appuyez sur **New report**.

    ![Application XTB — liste History reports, le bouton New report signalé par une flèche](../../../static/broker-guides/xtb/xtb_mobile_4.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Étape 5 — Choisissez la période et générez-le**

    Choisissez une plage (**All** importe tout votre historique) ou définissez **Date from** et **Date to**,
    laissez votre compte coché et appuyez sur **Generate report**.

    ![Application XTB — écran New report avec les champs Date from et Date to soulignés et le bouton Generate report signalé par une flèche](../../../static/broker-guides/xtb/xtb_mobile_5.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

    **Étape 6 — Téléchargez-le**

    Lorsque le rapport est prêt, appuyez sur **Download report** et envoyez le fichier `.xlsx` sur l'appareil
    sur lequel vous utilisez LibreFolio.

    ![Application XTB — Rapport prêt, le bouton Download report signalé par une flèche](../../../static/broker-guides/xtb/xtb_mobile_6.png){ style="max-height: 560px; width: auto; border-radius: 8px; box-shadow: 0 4px 16px rgba(0,0,0,0.15);" }

Importez ensuite le fichier dans LibreFolio : consultez le **[Guide d'import](how-to/index.md)**. Importez-le tel
qu'XTB l'a enregistré, sans l'ouvrir ni l'enregistrer à nouveau.

## 🔄 Ce qui est importé

Le rapport comporte trois feuilles. LibreFolio lit les transactions uniquement dans **Cash Operations** : **Closed
Positions** répète les ventes déjà listées dans cette feuille, et **Open Positions** est un instantané du jour, utilisé
pour la devise du compte et pour un contrôle.

| Dans **Cash Operations** (**Type**) | Importé comme |
|:----------------------------------|:------------|
| *Stock purchase* | **Achat** : la quantité issue du commentaire (`OPEN BUY 0.1941 @ 168.22`), le montant tel qu'écrit |
| *Stock sale* | **Vente** |
| *Deposit* / *Withdrawal* | **Dépôt** / **Retrait** |
| *Dividend* | **Dividende** |
| *Withholding tax*, *Free funds interests tax* | **Impôt** |
| *Free funds interests* | **Intérêts** |
| *Commission*, *Fee* | **Frais** |
| *Subaccount transfer* | Non importé (voir ci-dessous) |

Tout autre type (résultats CFD, swaps, scissions, transferts vers un autre compte XTB…) est écarté, et un
avertissement ambre liste ces lignes avec un lien pour ouvrir une issue sur GitHub.

**Les signes tels qu'écrits.** LibreFolio conserve le signe de chaque **Amount** : il ne l'inverse jamais. Un
*Withholding tax* dont le montant est positif est un impôt restitué : il est importé comme **Intérêts** « Tax refund », sur le même instrument, afin qu'il compte dans vos gains, et une note bleue liste ces lignes. Une ligne dont
le signe ne peut correspondre à son type d'aucune autre manière (un dividende ou un intérêt négatif, comme une correction, ou
des frais positifs) est écartée et listée dans l'avertissement ambre, pour que vous puissiez la vérifier.

## ⚠️ Bon à savoir

- **Devise du compte.** Chaque montant du rapport est dans la devise de votre compte, y compris pour un ETF coté en
  dollars : XTB l'a déjà converti. LibreFolio prend la devise dans la feuille **Open Positions** et enregistre chaque
  ligne dans cette devise, sans conversion.
- **Exécutions partielles.** Un commentaire comme `OPEN BUY 2/2.1541 @ 151.66` signifie 2 unités d'un ordre de 2,1541,
  exécuté en plusieurs fois : chaque partie est un **Achat** distinct, avec son propre montant.
- **Plans d'investissement.** Un compte XTB comporte des sous-comptes : **My Trades** et **Investment
  Plans**. Un dépôt arrive dans My Trades et passe aussitôt dans le plan, sous forme de deux lignes
  *Subaccount transfer* (une sortie, une entrée). L'argent ne quitte jamais votre compte : c'est pourquoi LibreFolio
  écarte les deux lignes. Une ligne de transfert sans sa contrepartie est listée dans l'avertissement ambre.
- **Positions ouvertes avant le rapport.** Si la quantité ouverte d'un ETF dans **Open Positions** diffère de ce que
  totalisent les achats et les ventes du rapport, une note bleue le signale : le rapport ne commence pas assez tôt.
  Générez-le à nouveau à partir du jour où vous avez ouvert le compte (dans l'application : **All**).
- **Dates.** XTB écrit chaque heure en UTC ; LibreFolio enregistre chaque opération à cette date.
- **Uniquement le rapport Excel.** LibreFolio ne lit pas le CSV *Cash Operations* de xStation 5
  (`ID;Type;Time;Symbol;Comment;Amount`), qu'XTB ne propose plus : générez le rapport Excel et importez-le tel quel.

??? info "Données d'une version antérieure"

    Les transactions qu'une version antérieure a importées depuis ce CSV restent telles quelles. Pour éviter de les
    compter deux fois, générez le rapport à partir du lendemain de la dernière transaction que vous avez importée, ou supprimez les
    transactions XTB créées par ce CSV et importez tout l'historique depuis le rapport.

## 🔗 Référence développeur

→ [Liste des fournisseurs BRIM](../../../developer/backend/brim/providers_list.md)
