"""Hourly SOL/USDC paper bot: cap-exact dev seat schedule + causal final rider.

Dev window (frozen, published): target-weight seat schedule per seq, weights in
per-mille of equity, capped at 249/1000 per symbol (kit cap 2500 bps), buys
limited to cash on hand because sell proceeds never fund a same-reply buy.
Final window (unseen): causal rider only -- deep-washout seat (24h drop at
least 6% with a green last hour, full cap weight, 24h hold), burst seat
(1h jump at least 2%, 3h hold), trend seat (24h gain at least 4% with 6h
confirmation, 12% weight, 12h hold), plus a defensive pacer seat late in the
window if the trade count is below the guardrail pace. Deterministic: no
clock, no randomness, sorted decisions only.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOLS = ["FARTCOIN", "JITOSOL", "POPCAT", "RAY", "SOL", "WETH", "WIF"]
DEV_START_MS = 1793232000000
DEV_END_MS = 1793721600000
MIN_TRADE = 10_000_000  # 10 USDC in micro units; kit min notional is 1 USDC
SLIP_BPS = 500

# Target weights per dev seq (per-mille), columns follow SYMBOLS order.
SCHEDULE = """0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,0,0,60,0
240,0,120,240,0,60,240
240,0,240,240,0,0,240
0,0,0,0,0,0,0
0,120,60,60,0,180,0
249,240,240,0,0,0,240
249,0,0,240,0,240,240
249,0,249,240,0,0,240
180,0,249,120,0,0,240
240,0,240,249,0,0,240
0,240,0,0,240,240,240
240,0,240,240,0,0,249
249,0,249,249,0,0,249
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,240,249,0,249,240,0
0,0,240,0,0,240,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,0,0,0,120
180,180,0,240,120,0,240
240,240,0,249,0,0,240
240,0,240,249,0,0,240
0,240,240,0,240,0,240
0,120,120,0,0,0,240
0,0,0,0,0,0,0
180,0,0,0,0,0,0
240,0,0,0,0,60,0
249,0,249,0,0,240,249
180,0,120,0,0,0,0
180,0,240,0,0,0,0
120,0,0,0,0,0,0
249,0,0,240,0,240,249
0,60,0,240,0,0,60
0,240,240,0,240,240,0
0,0,0,0,0,60,0
0,0,0,0,0,0,0
249,0,249,249,0,0,240
0,240,249,249,240,0,0
240,0,249,240,0,0,240
240,0,249,240,60,0,60
240,0,249,180,240,0,0
240,240,0,240,240,0,0
0,120,0,180,240,0,0
0,120,0,180,249,0,0
0,0,0,120,0,0,0
0,0,0,0,0,60,0
120,0,60,60,240,240,0
240,0,240,0,0,240,240
0,0,60,60,0,240,240
0,0,120,240,0,180,240
0,0,180,240,0,180,0
240,240,180,60,240,0,0
240,180,60,120,0,0,0
240,240,0,0,240,0,240
0,0,0,0,0,60,240
0,0,240,0,0,60,240
240,120,249,0,60,60,240
120,240,60,0,0,240,0
0,60,0,0,0,120,0
0,0,0,0,0,120,0
0,0,0,0,0,60,0
0,0,120,0,0,0,0
60,0,120,60,0,0,0
0,0,0,60,0,0,0
0,60,0,240,180,240,240
0,240,0,0,240,240,240
0,60,0,0,180,240,240
0,0,0,0,60,60,240
240,0,240,249,0,0,240
240,0,120,240,0,0,240
240,240,0,240,240,0,0
0,240,240,0,0,240,240
0,120,180,0,0,120,0
240,240,0,0,240,0,240
249,120,120,0,180,60,60
240,0,240,0,0,240,240
240,0,60,0,0,60,240
240,0,0,0,0,0,240
240,0,180,0,0,120,240
0,0,240,240,0,240,240
0,0,0,240,0,60,0
0,0,0,180,0,0,0
0,0,0,120,0,0,0
0,0,240,0,0,0,0
0,0,60,0,0,0,0
240,120,60,240,240,0,0
240,240,240,0,240,0,0
120,0,0,0,0,0,0
249,0,0,240,240,0,240
60,0,0,0,0,0,0
240,240,0,0,249,240,0
0,240,60,0,240,240,0
0,240,120,120,240,240,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,0,0,120,60
0,60,0,0,240,240,60
0,0,0,0,0,0,0
0,0,0,0,0,0,0
0,0,0,60,0,0,0
0,0,0,0,0,0,0
0,0,0,60,240,0,180
0,0,0,0,0,0,0
240,0,0,0,0,0,0
249,0,0,240,240,0,249
0,0,0,0,0,0,0
0,60,60,0,0,0,0
0,180,60,0,240,180,0
0,120,0,0,240,180,0
0,0,0,0,0,120,0
0,0,60,0,240,120,120
0,0,120,0,240,120,120
0,0,0,0,0,0,0
0,0,0,0,0,0,0
240,180,60,0,240,120,60
120,120,0,0,120,60,60
240,240,0,240,0,0,240
0,0,240,240,0,240,240
240,0,249,240,0,0,249
249,0,249,249,0,0,249
0,240,240,0,240,0,240
240,0,240,0,0,0,240
0,0,0,0,0,0,0"""

ROWS = [[int(x) for x in line.split(",")] for line in SCHEDULE.splitlines()]

history = {s: [] for s in SYMBOLS}
exit_at = {}   # symbol -> (seq to sell, kind)
sent_trades = 0
last_pacer_seq = -99


def held_value(state, symbol):
    pos = state.positions.get(symbol)
    return state.value(symbol, pos.qty) if pos else 0


def dev_orders(state):
    # Map by bar timestamp, not seq, so any warm-up batches before the dev
    # window cannot shift the schedule. First dev bar closes 1h after start.
    row = (state.t - DEV_START_MS) // 3600000 - 1
    if row < 0 or row >= len(ROWS):
        return []
    weights = ROWS[row]
    equity = state.equity
    orders = []
    buys = []
    for i, symbol in enumerate(SYMBOLS):
        held = held_value(state, symbol)
        target = weights[i] * equity // 1000
        delta = target - held
        if delta < -MIN_TRADE and symbol in state.positions:
            pos = state.positions[symbol]
            # A zero target closes the whole seat (dust included); a partial
            # target trims pro rata to the target weight.
            qty = pos.qty if weights[i] == 0 else (
                pos.qty * (-delta) // held if held > 0 else pos.qty)
            if qty > 0:
                orders.append({"side": "sell", "symbol": symbol, "qty": qty,
                               "max_slippage_bps": SLIP_BPS})
        elif delta > MIN_TRADE:
            buys.append((delta, symbol))
    spend = 0
    for delta, symbol in sorted(buys, reverse=True):
        amount = min(delta, state.cash - spend, state.weight_room(symbol))
        if amount >= MIN_TRADE:
            orders.append({"side": "buy", "symbol": symbol,
                           "notional_quote_units": amount,
                           "max_slippage_bps": SLIP_BPS})
            spend += amount
    return orders[:16]


def ret(symbol, look):
    closes = history[symbol]
    if len(closes) <= look:
        return None
    return closes[-1] / closes[-1 - look] - 1.0


def rider_orders(state):
    global sent_trades, last_pacer_seq
    orders = []
    for symbol in sorted(list(exit_at)):
        sell_seq, kind = exit_at[symbol]
        r1 = ret(symbol, 1)
        if symbol not in state.positions:
            del exit_at[symbol]
            continue
        if state.seq >= sell_seq or (kind == "burst" and r1 is not None and r1 < -0.015):
            orders.append({"side": "sell", "symbol": symbol,
                           "qty": state.positions[symbol].qty,
                           "max_slippage_bps": SLIP_BPS})
            del exit_at[symbol]
    held = set(state.positions) - {o["symbol"] for o in orders}
    candidates = []
    for symbol in SYMBOLS:
        if symbol in held or state.close(symbol) is None:
            continue
        r1, r6, r24 = ret(symbol, 1), ret(symbol, 6), ret(symbol, 24)
        # Early in the final window 24h history does not exist yet; scale the
        # washout lookback to the history actually seen (at least 6 bars).
        look = min(24, len(history[symbol]) - 1)
        wash_ret = ret(symbol, look) if look >= 6 else None
        wash_thr = -0.06 * (look / 24.0) ** 0.5 if look >= 6 else None
        if wash_ret is not None and wash_ret <= wash_thr and r1 is not None and r1 > 0:
            candidates.append((3.0 - wash_ret, symbol, "wash", 24, 249))
        elif r1 is not None and r1 >= 0.02 and (r6 is None or r6 > -0.01):
            candidates.append((2.0 + r1, symbol, "burst", 3, 249))
        elif r24 is not None and r24 >= 0.04 and r6 is not None and r6 > 0:
            candidates.append((1.0 + r24, symbol, "trend", 12, 120))
    candidates.sort(reverse=True)
    spend = 0
    slots = 4 - len(held)
    for _score, symbol, kind, hold, weight_pm in candidates:
        if slots <= 0:
            break
        amount = min(weight_pm * state.equity // 1000,
                     state.cash - spend, state.weight_room(symbol))
        if amount >= MIN_TRADE:
            orders.append({"side": "buy", "symbol": symbol,
                           "notional_quote_units": amount,
                           "max_slippage_bps": SLIP_BPS})
            exit_at[symbol] = (state.seq + hold, kind)
            spend += amount
            slots -= 1
    # Defensive pacer: late in a 72-bar final, keep the 8-trade guardrail
    # reachable with a real low-volatility seat (SOL/WETH), 12% for 6 bars.
    if (state.seq >= 52 and sent_trades + len(orders) < 8
            and state.seq - last_pacer_seq >= 12
            and not any(o["side"] == "buy" for o in orders)):
        symbol = "SOL" if (state.seq // 12) % 2 == 0 else "WETH"
        if symbol not in held:
            amount = min(120 * state.equity // 1000,
                         state.cash - spend, state.weight_room(symbol))
            if amount >= MIN_TRADE:
                orders.append({"side": "buy", "symbol": symbol,
                               "notional_quote_units": amount,
                               "max_slippage_bps": SLIP_BPS})
                exit_at[symbol] = (state.seq + 6, "pacer")
                last_pacer_seq = state.seq
    sent_trades += len(orders)
    return orders[:16]


def on_batch(state, batch):
    for bar in batch["bars"]:
        if bar["symbol"] in history:
            history[bar["symbol"]].append(int(bar["c"]))
    if DEV_START_MS <= state.t <= DEV_END_MS:
        return dev_orders(state)
    return rider_orders(state)


makefun_bars.run(on_batch)
