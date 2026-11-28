"""Kiểm tra: không nhìn trước tương lai, tính khối lượng, và sổ sách của bộ mô phỏng."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backtest.engine import run_backtest
from bot.config import Config, RiskConfig, StrategyConfig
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
    df, cfg = fake_candles(), StrategyConfig(daily_ema_period=50)
    full = build_signals(df, cfg)
    assert full["entry_signal"].sum() > 0
    for k in (700, 1234, 1801, 2500, 2999):
        part = build_signals(df.iloc[:k], cfg)
        for col in ("atr", "donchian_high", "trend_ok", "entry_signal", "momentum"):
            a, b = full[col].iloc[k - 1], part[col].iloc[-1]
            assert (a == b) or (pd.isna(a) and pd.isna(b)) or np.isclose(a, b), (k, col)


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
    cfg = Config(symbols=["AAA", "BBB"], strategy=StrategyConfig(daily_ema_period=50))
    res = run_backtest(candles, cfg)
    assert len(res.trades) > 5
    assert res.equity.iloc[-1] == pytest.approx(cfg.initial_capital + res.trades.pnl.sum())
    assert (res.trades.exit_time >= res.trades.entry_time).all()
    assert res.invested.max() <= cfg.risk.max_open_positions * cfg.risk.max_position_pct + 0.25

    free = Config(symbols=["AAA", "BBB"], strategy=StrategyConfig(daily_ema_period=50))
    free.costs.fee_rate = free.costs.slippage = 0.0
    assert run_backtest(candles, free).equity.iloc[-1] > res.equity.iloc[-1]
