"""Chạy theo thời gian thực ở chế độ mô phỏng (chưa đặt lệnh thật).

Mỗi lần chạy, ta phát lại đúng bộ máy backtest từ lúc bắt đầu theo dõi đến thời
điểm hiện tại. Nhờ vậy lệnh được báo khớp hoàn toàn với luật đã backtest: không
báo lại khi đang giữ coin, tôn trọng số vị thế tối đa và giới hạn lỗ trong ngày.

Nến đang chạy được thêm vào với giá mở, cao, thấp và giá hiện tại tính đến lúc này.
Kết quả vẫn giống hệt khi nến đóng xong, vì trong một nến bộ máy chỉ dùng:
  - giá mở để mua, và để bán khi nến trước có tín hiệu bán hoặc giá mở cửa dưới stop;
  - giá thấp nhất để biết đã chạm stop chưa, mà giá thấp chỉ có thể giảm thêm,
    so với mức stop đã đặt lúc mua.
Tín hiệu mua và bán của chính nến đang chạy chỉ ảnh hưởng các nến sau và được tính
lại ở lần chạy sau.
"""
from zoneinfo import ZoneInfo

import pandas as pd

from backtest.engine import run_backtest
from bot.config import Config
from bot.strategy import build_signals

VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
STILL_OPEN = "het_du_lieu"    # lý do mà bộ máy backtest gán cho vị thế còn mở ở nến cuối
SOLD_AT_OPEN = {"tin_hieu_ban", "mo_cua_duoi_stop"}    # các lý do bán khớp ở giá mở cửa nến


def exit_reason(reason: str, cfg: Config) -> str:
    return {
        "tin_hieu_ban": f"nến {cfg.timeframe} đóng dưới đáy {cfg.strategy.exit_low_period} nến",
        "stop_ban_dau": "chạm stop",
        "mo_cua_duoi_stop": "giá mở cửa đã thấp hơn stop",
        "coin_het_du_lieu": "coin ngừng giao dịch",
    }.get(reason, reason)


def add_current_candle(candles: dict, rows: dict, ts: pd.Timestamp) -> dict:
    """Thêm nến đang chạy vào cuối dữ liệu; rows[cặp] = (mở, cao, thấp, giá hiện tại)."""
    out = dict(candles)
    for sym, (o, h, l, c) in rows.items():
        row = pd.DataFrame({"open": [o], "high": [h], "low": [l], "close": [c], "volume": [0.0]},
                           index=pd.DatetimeIndex([ts], name=candles[sym].index.name))
        out[sym] = pd.concat([candles[sym], row])
    return out


def find_trades(candles: dict, cfg: Config) -> list[dict]:
    """Mọi lệnh bot đã vào kể từ cfg.start (cả lệnh đã bán và đang giữ), kèm thông tin để báo tin."""
    result = run_backtest(candles, cfg)
    if result.trades.empty:
        return []
    equity_before = result.equity.shift(1).fillna(cfg.initial_capital)
    trades = result.trades
    n_open = int((trades["reason"] == STILL_OPEN).sum())
    signals = {s: build_signals(candles[s], cfg.strategy) for s in trades["symbol"].unique()}
    realized = 0.0           # bộ máy ghi lệnh theo thứ tự bán, lệnh đang giữ nằm cuối
    out = []
    for t in trades.itertuples(index=False):
        sig = signals[t.symbol]
        k = sig.index.get_loc(t.entry_time)
        prev, open_price = sig.iloc[k - 1], float(sig["open"].iloc[k])
        still_open = t.reason == STILL_OPEN
        if not still_open:
            realized += float(t.pnl)
        out.append({
            "symbol": t.symbol, "entry_time": t.entry_time, "open_price": open_price,
            "entry_price": float(t.entry_price), "qty": float(t.qty), "notional": float(t.notional),
            "stop": open_price - cfg.strategy.atr_stop_mult * float(prev["atr"]),
            # Nến tín hiệu: tăng bao nhiêu %, gấp mấy lần σ, và xu hướng khung ngày lúc đó.
            "signal_change": float(prev["close"] / sig["close"].iloc[k - 2] - 1), "surge": float(prev["surge"]),
            "adx": float(prev["adx"]), "plus_di": float(prev["plus_di"]), "minus_di": float(prev["minus_di"]),
            # Đáy của các nến trước nến vừa mở: nến này đóng dưới mức đó thì bán ở nến sau.
            "exit_low": float(sig["exit_low"].iloc[k]),
            "equity": float(equity_before.get(t.entry_time, cfg.initial_capital)),
            "still_open": still_open, "open_positions": n_open,
            "exit_time": t.exit_time, "exit_price": float(t.exit_price), "reason": t.reason,
            "pnl": float(t.pnl), "pnl_pct": float(t.pnl_pct), "bars_held": int(t.bars_held),
            "realized_total": None if still_open else realized,
        })
    return out


def buy_key(t: dict) -> str:
    return f"{t['symbol']}|{t['entry_time'].isoformat()}"


def sell_key(t: dict) -> str:
    return "ban|" + buy_key(t)


def pending_notifications(trades: list[dict], notify_from: pd.Timestamp,
                          current_candle: pd.Timestamp, notified) -> list[tuple[str, dict]]:
    """Các tin ("buy" hoặc "sell", lệnh) chưa gửi, theo thứ tự thời gian.

    - Báo mua: lệnh vào từ lúc bắt đầu theo dõi, còn đang giữ hoặc vừa bán trong nến
      đang chạy. Lệnh đã mua rồi bán trong lúc tắt máy thì bỏ qua.
    - Báo bán: chỉ cho lệnh đã được báo mua, để mỗi tin bán luôn có tin mua đi trước.
    """
    done = set(notified)
    events = []
    for t in trades:
        announced = buy_key(t) in done
        if (not announced and t["entry_time"] >= notify_from
                and (t["still_open"] or t["exit_time"] == current_candle)):
            events.append(("buy", t))
            announced = True
        if announced and not t["still_open"] and sell_key(t) not in done:
            events.append(("sell", t))
    events.sort(key=lambda ev: (ev[1]["entry_time"] if ev[0] == "buy" else ev[1]["exit_time"],
                                ev[0] == "sell"))
    return events


def _px(x: float) -> str:
    return f"{x:,.6g}"


def _vn(ts: pd.Timestamp) -> str:
    return f"{ts.tz_convert(VN_TZ):%H:%M %d/%m}"


def format_buy(t: dict, cfg: Config, current_candle: pd.Timestamp) -> str:
    base = t["symbol"].removesuffix("USDT")
    equity = t["equity"]
    risk = t["qty"] * (t["entry_price"] - t["stop"])
    s, tf = cfg.strategy, cfg.timeframe
    lines = [f"<b>🟢 BOT MUA {t['symbol']}</b>"]
    if t["entry_time"] < current_candle:
        lines.append(f"⚠️ Báo trễ: lệnh đã mua lúc {_vn(t['entry_time'])}")
    lines += [
        f"Giá mua: <b>{_px(t['open_price'])}</b> (giá mở nến {tf} lúc {_vn(t['entry_time'])}, giờ VN)",
        f"Stop: <b>{_px(t['stop'])}</b> ({(t['stop'] / t['open_price'] - 1) * 100:+.1f}%), "
        f"cố định ở {s.atr_stop_mult:g} x ATR({s.atr_period}) dưới giá mua",
        f"Sẽ bán khi: nến {tf} đóng dưới đáy {s.exit_low_period} nến trước đó "
        f"(hiện là {_px(t['exit_low'])}), hoặc giá chạm stop",
        f"Khối lượng: {t['qty']:.6g} {base} ≈ {t['notional']:,.2f} USDT "
        f"({t['notional'] / equity * 100:.0f}% vốn)",
        f"Rủi ro nếu chạm stop: ≈ {risk:,.2f} USDT ({risk / equity * 100:.1f}% vốn)",
        f"Lý do: nến {tf} trước đó tăng {t['signal_change'] * 100:+.1f}% (gấp {t['surge']:.1f} lần σ, "
        f"ngưỡng {s.surge_sigma:g}); ADX ngày {t['adx']:.0f} (ngưỡng {s.adx_min:g}), "
        f"+DI {t['plus_di']:.0f} > -DI {t['minus_di']:.0f}",
        f"Vốn mô phỏng: {equity:,.2f} USDT · đang giữ {t['open_positions']}/"
        f"{cfg.risk.max_open_positions} vị thế",
        "<i>Chế độ mô phỏng: bot chưa đặt lệnh thật trên sàn.</i>",
    ]
    return "\n".join(lines)


def _duration(bars: int, timeframe: str) -> str:
    if bars == 0:
        return f"chưa hết một nến {timeframe}"
    td = bars * pd.Timedelta(timeframe)
    hours = td.seconds // 3600
    return " ".join(p for p in (f"{td.days} ngày" if td.days else "", f"{hours} giờ" if hours else "") if p)


def format_sell(t: dict, cfg: Config, current_candle: pd.Timestamp) -> str:
    base = t["symbol"].removesuffix("USDT")
    sell_price = t["exit_price"] / (1 - cfg.costs.slippage)    # bỏ phần trượt giá đã trừ
    tf = cfg.timeframe
    where = f"giá mở nến {tf} lúc" if t["reason"] in SOLD_AT_OPEN else f"trong nến {tf} mở lúc"
    lines = [f"<b>🔴 BOT BÁN {t['symbol']}</b> ({exit_reason(t['reason'], cfg)})"]
    if t["exit_time"] < current_candle:
        lines.append(f"⚠️ Báo trễ: lệnh đã bán trong nến {tf} mở lúc {_vn(t['exit_time'])}")
    lines += [
        f"Giá bán: <b>{_px(sell_price)}</b> ({where} {_vn(t['exit_time'])}, giờ VN)",
        f"Giá mua: {_px(t['open_price'])} lúc {_vn(t['entry_time'])} · khối lượng {t['qty']:.6g} {base}",
        f"Lãi/lỗ: <b>{t['pnl']:+,.2f} USDT ({t['pnl_pct']:+.1f}%)</b> đã trừ phí · "
        f"giữ {_duration(t['bars_held'], cfg.timeframe)}",
        f"Tổng lãi/lỗ đã chốt từ khi bắt đầu: {t['realized_total']:+,.2f} USDT · còn giữ "
        f"{t['open_positions']}/{cfg.risk.max_open_positions} vị thế",
        "<i>Chế độ mô phỏng: bot chưa đặt lệnh thật trên sàn.</i>",
    ]
    return "\n".join(lines)
