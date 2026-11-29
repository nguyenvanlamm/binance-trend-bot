"""Chiến lược theo xu hướng: mua nến 4h tăng mạnh khi khung ngày đang có xu hướng tăng.

- Vào lệnh: nến đóng cửa tăng hơn `surge_sigma` lần σ (độ lệch chuẩn mức tăng giảm của
  `sigma_period` nến trước), trong lúc ADX khung ngày >= `adx_min` và +DI > -DI.
- Thoát lệnh: nến đóng cửa dưới đáy thấp nhất của `exit_low_period` nến trước.
  Stop theo ATR do bộ máy backtest đặt lúc mua và giữ nguyên.

Hàm này chỉ nhận nến và trả về tín hiệu, không biết mình đang chạy
backtest hay chạy thật - nên cùng một logic dùng được cho cả hai.
"""
import pandas as pd

from .config import StrategyConfig
from .indicators import atr, daily_adx, lowest_low, surge


def build_signals(df: pd.DataFrame, cfg: StrategyConfig) -> pd.DataFrame:
    out = df.copy()
    out["atr"] = atr(df, cfg.atr_period)
    out["surge"] = surge(df, cfg.sigma_period)
    trend = daily_adx(df, cfg.adx_period)
    out[trend.columns] = trend
    out["trend_ok"] = (out["adx"] >= cfg.adx_min) & (out["plus_di"] > out["minus_di"])
    out["exit_low"] = lowest_low(df, cfg.exit_low_period)
    # Tín hiệu tính trên nến ĐÃ ĐÓNG; lệnh được khớp ở giá mở cửa nến kế tiếp.
    out["entry_signal"] = (out["surge"] > cfg.surge_sigma) & out["trend_ok"] & out["atr"].notna()
    out["exit_signal"] = out["close"] < out["exit_low"]
    # Dùng để xếp hạng khi có nhiều tín hiệu hơn số vị thế còn trống.
    out["momentum"] = out["close"].pct_change(cfg.momentum_period)
    return out
