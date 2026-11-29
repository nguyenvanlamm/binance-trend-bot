"""Kiểm tra: không nhìn trước tương lai, luật mua và bán, tính khối lượng, và sổ sách của bộ mô phỏng."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backtest.engine import run_backtest, simulate
from bot.config import Config, RiskConfig, StrategyConfig
from bot.indicators import surge
from bot.risk import position_size
from bot.strategy import build_signals


def fake_candles(n=3000, seed=1, drift=0.0004):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(drift, 0.012, n)))
    open_ = np.concatenate([[100.0], close[:-1]])
    spread = np.abs(rng.normal(0, 0.006, n))
    idx = pd.date_range("2021-01-01", periods=n, freq="4h", tz="UTC")
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * (1 + spread),
                         "low": np.minimum(open_, close) * (1 - spread), "close": close,
                         "volume": 1.0}, index=idx)


def test_no_lookahead():
    """Tín hiệu tại nến k phải giống hệt dù có hay không có dữ liệu sau k."""
    df, cfg = fake_candles(), StrategyConfig()
    full = build_signals(df, cfg)
    assert full["entry_signal"].sum() > 0 and full["exit_signal"].sum() > 0
    for k in (700, 1234, 1801, 2500, 2999):
        part = build_signals(df.iloc[:k], cfg)
        for col in ("atr", "surge", "adx", "plus_di", "minus_di", "trend_ok", "exit_low",
                    "entry_signal", "exit_signal", "momentum"):
            a, b = full[col].iloc[k - 1], part[col].iloc[-1]
            assert (a == b) or (pd.isna(a) and pd.isna(b)) or np.isclose(a, b), (k, col)


def test_surge_compares_the_candle_with_sigma_of_the_previous_candles_only():
    change = np.array([0.0, 0.01, -0.01, 0.01, -0.01, 0.03, 0.0])
    df = pd.DataFrame({"close": 100 * np.cumprod(1 + change)},
                      index=pd.date_range("2022-01-01", periods=len(change), freq="4h", tz="UTC"))
    out = surge(df, 4)
    # σ của 4 nến trước (+1%, -1%, +1%, -1%) là 1,1547%; nến tăng 3% không được tính vào σ của chính nó.
    assert out.iloc[5] == pytest.approx(0.03 / np.std([0.01, -0.01, 0.01, -0.01], ddof=1))
    assert out.iloc[:5].isna().all()
    assert out.iloc[6] == pytest.approx(0.0)


def trending(step, n=600, jump_at=500, jump=0.05):
    """Giá đi đều `step` mỗi nến 4h kèm nhiễu nhỏ; riêng nến `jump_at` tăng `jump`."""
    rng = np.random.default_rng(3)
    change = step + rng.normal(0, 0.002, n)
    change[jump_at] = jump
    close = 100 * np.cumprod(1 + change)
    open_ = np.concatenate([[100.0], close[:-1]])
    idx = pd.date_range("2022-01-01", periods=n, freq="4h", tz="UTC")
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * 1.001,
                         "low": np.minimum(open_, close) * 0.999, "close": close, "volume": 1.0}, index=idx)


def test_entry_needs_a_strong_candle_while_the_daily_trend_is_up():
    cfg = StrategyConfig()
    up = build_signals(trending(0.003), cfg)
    assert up["trend_ok"].iloc[499] and up["adx"].iloc[499] >= cfg.adx_min
    assert up["surge"].iloc[500] > cfg.surge_sigma
    assert up["entry_signal"].iloc[500]
    # Xu hướng vẫn tăng nhưng nến chưa đủ mạnh thì không mua.
    weak = up["trend_ok"] & (up["surge"] <= cfg.surge_sigma)
    assert weak.sum() > 100 and not up["entry_signal"][weak].any()

    down = build_signals(trending(-0.003), cfg)
    assert down["surge"].iloc[500] > cfg.surge_sigma
    assert not down["trend_ok"].iloc[500] and down["plus_di"].iloc[500] < down["minus_di"].iloc[500]
    assert not down["entry_signal"].any()


def test_exit_signal_is_a_close_below_the_lowest_low_of_the_previous_candles():
    df = trending(0.0, n=300, jump_at=0, jump=0.0)
    df[["open", "close"]], df["high"], df["low"] = 100.0, 101.0, 99.0
    df.loc[df.index[150], ["low", "close"]] = 98.5      # đóng dưới đáy 99 của 10 nến trước
    df.loc[df.index[165], "close"] = 99.0               # chạm đúng đáy nhưng không thấp hơn
    df.loc[df.index[180], "low"] = 97.0                 # chỉ râu nến xuống thấp, giá đóng vẫn trên đáy
    out = build_signals(df, StrategyConfig(exit_low_period=10))
    assert list(np.flatnonzero(out["exit_signal"])) == [150]
    assert out["exit_low"].iloc[150] == 99.0 and out["exit_low"].iloc[151] == 98.5
    assert out["exit_low"].iloc[161] == 99.0            # nến 150 đã ra khỏi 10 nến gần nhất


def test_position_size_respects_limits():
    cfg = RiskConfig(risk_per_trade=0.01, max_position_pct=0.30, min_notional=5)
    # stop cách 5% -> rủi ro 1% vốn tương đương lệnh 20% vốn
    qty = position_size(500, 500, 100, 95, cfg, 0.001)
    assert qty == pytest.approx(1.0)
    # stop rất gần -> bị chặn ở 30% vốn
    assert position_size(500, 500, 100, 99.9, cfg, 0.001) * 100 == pytest.approx(150)
    # không đủ tiền mặt
    assert position_size(500, 50, 100, 95, cfg, 0.001) * 100 <= 50
    # lệnh dưới mức tối thiểu của sàn, hoặc stop không hợp lệ
    assert position_size(500, 3, 100, 95, cfg, 0.001) == 0
    assert position_size(500, 500, 100, 101, cfg, 0.001) == 0


def test_engine_accounting():
    """Vốn cuối = vốn đầu + tổng lãi lỗ các lệnh; có phí thì kết quả phải thấp hơn."""
    candles = {"AAA": fake_candles(seed=1), "BBB": fake_candles(seed=2)}
    cfg = Config(symbols=["AAA", "BBB"])
    res = run_backtest(candles, cfg)
    assert len(res.trades) > 20
    assert res.equity.iloc[-1] == pytest.approx(cfg.initial_capital + res.trades.pnl.sum())
    assert (res.trades.exit_time >= res.trades.entry_time).all()
    assert res.invested.max() <= cfg.risk.max_open_positions * cfg.risk.max_position_pct + 0.25

    free = Config(symbols=["AAA", "BBB"])
    free.costs.fee_rate = free.costs.slippage = 0.0
    assert run_backtest(candles, free).equity.iloc[-1] > res.equity.iloc[-1]


def ramp(n=60, turn=None):
    """Giá tăng 1 mỗi nến; từ nến `turn` thì giảm 3 mỗi nến. ATR cố định 2, tín hiệu mua ở nến 10."""
    step = np.where(np.arange(n) < (turn or n), 1.0, -3.0)
    open_ = 100 + np.concatenate([[0.0], np.cumsum(step[:-1])])
    close = open_ + step / 2
    df = pd.DataFrame({"open": open_, "high": np.maximum(open_, close) + 0.2, "low": np.minimum(open_, close) - 0.2,
                       "close": close, "atr": 2.0, "momentum": 0.0, "entry_signal": False},
                      index=pd.date_range("2022-01-01", periods=n, freq="4h", tz="UTC"))
    df.loc[df.index[10], "entry_signal"] = True
    return df


def test_buy_and_sell_signals_fill_at_the_next_open():
    cfg = Config(symbols=["AAA"])
    df, slip = ramp(), cfg.costs.slippage
    kept = simulate({"AAA": df}, cfg).trades.iloc[0]
    assert kept.entry_time == df.index[11] and kept.reason == "het_du_lieu"
    assert np.isclose(kept.entry_price, df["open"].iloc[11] * (1 + slip))

    ruled = df.assign(exit_signal=False)
    ruled.loc[ruled.index[20], "exit_signal"] = True
    sold = simulate({"AAA": ruled}, cfg).trades.iloc[0]
    assert (sold.reason, sold.exit_time) == ("tin_hieu_ban", df.index[21])
    assert np.isclose(sold.exit_price, df["open"].iloc[21] * (1 - slip))

    held = simulate({"AAA": df}, cfg, max_bars=3).trades.iloc[0]
    assert (held.reason, held.bars_held, held.exit_time) == ("het_thoi_gian", 3, df.index[14])
    assert np.isclose(held.exit_price, df["open"].iloc[14] * (1 - slip))


def test_stop_stays_where_it_was_set_at_entry():
    """Giá đã lên xa rồi quay đầu: stop vẫn ở mức lúc mua. Với trail=True thì stop đi theo giá."""
    cfg, df = Config(symbols=["AAA"]), ramp(turn=30)
    stop = df["open"].iloc[11] - cfg.strategy.atr_stop_mult * 2.0
    fixed = simulate({"AAA": df}, cfg).trades.iloc[0]
    assert fixed.reason == "stop_ban_dau" and np.isclose(fixed.exit_price, stop * (1 - cfg.costs.slippage))
    trailing = simulate({"AAA": df}, cfg, trail=True).trades.iloc[0]
    assert trailing.reason in ("trailing_stop", "mo_cua_duoi_stop")
    assert trailing.exit_time < fixed.exit_time and trailing.exit_price > fixed.exit_price
