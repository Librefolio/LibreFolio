"""Math of the lots analysis, called by ``lots_analysis_service``.

Modules:

* ``prices`` — the daily market prices of an asset, and the reference price of a lot at its
  opening.
* ``conversions`` — the FX resolver, loaded once per request, and the conversions each view needs.
* ``economic_events`` — income and costs as FIFO engine inputs, their allocation to lots, and what
  is withheld when a rate is missing.
* ``histories`` — value and return of each lot over time, the asset's market price line; the asset's performance
  (``build_performance_history``, kept for TJ-P1).
* ``summary`` — a lot's figures: the cost of its open quantity, its value and P&L by direction, the summary.
* ``average_cost_lines`` — the per-broker and cumulative average cost history points.
* ``cost_basis`` — what each lot's cost is: known, a free reward (an airdrop, no cost) or not known; a lot not known
  has no gain and no return, a free reward a gain and no return (EX-L1).
* ``ownership`` — the replay read at the owner's share of each broker, each piece at the share of the broker that
  holds it, as the positions count it (J-43).

This package re-exports nothing: import a name from the module that defines it.
"""
