"""Quản lý rủi ro: tính khối lượng lệnh."""
from .config import RiskConfig


def position_size(equity: float, cash: float, entry_price: float, stop_price: float,
                  cfg: RiskConfig, fee_rate: float) -> float:
    """Số coin nên mua, hoặc 0 nếu không nên vào lệnh.

    - Nếu giá chạm stop thì mất khoảng `risk_per_trade` x vốn.
    - Giá trị lệnh không vượt `max_position_pct` x vốn và không vượt tiền mặt còn lại.
    - Lệnh nhỏ hơn mức tối thiểu của sàn thì bỏ qua.
    """
    risk_per_unit = entry_price - stop_price
    if risk_per_unit <= 0 or equity <= 0:
        return 0.0
    qty = equity * cfg.risk_per_trade / risk_per_unit
    max_notional = min(equity * cfg.max_position_pct, cash / (1 + fee_rate))
    qty = min(qty, max_notional / entry_price)
    if qty <= 0 or qty * entry_price < cfg.min_notional:
        return 0.0
    return qty
