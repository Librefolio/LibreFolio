# 🧬 Correcting a Saved Row

How a saved row is corrected without breaking its links, and why a Reward never changes type. Part of
[Linked Charges](index.md).

## 🧬 Clone: correcting type, asset and broker {: #clone }

A saved row cannot change its broker or its asset, and changes its type only inside its swap group. That is
[P1](changes.md#principles), and it is what keeps saved links valid. The way to correct any of the three is
**Clone**: copy the row as a new one, fix the copy, then delete the original.

```mermaid
flowchart LR
    A["Saved buy 10 with its fee 11"] -->|Clone| B["New buy, new fee under it"]
    B -->|"New asset on the copy"| C["The fee copy follows"]
    C -->|"Save All"| E["The copies are saved"]
    A -->|"Delete"| D["Panel: keep or delete fee 11"]
```

- **Cloning a parent** brings its linked charges along, linked under the copy (`wireClonedRows`, `cloneChargesUnder`).
  The copy and its charges form an all-new group, so a new asset or broker on any of them moves the whole group, and
  the save passes.
- **What is copied** is the structure the workspace shows now: charges already «del» or «unlink» are not copied.
  Every copy keeps the date of its original.
- **Throwing the parent's copy away** in the workspace also drops the charge copies nobody touched
  (`isUntouchedClone`).
- **Cloning a charge alone** gives a free charge, linked to nothing. Whether it belongs to the original parent or
  elsewhere is the user's call, with «Link».
- **Deleting the original** goes through the usual delete panel, which asks what to do with its charges.

The same path fixes an old charge saved without an asset that should sit under a trade ([rule 3](rules.md#the-eight-rules)):
clone it with the trade's asset, link the copy, delete the original. Nothing is changed automatically.

## 🎁 Why the Reward has no type pair {: #reward }

A REWARD (staking, airdrop: units received with no cash) is in no swap group. Its `charge_role` is `parent` (a staking
reward has its tax), so a FEE or a TAX can be linked to it. A saved REWARD stays a REWARD.

- **Not a DIVIDEND.** A dividend is cash income with no quantity. A reward is units with no cash
  (`cash_mode: forbidden`, `quantity_mode: required`). The two rows do not share their fields, which is what a swap
  group requires.
- **Not an ADJUSTMENT.** The fields look alike (asset and units, no cash), but the meaning differs. A reward is income
  at its value on receipt (`financial_math/income.py`), and its cost basis must be stated (`cost_basis_auto: False`).
- **An adjustment** is not income, and it can link to an asset event (`event_compatible`), which a reward cannot. A
  swap would silently change the income, the cost rule and the event link.

To correct a reward recorded under the wrong type: Clone, set the other type on the copy, delete the original.
