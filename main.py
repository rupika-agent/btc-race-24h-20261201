"""cbBTC dip-ladder mean-reversion bot for make.fun btc-race-24h-20261201-1800.

Protocol: agent-fun/bars-replay/v1 (NDJSON on stdin/stdout). The harness sends
one hello, then one batch per minute (the bar that just closed, the fills of
the previous batch's orders, the account), then done. This bot answers every
batch with exactly one reply echoing its seq, carrying zero or one order.

Idea (designed from the spec, from first principles): the dev window is
nearly flat with about 7 bps of one-minute noise, while a full-size round
trip costs roughly 26 bps in fee, slippage and pool impact, so the bot trades
small ($100 tranches) and only on moves well above its costs:
  * buy a tranche when the close drops clearly below the median of the last
    60 closes (a dip), building a position up to $950;
  * sell half the position when it is large and the close rips clearly above
    the same median, or when the blended position is solidly profitable;
  * otherwise hold. No stop-loss, no unconditional first buy, no leverage,
    no shorts. A pure function of the bars and the account: no clock, no
    network, no randomness, no files outside the repo, so two runs on the
    same data produce byte-identical replies.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"

# --- strategy parameters (quote units: 1 USDC = 1_000_000) ---
TRANCHE_UNITS = 100_000_000              # $100 per buy
MAX_POSITION_UNITS = 950_000_000         # never hold more than ~$950 of cbBTC
MIN_POSITION_FOR_RIP_SELL = 700_000_000  # only bank rips once the position is large
REF_WINDOW = 60                          # bars of closes feeding the median
MIN_HISTORY = 30                         # bars before the first trade
DIP_BPS = 30  # buy when close is this far below the median; 30 (not 40)
# validated by grade-local on the dev window: +$14.62 / 68 trades vs
# +$2.69 / 36 trades at 40, max drawdown 1.10% vs 1.01% (2026-12-02)
RIP_BPS = 80                             # sell half when close is this far above the median
TAKE_PROFIT_BPS = 150                    # sell half when the blended gain passes this
BUY_COOLDOWN_BARS = 2                    # bars between buys
SELL_COOLDOWN_BARS = 10                  # bars between sells
MAX_SLIPPAGE_BPS = 150                   # vs the latest close, buys and sells
MAX_HISTORY = 240                        # closes retained (bounded memory)


def _median(values):
    """Integer median of a non-empty list of ints."""
    ordered = sorted(values)
    n = len(ordered)
    mid = n // 2
    if n % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) // 2


class DipLadderBot:
    """Mean-reversion ladder state: the close history and last trade bars."""

    def __init__(self):
        self.closes = []
        self.last_buy_seq = -10 ** 9
        self.last_sell_seq = -10 ** 9

    def on_batch(self, state, batch):
        # Find this batch's CBBTC bar; without a fresh bar there is no signal.
        bar = None
        for candidate in batch["bars"]:
            if candidate["symbol"] == SYMBOL:
                bar = candidate
                break
        if bar is None:
            return []
        close = int(bar["c"])
        self.closes.append(close)
        if len(self.closes) > MAX_HISTORY:
            del self.closes[: len(self.closes) - MAX_HISTORY]

        # Warm-up batches build history only: orders on them are rejected.
        if state.warming_up:
            return []
        if len(self.closes) < MIN_HISTORY:
            return []

        ref = _median(self.closes[-REF_WINDOW:])
        holding = state.positions.get(SYMBOL)
        qty = holding.qty if holding is not None else 0
        position_value = state.value(SYMBOL, qty) if qty else 0

        # --- sell: bank a rip, or a solid blended profit, with half the position ---
        if qty > 0 and state.seq - self.last_sell_seq >= SELL_COOLDOWN_BARS:
            rip = close * 10_000 > ref * (10_000 + RIP_BPS)
            big_enough = position_value >= MIN_POSITION_FOR_RIP_SELL
            gain_bps = 0
            if holding is not None and holding.cost > 0:
                gain_bps = (position_value - holding.cost) * 10_000 // holding.cost
            profitable = gain_bps >= TAKE_PROFIT_BPS
            if (rip and big_enough) or profitable:
                sell_qty = qty // 2
                if sell_qty > 0 and state.value(SYMBOL, sell_qty) >= 1_000_000:
                    self.last_sell_seq = state.seq
                    return [{
                        "side": "sell",
                        "symbol": SYMBOL,
                        "qty": sell_qty,
                        "max_slippage_bps": MAX_SLIPPAGE_BPS,
                    }]

        # --- buy: a dip below the median, one small tranche at a time ---
        dip = close * 10_000 < ref * (10_000 - DIP_BPS)
        if dip and position_value < MAX_POSITION_UNITS:
            if state.seq - self.last_buy_seq >= BUY_COOLDOWN_BARS:
                amount = min(TRANCHE_UNITS, MAX_POSITION_UNITS - position_value)
                amount = min(amount, state.cash)
                if amount >= 1_000_000:
                    self.last_buy_seq = state.seq
                    return [{
                        "side": "buy",
                        "symbol": SYMBOL,
                        "notional_quote_units": amount,
                        "max_slippage_bps": MAX_SLIPPAGE_BPS,
                    }]
        return []


def main():
    bot = DipLadderBot()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()
