# 💸 Capital versé et P&L total {: #deposited-capital-total-pnl-and-cash-pools }

## 💡 Aperçu du concept

**Base de capital** = capital économique cumulé apporté depuis l'origine :

$$
\mathrm{CapitalBaseline}(t)=
\sum_{\tau \leq t}\mathrm{ExternalCashFlow}(\tau)
+ \sum_{\tau \leq t}\mathrm{InKindCapital}(\tau)
$$

**P&L total** = toute la valeur générée au-delà des apports externes :

$$
\boxed{\mathrm{TotalPnL}(t) = \mathrm{NAV}(t) - \mathrm{CapitalBaseline}(t)}
$$

`InKindCapital` couvre les titres qui entrent ou sortent du périmètre sans liquidités :

- les lignes ADJUSTMENT entrantes portant un coût de base (`cost_basis_override`, non liées à une division), **au coût** : le coût qu'elles ajoutent à la position ; une ligne sortante ne compte jamais : elle n'a pas de valeur ([Ajustements sortants](outgoing-adjustments.md#outgoing-adjustments)) ;
- les jambes TRANSFER dont l'autre jambe n'est pas dans le périmètre — elle se trouve chez un courtier hors de la vue, est manquante ou n'a jamais été liée — **à la valeur de marché** à leur propre date : $+$ pour les titres reçus, $-$ pour les titres envoyés. Une jambe reçue avec un coût de base, pour un titre sans cotation et sans autre opération à sa date ou avant, donne au titre son prix : son propre coût, sous forme d'[estimation](../price-resolution.md#transfer-cost-estimate), donc à sa date sa valeur de marché est ce coût et la jambe est neutre. Un titre sans aucun prix à cette date — aucune cotation, aucun BUY ou SELL et aucune telle estimation à cette date ou avant — compte **au coût** à la place : le coût que la jambe déplace dans sa position, le coût qu'une jambe reçue ajoute ou le PRU qu'une jambe envoyée retire. Un coût inconnu compte pour zéro, comme dans le coût propre de la position. Tant que le coût de la position est complet, la NAV valorise la position à ce même coût et la jambe est neutre ; avec une partie du coût inconnue, la position n'a pas de valeur dans la NAV, mais la jambe déplace tout de même son coût connu, donc rien ne reste dans le capital une fois les unités parties. Rien ne compte si le titre ne peut pas être valorisé ce jour-là : il a un prix, mais le taux de change manque.

Ces lignes déplacent de la valeur sans liquidités : elles constituent du capital, et non un profit ou une perte. Un ADJUSTMENT sortant n'est pas du capital : il réalise une perte égale au PRU abandonné par sa position.

---

## 🎯 Ce qui compte

| Transaction | Effet sur la base de capital |
|------------|-----------------|
| DEPOSIT / WITHDRAWAL (non lié) | ✅ Oui |
| CASH\_TRANSFER / FX\_CONVERSION dont l'autre jambe est hors de la vue, manquante ou jamais liée (orpheline) | ✅ Oui, à hauteur de son montant, comme un dépôt ou un retrait |
| CASH\_TRANSFER / FX\_CONVERSION / TRANSFER avec les deux jambes dans la vue (paire interne) | ❌ Non. Par courtier, une paire entre deux courtiers déplace le capital de l'expéditeur vers le destinataire le jour d'arrivée, pour un total nul ([Transferts internes](broker-lines.md#internal-transfers-broker-lines)) |
| TRANSFER de titres dont l'autre jambe est hors de la vue, manquante ou jamais liée (orpheline) | ✅ Oui, en capital en nature à la valeur de marché à sa date, ou au coût pour un titre sans aucun prix |
| ADJUSTMENT entrant avec `cost_basis_override`, non lié à une division | ✅ Oui, en capital en nature au coût |
| ADJUSTMENT sortant | ❌ Non : il n'a pas de valeur et réalise une perte égale au coût de ses unités ([Ajustements sortants](outgoing-adjustments.md#outgoing-adjustments)) |
| ADJUSTMENT lié à une division | ❌ Non, simple remise à l'échelle de la quantité |
| BUY, SELL, DIVIDEND, INTEREST, FEE, TAX | ❌ Non |
| Variation du taux de change sur des liquidités détenues dans une autre devise (aucune transaction) | ❌ Non : c'est un résultat, faisant partie du P&L total ; les flux de capital (dépôts, retraits, jambes de liquidités orphelines) sont entrés dans la base au taux de leurs propres dates |

---

## 🔗 Voir aussi

- 💼 [NAV](../nav.md) — l'autre terme du P&L total
- 📊 [P&L période](../period-pnl/index.md) — version fenêtrée
- ⚙️ [Moteur de portefeuille](../index.md) — modèle mathématique complet
- 📈 [Vue d'ensemble des métriques de performance](../../index.md) — toutes les métriques de performance en un coup d'œil
