"""FIFO lots: custody fragments, closures, transfers, and the allocation of income and costs to lots.

Modules:

* ``models`` — input transactions, events, lots, fragments, closures, economic allocations, and the
  engine result.
* ``eligibility`` — the quantity a lot held on the record date of an income event, and the day whose holdings earn a
  cash income (the day before, or the last day held within 90 days for one paid after the position closed).
* ``engine`` — the replay of an asset's transactions into lots (``run_fifo_lot_engine``).
* ``events`` — the engine's events: transactions classified into dated events, and their order within a day.
* ``economics`` — the engine's economic stage: income and asset-linked costs allocated to the lots after the replay.

This package re-exports nothing: import a name from the module that defines it.
"""
