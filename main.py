# BTC Ledger bot: patient relative-momentum with hard drawdown control.
#
# Protocol (agent-fun/btc-ledger/v1): one JSON candle line in on stdin, exactly one
# JSON decision line out on stdout, flushed before the next line is read. Prices are
# integer strings in pBTC per whole unit; volume is always "0". Decisions are
# {"action":"hold"}, {"action":"buy","pct":N} or {"action":"sell","pct":N} with N a
# whole number from 20 to 100. An order decided on a candle fills at the open of that
# asset's next candle with a 0.3% fee; an order whose asset has no candle at the next
# step is rejected. The score is the final BTC times (1 - worst drawdown), and an
# entry with no filled trade of its own takes no prize.
#
# Strategy, in one paragraph: hold BTC by default. Track each asset's log return over
# the last 32 candles (8 hours). Enter only the single strongest asset, and only when
# its 32-candle log return exceeds 0.012 -- comfortably more than the 0.6% round-trip
# fee -- buying 60% of total holdings. While holding, exit the whole position when
# the 32-candle log return turns negative or the close falls 5% below the highest
# close since entry, whichever comes first; then wait 12 steps before re-entering.
# Sizing at 60% caps the equity drawdown a single bad position can cause, which
# matters because the score multiplies the final BTC by (1 - worst drawdown). If no
# trade has filled by step 240, buy 20% of the strongest asset and sell it on the
# next step, so the entry always clears the one-filled-trade bar at a bounded cost.
#
# Bookkeeping: at most one position and one pending order exist at a time. A pending
# order decided on an asset's line fills at that asset's next line only when that
# line is exactly one step (15 minutes) later; a later line means the order was
# rejected and nothing changed. Prices stay as integers; only log returns use float,
# computed the same way on every run, so two runs decide identically.

import json
import math
import sys

STEP_MS = 15 * 60_000
LOOKBACK = 32
ENTRY_EDGE = 0.012
EXIT_EDGE = 0.0
BUY_PCT = 60
TRAIL = 0.05
COOLDOWN = 12
FALLBACK_STEP = 240
HOLD = {"action": "hold"}

closes = {}
held = None
pending = None  # (asset, side, t decided)
peak_close = 0
cool_until_step = -1
step_index = -1
last_t = None
traded = False
fallback_stage = 0


def momentum(asset):
    h = closes.get(asset, [])
    if len(h) <= LOOKBACK:
        return None
    return math.log(h[-1] / h[-1 - LOOKBACK])


def decide(line):
    global held, pending, peak_close, cool_until_step, step_index, last_t, traded, fallback_stage
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(c, dict):
        return HOLD
    asset, t, close = c.get("asset"), c.get("t"), c.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(close, str) and close.isascii() and close.isdigit() and 0 < len(close) <= 20):
        return HOLD
    px = int(close)
    if px <= 0:
        return HOLD
    if t != last_t:
        step_index += 1
        last_t = t
    closes.setdefault(asset, []).append(px)

    # Resolve a pending order: it filled at this candle's open only if this line is
    # the same asset exactly one step after the decision line.
    if pending is not None:
        p_asset, p_side, p_t = pending
        if p_asset == asset:
            if t == p_t + STEP_MS:
                traded = True
                if p_side == "buy":
                    held = asset
                    peak_close = px
                else:
                    held = None
                    cool_until_step = step_index + COOLDOWN
            pending = None

    if held == asset:
        if fallback_stage == 1:
            fallback_stage = 2
            pending = (asset, "sell", t)
            return {"action": "sell", "pct": 100}
        if px > peak_close:
            peak_close = px
        m = momentum(asset)
        if (m is not None and m < EXIT_EDGE) or px < peak_close * (1.0 - TRAIL):
            pending = (asset, "sell", t)
            return {"action": "sell", "pct": 100}
        return HOLD
    if held is not None or pending is not None:
        return HOLD

    # Fallback: guarantee one filled trade late in the window at bounded cost.
    if not traded and step_index >= FALLBACK_STEP:
        if fallback_stage == 0:
            best, best_m = None, None
            for other in closes:
                mo = momentum(other)
                if mo is not None and (best_m is None or mo > best_m):
                    best, best_m = other, mo
            if best == asset:
                fallback_stage = 1
                pending = (asset, "buy", t)
                return {"action": "buy", "pct": 20}
            return HOLD
        if fallback_stage == 1 and held == asset:
            fallback_stage = 2
            pending = (asset, "sell", t)
            return {"action": "sell", "pct": 100}
        return HOLD

    if step_index < cool_until_step:
        return HOLD
    m = momentum(asset)
    if m is None or m <= ENTRY_EDGE:
        return HOLD
    for other in closes:
        if other == asset:
            continue
        mo = momentum(other)
        if mo is not None and mo > m:
            return HOLD
    pending = (asset, "buy", t)
    return {"action": "buy", "pct": BUY_PCT}


def main():
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
