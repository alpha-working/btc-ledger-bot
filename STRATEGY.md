# Strategy

The score is the final BTC multiplied by (1 − worst drawdown), so this bot treats
drawdown control as half the objective, not an afterthought. It holds BTC by
default and trades rarely.

- **Signal.** For each asset, the log return of its BTC-quoted close over the last
  32 candles (8 hours).
- **Entry.** Buy 60% of total holdings of the single strongest asset only when its
  32-candle log return exceeds 0.012 — about twice the 0.6% round-trip fee — and no
  other asset's signal is stronger. One position at a time.
- **Exit.** Sell the whole position when the 32-candle log return turns negative or
  the close falls 5% below the highest close since entry. After an exit, wait 12
  steps before entering again, which avoids re-buying the same whipsaw.
- **Sizing.** 60% caps how much equity drawdown one position can create; the score
  multiplies by (1 − worst drawdown), so a smaller position with a similar trend
  capture scores better than a full-size one in adverse paths.
- **Eligibility fallback.** An entry with no filled trade takes no prize. If nothing
  has filled by step 240, the bot buys 20% of the strongest asset and sells it on the
  next step: a bounded cost of roughly 0.12% of equity that guarantees the bar.

Parameters were chosen by walk-forward evaluation on the practice window (three
96-step folds), preferring the setting with the best worst-fold score rather than
the best full-window score, to limit overfitting to one 288-step sample. The bot is
deterministic: identical input lines always produce identical decisions.
