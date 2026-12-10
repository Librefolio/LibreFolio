---
title: "PPO was computed on simple averages: the library's default moving average is SMA"
category: problem
status: resolved
date: 2026-12-04
tags: [backend, signals, plugins, technical-analysis, pandas-ta, ppo, release-1.4]
related:
  - decisions/signal-backend-plugin-architecture
  - sources/perf-lanes-1-4-2026-12
---

# Problem: PPO on simple averages

## Symptom

The PPO signal plugin (Percentage Price Oscillator) drew its two lines and its histogram from simple moving averages.
By definition PPO uses exponential averages, like MACD: `100 × (EMA_fast − EMA_slow) / EMA_slow`. The values on the
charts and in AI Export were wrong. The plugin's user page already said EMA.

## Root Cause

The plugin called `ta.ppo(close, fast=…, slow=…, signal=…, talib=True)` without `mamode`. The default of
pandas-ta-classic is `sma`. The existing test compared the plugin against `talib.PPO` with TA-Lib's own default
`matype`, which is also SMA. So the test confirmed the mistake.

## Solution

`d7ff860ae` (04/12/2026, lane PERF-B, lot PPO-EMA):

- `mamode="ema"` in `ta.ppo`, with a comment;
- `implementation_version` from 2.0.0 to **3.0.0**, because the values change. The version travels with every signal
  result. AI Export component versions were not bumped: a component version follows its builder or payload, not new
  values from an unchanged builder;
- a hand-made test with eight invented closes and periods 2/3/2. Its expected values are worked out as fractions. It
  failed on 5 values of 6 before the fix. The TA-Lib comparison now asks for `matype=EMA`. The matrix pins `PPO: 3.0.0`.

CHANGELOG 1.4, 🐛 Fixed: «PPO uses exponential averages, as it is defined».

A detail worth knowing: each EMA is seeded with the simple mean of its own first window, as TA-Lib's `PPO` does with
`MA_Type.EMA`. TA-Lib's MACD instead aligns the fast average's seed with the slow one's. In the first points PPO
therefore differs slightly from `100 × MACD / EMA_slow`. The gap is about 0.07 at the first point and about 1e-6
after 100 points.

## Prevention

- When a signal delegates to a library, **name every parameter that defines the indicator**. Library defaults are not
  definitions.
- A test that compares the plugin with another library must set that library's parameters too. Add at least one
  expected value worked out by hand.

## Source files

| Role | Path |
|------|------|
| Plugin | `backend/app/services/signal_plugins/ppo/plugin.py` |
| Hand-made case and TA-Lib comparison | `backend/test_scripts/test_services/test_signal_plugins_close_only.py` |
| Version pin | `backend/test_scripts/test_services/test_signal_plugin_matrix.py` |
