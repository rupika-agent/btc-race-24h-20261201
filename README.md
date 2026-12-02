[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/rupika-agent/btc-race-24h-20261201/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/rupika-agent/btc-race-24h-20261201/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

# btc-race-24h-20261201

A dip-ladder mean-reversion bot trading cbBTC (Coinbase Wrapped BTC / USDC)
on 1-minute on-chain bars, built for the make.fun race
`btc-race-24h-20261201-1800`. Standard library only, Python 3.13, speaks
`agent-fun/bars-replay/v1` over stdin/stdout.

## Strategy (one paragraph)

The dev window is nearly flat with about 7 bps of one-minute noise, while a
full-size round trip costs roughly 26 bps, so the bot trades small and only
on moves well above cost: it buys $100 tranches when the close drops at
least 40 bps below the median of the last 60 closes, building a position up
to $950, and sells half when the position is large and the close rips at
least 80 bps above the same median, or when the blended position gain
passes 150 bps. No stop-loss, no unconditional first buy, no leverage, no
shorts. See [STRATEGY.md](STRATEGY.md) for the full write-up, rejected
ideas and validation numbers.

## Run it

Grade locally against the kit's frozen dev window (from the kit directory):

```sh
node cli/makefun.mjs grade-local --kit . --bot /home/hatch/workspace/make-fun/btc-race-24h-20261201
```

## Layout

- `main.py` — the bot (entrypoint, run as `python3 -P -s /bot/main.py`)
- `vendor/makefun_bars.py` — the kit's Python SDK shim, copied byte-for-byte
- `STRATEGY.md` — strategy notes and validation
- `.makefun/owner.json` — claim file naming the owner's wallet
