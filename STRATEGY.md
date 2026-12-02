# Strategy: median dip-ladder (24-hour cbBTC race)

## Market read

The dev window (1,440 one-minute bars) is nearly flat — about +15 bps over
24 hours — with roughly 7 bps of one-minute noise and hourly swings of
roughly ±100 bps. A full-size ($1,000) round trip costs about 26–40 bps
(4 bps fee + 2 bps slippage + price impact against the pool's ~$650k
depth), so the bot must trade small and only take moves well above its
costs. Buy-and-hold loses money on this window, so the edge has to come
from timing, not drift.

## Rules (my own design)

The reference price is the integer median of the last 60 closes — robust
to single-bar spikes, and it drifts with the market instead of anchoring
to a fixed level.

1. **Accumulate on dips.** When the close is at least 40 bps below the
   60-bar median and the position is worth less than ~$950, buy a $100
   tranche. A $100 fill pays ~1.6 bps of impact instead of ~15 bps for a
   full-size order. At most one buy every 2 bars, so a slide down is
   averaged into rather than chased all at once.
2. **No unconditional first buy.** The first tranche also waits for a dip;
   buying at the open with no signal loses money on the dev window.
3. **Bank the rips.** When the position is worth at least ~$700 and the
   close is at least 80 bps above the 60-bar median, sell half. The bot
   then buys $100 tranches back on the next dips.
4. **Bank solid profits too.** When the blended position gain (position
   value vs its cost basis, fees included) passes 150 bps, sell half even
   without a median rip. At most one sell every 10 bars, so a profit
   signal cannot cascade-sell the whole position bar after bar.
5. **Hold otherwise.** No stop-loss: stops cost money in testing. Max
   drawdown is expected to stay near a few percent, far under the 25%
   guardrail.

All decisions are integer arithmetic on the bars in the batch and the
account the batch carries. No clock, no network, no randomness, no files
outside the repo: two runs on the same data produce byte-identical
replies. Orders fill at the next bar's open; max slippage is 150 bps
against the latest close for both buys and sells.

## What was rejected

These were tested on the dev window and a second, unseen 24-hour window
and rejected for overfitting or for costing more than they earn:

- **EMA-crossover trend following** (e.g. EMA 24/120): positive on dev,
  deeply negative on the second window. Overfit, rejected.
- **Donchian breakout** (120-bar): positive on dev, negative on the
  second window. Overfit, rejected.
- **Trend-filtered ladder** (only buy dips when the 120-bar trend is not
  down): negative on dev; the filter kills the good entries.
- **Fast bounce scalper** (buy deep dips, sell the first small bounce):
  roughly breakeven everywhere; costs eat the bounces.
- **SMA mean reversion** (buy below the 30/60/120-bar SMA, sell back at
  it): best about +$0.15 on dev. Too slow, too small.

## Validation

- Dev window (`grade-local`, kit dataset, 1,440 bars): **pending** — first
  grade-local run is blocked awaiting the user's go-ahead on the
  execution-risk check (see report to the coordinator). This section will
  be updated with net PnL, trade count and max drawdown once the run is
  done, plus a second-window cross-check.
- Target: dev net PnL clearly above $0, tens of trades, max drawdown far
  below 25%.
