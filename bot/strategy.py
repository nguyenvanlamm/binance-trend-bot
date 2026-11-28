"""Chiến lược theo xu hướng: breakout khung 4h, lọc bằng EMA200 khung ngày.

Hàm này chỉ nhận nến và trả về tín hiệu, không biết mình đang chạy
backtest hay chạy thật - nên cùng một logic dùng được cho cả hai.
"""
import pandas as pd

from .config import StrategyConfig
from .indicators import atr, daily_trend_ok, donchian_high


def build_signals(df: pd.DataFrame, cfg: StrategyConfig) -> pd.DataFrame:
    out = df.copy()
    out["atr"] = atr(df, cfg.atr_period)
    out["donchian_high"] = donchian_high(df, cfg.breakout_period)
    out["trend_ok"] = daily_trend_ok(df, cfg.daily_ema_period)
    # Tín hiệu tính trên nến ĐÃ ĐÓNG; lệnh được khớp ở giá mở cửa nến kế tiếp.
    out["entry_signal"] = (
        (out["close"] > out["donchian_high"]) & out["trend_ok"] & out["atr"].notna()
    )
    # Dùng để xếp hạng khi có nhiều tín hiệu hơn số vị thế còn trống.
    out["momentum"] = out["close"].pct_change(cfg.breakout_period)
    return out
