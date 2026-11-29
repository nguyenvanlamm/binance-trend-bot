"""Bộ mô phỏng danh mục: nhiều cặp dùng chung một túi vốn, có phí và trượt giá.

Trình tự trong mỗi nến (để không nhìn trước tương lai):
  A. Vị thế đang mở: bán ngay tại giá mở cửa nếu giá mở cửa đã thủng stop,
     hoặc nến TRƯỚC có tín hiệu bán.
  B. Tín hiệu mua của nến TRƯỚC được khớp tại giá mở cửa nến này.
  C. Nếu giá thấp nhất của nến chạm stop thì bán tại giá stop.

Stop đặt lúc mua, cách giá mở cửa `atr_stop_mult` x ATR, và đứng yên đến khi bán.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from bot.config import Config
from bot.risk import position_size
from bot.strategy import build_signals


@dataclass
class Position:
    symbol: str
    qty: float
    entry_time: pd.Timestamp
    entry_index: int
    entry_price: float
    entry_fee: float
    stop: float
    initial_stop: float
    highest: float


@dataclass
class BacktestResult:
    equity: pd.Series          # giá trị tài khoản sau mỗi nến
    trades: pd.DataFrame       # danh sách lệnh đã đóng
    invested: pd.Series        # tỷ lệ vốn đang nằm trong coin
    total_fees: float


def run_backtest(candles: dict, cfg: Config) -> BacktestResult:
    """Chạy chiến lược của bot (bot/strategy.py) trên các nến đã cho."""
    return simulate({s: build_signals(df, cfg.strategy) for s, df in candles.items()}, cfg)


def simulate(frames: dict, cfg: Config, trail: bool = False, max_bars: int | None = None) -> BacktestResult:
    """Mô phỏng danh mục từ các bảng tín hiệu có sẵn, mỗi cặp một bảng.

    Mỗi bảng cần các cột open, high, low, close, atr, momentum, entry_signal; cột exit_signal
    không bắt buộc. Hai tùy chọn dưới đây bot không dùng, chỉ để so sánh cách thoát lệnh khi nghiên cứu:
      - trail=True: sau mỗi nến, nâng stop lên đỉnh cao nhất trừ `atr_stop_mult` x ATR (chỉ tăng, không giảm).
      - max_bars: giữ đủ bấy nhiêu nến thì bán ở giá mở cửa.
    """
    symbols = list(frames)

    timeline = pd.DatetimeIndex(sorted(set().union(*[f.index for f in frames.values()])))
    start = pd.Timestamp(cfg.start, tz="UTC") if cfg.start else timeline[0]
    end = pd.Timestamp(cfg.end, tz="UTC") if cfg.end else timeline[-1]
    i0 = max(int(timeline.searchsorted(start)), 1)
    i1 = int(timeline.searchsorted(end, side="right")) - 1
    if i1 <= i0:
        raise ValueError("Khoảng thời gian backtest không có dữ liệu.")

    def num(name):
        return {s: frames[s][name].reindex(timeline).to_numpy(dtype=float) for s in symbols}

    def flag(name):
        return {s: (frames[s][name].reindex(timeline, fill_value=False).to_numpy(dtype=bool)
                    if name in frames[s] else np.zeros(len(timeline), dtype=bool)) for s in symbols}

    O, H, L, C = num("open"), num("high"), num("low"), num("close")
    ATR, MOM = num("atr"), num("momentum")
    SIG, EXIT = flag("entry_signal"), flag("exit_signal")
    days = timeline.floor("1D").asi8
    # Nến cuối cùng có dữ liệu của từng cặp (coin bị hủy niêm yết sẽ dừng sớm).
    last_bar = {s: int(np.flatnonzero(~np.isnan(C[s]))[-1]) for s in symbols}

    fee, slip = cfg.costs.fee_rate, cfg.costs.slippage
    mult, risk = cfg.strategy.atr_stop_mult, cfg.risk

    cash = float(cfg.initial_capital)
    positions: dict[str, Position] = {}
    last_price = {s: np.nan for s in symbols}
    trades: list[dict] = []
    total_fees = 0.0
    equity_curve = np.full(len(timeline), np.nan)
    invested_curve = np.zeros(len(timeline))

    prev_equity = cash
    day_start_equity = cash
    current_day = None
    entries_blocked = False

    def close_position(sym: str, raw_price: float, i: int, reason: str):
        nonlocal cash, total_fees
        pos = positions.pop(sym)
        fill = raw_price * (1 - slip)
        proceeds = pos.qty * fill
        exit_fee = proceeds * fee
        cash += proceeds - exit_fee
        total_fees += exit_fee
        cost = pos.qty * pos.entry_price
        pnl = proceeds - exit_fee - cost - pos.entry_fee
        trades.append({
            "symbol": sym, "entry_time": pos.entry_time, "exit_time": timeline[i],
            "entry_price": pos.entry_price, "exit_price": fill, "qty": pos.qty,
            "notional": cost, "pnl": pnl, "pnl_pct": pnl / cost * 100,
            "fees": pos.entry_fee + exit_fee, "bars_held": i - pos.entry_index,
            "reason": reason,
        })

    for i in range(i0, i1 + 1):
        if days[i] != current_day:
            current_day = days[i]
            day_start_equity = prev_equity
            entries_blocked = False

        # A. Bán ở giá mở cửa: giá mở cửa đã thủng stop, hoặc nến trước có tín hiệu bán
        for sym in list(positions):
            o, pos = O[sym][i], positions[sym]
            if np.isnan(o):
                continue
            if o <= pos.stop:
                close_position(sym, o, i, "mo_cua_duoi_stop")
            elif EXIT[sym][i - 1]:
                close_position(sym, o, i, "tin_hieu_ban")
            elif max_bars and i - pos.entry_index >= max_bars:
                close_position(sym, o, i, "het_thoi_gian")

        # B. Vào lệnh theo tín hiệu của nến trước
        equity_open = cash + sum(
            p.qty * (O[s][i] if not np.isnan(O[s][i]) else last_price[s])
            for s, p in positions.items())
        if equity_open / day_start_equity - 1 <= -risk.daily_loss_limit:
            entries_blocked = True
        if not entries_blocked and len(positions) < risk.max_open_positions:
            candidates = [s for s in symbols
                          if s not in positions and SIG[s][i - 1]
                          and not np.isnan(O[s][i]) and not np.isnan(ATR[s][i - 1])]
            candidates.sort(key=lambda s: -np.nan_to_num(MOM[s][i - 1], nan=-1e9))
            for sym in candidates:
                if len(positions) >= risk.max_open_positions:
                    break
                fill = O[sym][i] * (1 + slip)
                stop = O[sym][i] - mult * ATR[sym][i - 1]
                qty = position_size(equity_open, cash, fill, stop, risk, fee)
                if qty <= 0:
                    continue
                entry_fee = qty * fill * fee
                cash -= qty * fill + entry_fee
                total_fees += entry_fee
                positions[sym] = Position(sym, qty, timeline[i], i, fill, entry_fee,
                                          stop, stop, O[sym][i])

        # C. Chạm stop trong nến
        for sym in list(positions):
            low, pos = L[sym][i], positions[sym]
            if not np.isnan(low) and low <= pos.stop:
                reason = "trailing_stop" if pos.stop > pos.initial_stop else "stop_ban_dau"
                close_position(sym, pos.stop, i, reason)

        # D. Chỉ khi trail=True: nâng stop sau khi nến đóng
        if trail:
            for sym, pos in positions.items():
                if not np.isnan(H[sym][i]):
                    pos.highest = max(pos.highest, H[sym][i])
                if not np.isnan(ATR[sym][i]):
                    pos.stop = max(pos.stop, pos.highest - mult * ATR[sym][i])

        for sym in symbols:
            if not np.isnan(C[sym][i]):
                last_price[sym] = C[sym][i]
        # Coin hết dữ liệu (hủy niêm yết): bán ở giá đóng cửa cuối cùng.
        for sym in list(positions):
            if i == last_bar[sym] and i < i1:
                close_position(sym, last_price[sym], i, "coin_het_du_lieu")
        holdings = sum(p.qty * last_price[s] for s, p in positions.items())
        equity = cash + holdings
        if equity / day_start_equity - 1 <= -risk.daily_loss_limit:
            entries_blocked = True
        equity_curve[i] = equity
        invested_curve[i] = holdings / equity if equity > 0 else 0.0
        prev_equity = equity

    # Hết dữ liệu: đóng các vị thế còn mở tại giá đóng cửa cuối để thống kê đầy đủ.
    for sym in list(positions):
        close_position(sym, last_price[sym], i1, "het_du_lieu")
    equity_curve[i1] = cash

    idx = timeline[i0:i1 + 1]
    trades_df = pd.DataFrame(trades)
    return BacktestResult(
        equity=pd.Series(equity_curve[i0:i1 + 1], index=idx, name="equity"),
        trades=trades_df,
        invested=pd.Series(invested_curve[i0:i1 + 1], index=idx, name="invested"),
        total_fees=total_fees,
    )


def buy_and_hold(df: pd.DataFrame, index: pd.DatetimeIndex, capital: float,
                 fee: float, slip: float) -> pd.Series:
    """Mua một lần ở nến đầu tiên rồi giữ."""
    px = df.reindex(index).ffill()
    qty = capital / (px["open"].iloc[0] * (1 + slip) * (1 + fee))
    return (qty * px["close"]).rename("buy_hold")


def monthly_dca(df: pd.DataFrame, index: pd.DatetimeIndex, capital: float,
                fee: float, slip: float) -> pd.Series:
    """Chia đều vốn, mua vào nến đầu tiên của mỗi tháng trong suốt giai đoạn."""
    px = df.reindex(index).ffill()
    months = index.tz_localize(None).to_period("M")
    is_first = ~pd.Series(months).duplicated().to_numpy()
    per_buy = capital / is_first.sum()
    opens, closes = px["open"].to_numpy(), px["close"].to_numpy()
    cash, coins = capital, 0.0
    values = np.empty(len(index))
    for i in range(len(index)):
        if is_first[i]:
            coins += per_buy / (opens[i] * (1 + slip) * (1 + fee))
            cash -= per_buy
        values[i] = cash + coins * closes[i]
    return pd.Series(values, index=index, name="dca")


def basket_buy_and_hold(candles: dict, index: pd.DatetimeIndex, capital: float,
                        fee: float, slip: float) -> pd.Series:
    """Chia đều vốn cho các coin đã có giá ở nến đầu tiên, mua một lần rồi giữ.

    Coin niêm yết sau ngày bắt đầu không được tính. Coin bị hủy niêm yết
    được giữ nguyên ở giá cuối cùng.
    """
    parts = []
    for df in candles.values():
        px = df.reindex(index)
        if np.isnan(px["open"].iloc[0]):
            continue
        parts.append(px["close"].ffill() / (px["open"].iloc[0] * (1 + slip) * (1 + fee)))
    if not parts:
        return pd.Series(capital, index=index, name="basket")
    return (capital / len(parts) * sum(parts)).rename("basket")
