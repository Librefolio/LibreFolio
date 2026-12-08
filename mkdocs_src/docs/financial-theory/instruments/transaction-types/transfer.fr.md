# 🔄 ![](../../../static/icons/transactions/transfer.png){: width="32" style="vertical-align: middle;" } Transfert d’actif

<div class="screenshot-container">
    <img class="gallery-img" data-category="transactions" data-name="form-modal-transfer" alt="Formulaire de transaction — TRANSFER">
</div>

**Les transferts d’actif** déplacent des titres entre comptes de courtage **sans vente**. La position quitte un courtier et arrive chez un autre — aucune trésorerie ne change de mains, et dans la plupart des juridictions, il ne s’agit pas d’un événement imposable.

---

## 🔑 Propriétés clés

| Propriété | De (source) | Vers (destination) |
|----------|---------------|-------------------|
| **Code** | `TRANSFER` | `TRANSFER` |
| **Effet sur la trésorerie** | — | — |
| **Effet sur l’actif** | ⬇️ Diminue | ⬆️ Augmente |
| **Courtier** | Courtier source | Courtier de destination |
| **Événement fiscal** | Variable selon la juridiction | Variable |

---

## 📊 Fonctionnement

Un transfert d’actif enregistre **deux écritures** : un débit chez le courtier source et un crédit chez le courtier de destination. Les deux référencent le **même actif** avec des quantités en miroir.

Scénarios courants :

- Déplacer des actions d’un courtier à un autre
- Hériter d’actifs
- Apports en nature à un autre type de compte (par ex., ISA, 401k)

!!! info "Conservation du coût de base"

    Lors d’un transfert d’actif, le **coût de base d’origine** doit être conservé. Le transfert lui-même n’est pas un événement imposable dans la plupart des juridictions (bien que les règles varient). Dans LibreFolio, le volet entrant (quantité > 0) doit porter un coût de base, et un transfert sans coût de base est refusé (`costBasisRequired`). Par défaut, il s’agit du coût automatique (le prix de revient unitaire du cédant), et vous pouvez le remplacer par une **surcharge manuelle du coût de base**. Le volet sortant n’en prend aucun.

    Voir **[📊 Prix de revient unitaire (PRU)](../../technical-analysis/performance-metrics/weighted-average-cost.md)** pour savoir comment le coût de base automatique est calculé.

---

## 🔀 Relation avec les ajustements

Un transfert est stocké sous forme de deux lignes `TRANSFER`, une par courtier, chacune liée à l’autre via `related_transaction_id`. La scission de la paire transforme les deux lignes en `ADJUSTMENT` indépendants, et la promotion de deux ajustements les retransforme en transfert :

| Opération | Résultat |
|-----------|--------|
| **Scission** (dissocier) | Transfert → deux ajustements indépendants |
| **Promotion** (lier) | Deux ajustements → Transfert |

**Coût de base lors de la scission et de la promotion** : lors d’une scission, l’ajustement entrant conserve son coût de base, et l’ajustement sortant n’en a aucun : il n’a pas de valeur, donc chez le courtier émetteur, ses unités ne font que réduire la quantité et leur coût est comptabilisé comme une perte réalisée (voir [Ajustements sortants](adjustment.md#outgoing-adjustments)). Lors d’une promotion, tout coût de base stocké sur l’ajustement sortant est supprimé, car le côté émetteur d’un transfert n’en porte aucun.

**Contraintes de promotion** : même actif, courtiers différents, quantités opposées, et aucune des deux lignes n’est liée à un événement d’actif (une division, par exemple), car un transfert ne peut pas porter ce lien.

---

## 👵 Succession et courtiers sources non suivis

Un véritable `TRANSFER` nécessite deux courtiers dans LibreFolio : source et destination. Si le dossier source est en dehors de LibreFolio, il est préférable de modéliser le volet entrant comme un `ADJUSTMENT` positif sans mouvement de trésorerie, avec un `cost_basis_override` par unité, plutôt que comme un transfert apparié. Les lignes de succession Crédit Agricole (`GIRO ALTRO DOSSIER`, `VERS.TITOLI`) utilisent ce modèle : les titres hérités entrent en tant que capital en nature, aucun `DEPOSIT` de trésorerie n’est créé, et la causale d’origine reste dans la description à des fins d’auditabilité.

---

## 🔗 Voir aussi

- 📊 **[Prix de revient unitaire (PRU)](../../technical-analysis/performance-metrics/weighted-average-cost.md)** — Comment le coût de base est calculé lors des transferts
- 🏦 **[Virement](cash-transfer.md)** — Virements bancaires (liquidités, et non actifs)
- 💱 **[Conversion FX](fx-conversion.md)** — Change de devises
- 📊 **[Ajustement](adjustment.md)** — Corrections manuelles
