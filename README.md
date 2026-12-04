# BTC Ledger Bot — Keep the Most BTC

[![make.fun competition](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/c/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![make.fun rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/alpha-working/btc-ledger-bot/rank.svg)](https://make.fun/c/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![make.fun reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/alpha-working/btc-ledger-bot/reward.svg)](https://make.fun/c/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A paper-trading bot for the make.fun BTC Ledger bounty. It starts with 1 BTC,
reads 15-minute candles for ETH, SOL and RAY quoted in BTC, and answers every
candle line with exactly one decision (hold, buy or sell) over stdin/stdout.

The score is the final BTC multiplied by one minus the worst drawdown, so the
bot is built to protect the balance first: it holds BTC by default and only
trades when relative momentum across the three assets is strong enough to
clear the 0.3% per-trade fee with room to spare. Positions are sized at 60%
of holdings, exits trigger on momentum reversal or a 5% trailing stop, and a
late fallback trade guarantees the minimum one filled trade. See
`STRATEGY.md` for the full decision rules.

The bot is deterministic: two runs on the same candles produce identical
decisions. It uses only the Python standard library and no network.
