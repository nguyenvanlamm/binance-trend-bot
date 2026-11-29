"""Kiểm tra phần chạy theo thời gian thực: báo đúng lệnh như backtest, không báo trùng, không lộ token."""
import sys
from pathlib import Path

import pandas as pd
import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backtest.engine import run_backtest
from bot import telegram
from bot.config import Config, StrategyConfig
from bot.live import (add_current_candle, buy_key, find_trades, format_buy, format_sell,
                      pending_notifications, sell_key)
from test_strategy import fake_candles

SYMBOLS = ["AAA", "BBB", "CCC"]


def make_cfg(**strategy):
    return Config(symbols=SYMBOLS, strategy=StrategyConfig(**strategy), start="2021-03-01")


def make_candles():
    return {s: fake_candles(seed=i) for i, s in enumerate(SYMBOLS, start=1)}


def replay_at(candles, cfg, ts, open_only):
    """Phát lại khi nến `ts` đang chạy: chỉ biết giá mở, hoặc đã biết cả cao/thấp."""
    closed = {s: df[df.index < ts] for s, df in candles.items()}
    rows = {}
    for s, df in candles.items():
        o, h, l, c = df.loc[ts, ["open", "high", "low", "close"]]
        rows[s] = (o, o, o, o) if open_only else (o, h, l, c)
    return find_trades(add_current_candle(closed, rows, ts), cfg)


def sample(times, n=8):
    times = sorted(times)
    return times[1:: max(1, len(times) // n)]


def test_buys_in_running_candle_match_backtest():
    """Lệnh mua tính khi nến mới mở phải giống hệt lệnh tính khi nến đó đã đóng."""
    candles, cfg = make_candles(), make_cfg()
    full = run_backtest(candles, cfg).trades
    assert full["entry_time"].nunique() > 10
    for ts in sample(full["entry_time"].unique()):
        expected = full[full["entry_time"] == ts]
        for open_only in (True, False):
            live = [t for t in replay_at(candles, cfg, ts, open_only) if t["entry_time"] == ts]
            assert sorted(t["symbol"] for t in live) == sorted(expected["symbol"])
            for t in live:
                row = expected[expected["symbol"] == t["symbol"]].iloc[0]
                assert t["qty"] == pytest.approx(row["qty"])
                assert t["entry_price"] == pytest.approx(row["entry_price"])
                assert t["stop"] < t["open_price"] and t["exit_low"] < t["open_price"]
                # Số liệu trong tin báo mua là của nến tín hiệu, tức nến đã đóng ngay trước đó.
                assert t["signal_change"] > 0 and t["surge"] > cfg.strategy.surge_sigma
                assert t["adx"] >= cfg.strategy.adx_min and t["plus_di"] > t["minus_di"]


def test_signal_sells_are_reported_as_soon_as_the_next_candle_opens():
    """Nến đóng dưới đáy: lệnh bán có ngay khi nến kế tiếp vừa mở, đúng giá và lý do như backtest."""
    candles, cfg = make_candles(), make_cfg()
    full = run_backtest(candles, cfg).trades
    sells = full[full["reason"] == "tin_hieu_ban"]
    assert len(sells) > 10
    for ts in sample(sells["exit_time"].unique()):
        expected = sells[sells["exit_time"] == ts]
        live = {t["symbol"]: t for t in replay_at(candles, cfg, ts, open_only=True)
                if not t["still_open"] and t["exit_time"] == ts}
        for row in expected.itertuples():
            t = live[row.symbol]
            assert (t["reason"], t["entry_time"]) == (row.reason, row.entry_time)
            assert t["exit_price"] == pytest.approx(row.exit_price)
            assert t["pnl"] == pytest.approx(row.pnl)
        # Khi nến có tín hiệu bán còn đang chạy thì chưa bán, dù giá đã xuống dưới đáy.
        before = {(t["symbol"], t["entry_time"]): t
                  for t in replay_at(candles, cfg, ts - pd.Timedelta(cfg.timeframe), open_only=False)}
        for row in expected.itertuples():
            assert before[(row.symbol, row.entry_time)]["still_open"]


def test_sells_detected_inside_running_candle_match_backtest():
    """Chạm stop giữa nến phải báo bán ngay, đúng giá và lý do như backtest."""
    candles, cfg = make_candles(), make_cfg(atr_stop_mult=1.0)    # stop gần để có nhiều lệnh chạm stop
    full = run_backtest(candles, cfg).trades
    stops = full[full["reason"] == "stop_ban_dau"]
    assert len(stops) > 10
    for ts in sample(stops["exit_time"].unique()):
        expected = stops[stops["exit_time"] == ts]
        live = {t["symbol"]: t for t in replay_at(candles, cfg, ts, open_only=False)
                if not t["still_open"] and t["exit_time"] == ts}
        for row in expected.itertuples():
            t = live[row.symbol]
            assert (t["reason"], t["entry_time"]) == (row.reason, row.entry_time)
            assert t["exit_price"] == pytest.approx(row.exit_price)
            assert t["pnl"] == pytest.approx(row.pnl)
        # Lúc nến vừa mở, giá chưa xuống tới stop: vị thế vẫn đang giữ.
        at_open = {(t["symbol"], t["entry_time"]): t for t in replay_at(candles, cfg, ts, open_only=True)}
        for row in expected.itertuples():
            assert at_open[(row.symbol, row.entry_time)]["still_open"]


def trade(symbol, entry, exit_=None):
    return {"symbol": symbol, "entry_time": entry, "still_open": exit_ is None,
            "exit_time": exit_ if exit_ is not None else pd.Timestamp("2100-01-01", tz="UTC")}


def test_pending_notifications_rules():
    h = pd.Timedelta("4h")
    now = pd.Timestamp("2024-01-02 08:00", tz="UTC")
    start = now - 4 * h
    trades = [
        trade("NEW", now),                        # vừa mua: báo mua
        trade("SENT", now - h),                   # đã báo mua, còn giữ: không báo gì
        trade("SOLD", now - 2 * h, now),          # đã báo mua, vừa bán: báo bán
        trade("FAST", now, now),                  # mua rồi chạm stop ngay trong nến: báo mua rồi báo bán
        trade("OFF", now - 3 * h, now - h),       # mua rồi bán lúc tắt máy: bỏ qua
        trade("OLD", start - h),                  # trước khi bắt đầu theo dõi: bỏ qua
        trade("DONE", now - 3 * h, now - 2 * h),  # đã báo cả mua lẫn bán
    ]
    notified = [buy_key(trades[1]), buy_key(trades[2]), buy_key(trades[6]), sell_key(trades[6])]
    events = [(k, t["symbol"]) for k, t in pending_notifications(trades, start, now, notified)]
    # Trong cùng một nến: lệnh mua (lúc mở nến) đi trước lệnh bán (chạm stop giữa nến).
    assert events == [("buy", "NEW"), ("buy", "FAST"), ("sell", "SOLD"), ("sell", "FAST")]


def test_messages_mention_key_numbers():
    candles, cfg = make_candles(), make_cfg()
    trades = find_trades(candles, cfg)
    t = next(t for t in trades if t["reason"] == "tin_hieu_ban")
    buy = format_buy(t, cfg, t["entry_time"])
    assert t["symbol"] in buy and "Stop:" in buy and "Báo trễ" not in buy
    assert "đóng dưới đáy 10 nến" in buy and f"gấp {t['surge']:.1f} lần σ" in buy and "ADX ngày" in buy
    assert "Báo trễ" in format_buy(t, cfg, t["entry_time"] + pd.Timedelta("4h"))
    sell = format_sell(t, cfg, t["exit_time"])
    assert "BOT BÁN" in sell and "nến 4h đóng dưới đáy 10 nến" in sell and f"{t['pnl']:+,.2f}" in sell
    assert "giá mở nến 4h lúc" in sell and "Báo trễ" not in sell

    tight = make_cfg(atr_stop_mult=1.0)
    stopped = next(t for t in find_trades(candles, tight) if t["reason"] == "stop_ban_dau")
    sell = format_sell(stopped, tight, stopped["exit_time"])
    assert "(chạm stop)" in sell and "trong nến 4h mở lúc" in sell


def test_telegram_errors_never_leak_token(monkeypatch):
    token = "123456:SECRET-TOKEN"

    def boom(url, **kwargs):
        raise requests.ConnectionError(f"Max retries exceeded with url: {url}")

    monkeypatch.setattr(telegram.requests, "post", boom)
    with pytest.raises(RuntimeError) as err:
        telegram.send_message(token, "42", "hi")
    assert "SECRET" not in str(err.value)
