"""Đọc config.yaml thành các đối tượng có kiểu rõ ràng."""
from dataclasses import dataclass, field
from pathlib import Path

import yaml


@dataclass
class StrategyConfig:
    surge_sigma: float = 2.0       # mua khi nến tăng hơn bấy nhiêu lần độ lệch chuẩn (σ)
    sigma_period: int = 168        # số nến dùng để tính σ
    adx_period: int = 14           # ADX khung ngày
    adx_min: float = 25.0
    atr_period: int = 14
    atr_stop_mult: float = 3.0     # stop cố định cách giá mở cửa lúc mua bấy nhiêu lần ATR
    exit_low_period: int = 10      # bán khi nến đóng dưới đáy của bấy nhiêu nến trước
    momentum_period: int = 20      # xếp hạng tín hiệu khi không đủ chỗ cho tất cả


@dataclass
class RiskConfig:
    risk_per_trade: float = 0.01
    max_position_pct: float = 0.30
    max_open_positions: int = 3
    daily_loss_limit: float = 0.03
    min_notional: float = 5.0


@dataclass
class CostConfig:
    fee_rate: float = 0.001
    slippage: float = 0.0005


@dataclass
class Config:
    symbols: list = field(default_factory=lambda: ["BTCUSDT"])
    timeframe: str = "4h"
    data_dir: str = "data"
    initial_capital: float = 500.0
    strategy: StrategyConfig = field(default_factory=StrategyConfig)
    risk: RiskConfig = field(default_factory=RiskConfig)
    costs: CostConfig = field(default_factory=CostConfig)
    start: str | None = None
    end: str | None = None


def load_config(path: str | Path = "config.yaml") -> Config:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    bt = raw.get("backtest") or {}
    return Config(
        symbols=list(raw["symbols"]),
        timeframe=raw.get("timeframe", "4h"),
        data_dir=raw.get("data_dir", "data"),
        initial_capital=float(raw.get("initial_capital", 500)),
        strategy=StrategyConfig(**(raw.get("strategy") or {})),
        risk=RiskConfig(**(raw.get("risk") or {})),
        costs=CostConfig(**(raw.get("costs") or {})),
        start=bt.get("start"),
        end=bt.get("end"),
    )
