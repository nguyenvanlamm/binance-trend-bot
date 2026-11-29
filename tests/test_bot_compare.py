"""Kiểm tra research/bot_compare.py và robust_check.py: khớp chiến lược của bot, lệch mốc nến đúng."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))

import bot_compare as bc  # noqa: E402
import robust_check as rc  # noqa: E402
import signal_study as study  # noqa: E402
from backtest.engine import run_backtest  # noqa: E402
from bot.config import Config  # noqa: E402
from test_signal_study import fake_candles  # noqa: E402


def hourly_candles(n=9000):
    return {s: fake_candles(n=n, seed=k) for k, s in enumerate(["BTCUSDT", "AAA", "BBB"])}


def test_bot_strategy_is_the_variant_that_was_researched():
    """Bot (bot/strategy.py) phải ra đúng từng lệnh của phương án bc.CURRENT và rc.PICK đã nghiên cứu."""
    hourly = hourly_candles()
    candles = {s: study.resample_candles(df, "4h") for s, df in hourly.items()}
    cfg = Config(symbols=list(candles))
    bot = run_backtest(candles, cfg)
    timeframe, entry, trend, exit_name = bc.CURRENT
    ref = bc.run_variant(bc.build_frames(candles, cfg, timeframe), cfg, timeframe, entry, trend, exit_name)
    assert len(bot.trades) > 20 and {"tin_hieu_ban", "stop_ban_dau"} <= set(bot.trades.reason)
    assert np.array_equal(bot.equity.to_numpy(), ref.equity.to_numpy())
    assert bot.trades.equals(ref.trades) and bot.total_fees == ref.total_fees

    rc._DATA.update(cfg={"x": cfg}, hourly={"x": True}, candles={"x": hourly})
    row = rc.run(("x", "4h", 0, rc.PICK))
    assert row["so_lenh"] == len(bot.trades) and np.isclose(row["von_cuoi"], bot.equity.iloc[-1])


def test_shifted_bars_are_built_from_their_own_hours():
    hourly = fake_candles(n=500)
    assert rc.shifted_bars(hourly, "4h", 0).equals(study.resample_candles(hourly, "4h"))
    bars = rc.shifted_bars(hourly, "4h", 1)
    assert set(bars.index.hour) == {1, 5, 9, 13, 17, 21}
    t = bars.index[10]
    part = hourly[t:t + pd.Timedelta(hours=3)]
    assert len(part) == 4
    assert bars.loc[t, "open"] == part["open"].iloc[0] and bars.loc[t, "close"] == part["close"].iloc[-1]
    assert bars.loc[t, "high"] == part["high"].max() and bars.loc[t, "low"] == part["low"].min()


def test_variant_run_matches_bot_compare_on_exchange_candles():
    """robust_check ở mốc 00:00 phải ra đúng kết quả của bot_compare cho cùng phương án (ở đây là cách cũ của bot)."""
    hourly = hourly_candles(n=16000)
    cfg = Config(symbols=list(hourly))
    rc._DATA.update(cfg={"x": cfg}, hourly={"x": True}, candles={"x": hourly})
    row = rc.run(("x", "4h", 0, rc.PREVIOUS))
    candles = {s: study.resample_candles(df, "4h") for s, df in hourly.items()}
    timeframe, entry, trend, exit_name = bc.PREVIOUS
    res = bc.run_variant(bc.build_frames(candles, cfg, timeframe), cfg, timeframe, entry, trend, exit_name)
    assert row["so_lenh"] == len(res.trades) > 20
    assert np.isclose(row["von_cuoi"], res.equity.iloc[-1])
