"""Chạy backtest.

    python run_backtest.py                      # theo config.yaml
    python run_backtest.py --sweep              # thêm bảng độ nhạy tham số
    python run_backtest.py --start 2023-01-01   # chỉ chạy một giai đoạn
"""
import argparse
import copy

import pandas as pd

from backtest.engine import basket_buy_and_hold, buy_and_hold, monthly_dca, run_backtest
from backtest.report import build_report, curve_stats, save_outputs, trade_stats
from bot.config import load_config
from bot.data import load_all


def sweep(candles, cfg):
    """Đổi từng tham số một quanh giá trị trong config, để xem kết quả có phụ thuộc vào một bộ số may mắn không."""
    grid = {"surge_sigma": (1.5, 2.0, 2.5, 3.0), "exit_low_period": (5, 10, 20, 30),
            "atr_stop_mult": (2.0, 3.0, 4.0), "adx_min": (20, 25, 30)}
    rows = []
    for name, values in grid.items():
        for value in values:
            c = copy.deepcopy(cfg)
            setattr(c.strategy, name, value)
            r = run_backtest(candles, c)
            st, ts = curve_stats(r.equity), trade_stats(r.trades)
            rows.append({"tham_so": name, "gia_tri": value,
                         "trong_config": "x" if value == getattr(cfg.strategy, name) else "",
                         "so_lenh": ts["n"],
                         "tong_lai_%": round(st["total_return"] * 100, 1),
                         "lai_kep_nam_%": round(st["cagr"] * 100, 1),
                         "sut_von_max_%": round(st["max_drawdown"] * 100, 1),
                         "profit_factor": round(ts.get("profit_factor", 0), 2)})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--sweep", action="store_true", help="kiểm tra độ nhạy tham số")
    ap.add_argument("--start", help="ngày bắt đầu, ví dụ 2023-01-01")
    ap.add_argument("--end", help="ngày kết thúc")
    ap.add_argument("--out", default="results", help="thư mục lưu kết quả")
    args = ap.parse_args()

    cfg = load_config(args.config)
    cfg.start, cfg.end = args.start or cfg.start, args.end or cfg.end
    candles = load_all(cfg.symbols, cfg.timeframe, cfg.data_dir)
    result = run_backtest(candles, cfg)

    # Mốc so sánh luôn là BTC, kể cả khi bot không giao dịch BTC.
    fee, slip, idx = cfg.costs.fee_rate, cfg.costs.slippage, result.equity.index
    btc = candles.get("BTCUSDT")
    if btc is None:
        btc = load_all(["BTCUSDT"], cfg.timeframe, cfg.data_dir)["BTCUSDT"]
    benchmarks = {
        "Mua và giữ BTC": buy_and_hold(btc, idx, cfg.initial_capital, fee, slip),
        "DCA hàng tháng BTC": monthly_dca(btc, idx, cfg.initial_capital, fee, slip),
        "Mua và giữ cả rổ": basket_buy_and_hold(candles, idx, cfg.initial_capital, fee, slip),
    }
    report = build_report(result, benchmarks, cfg)
    if args.sweep:
        report += "\n## Độ nhạy tham số\n\n" + sweep(candles, cfg).to_markdown(index=False) + "\n"
    save_outputs(result, benchmarks, report, args.out)
    print(report)
    print(f"Đã lưu vào {args.out}/: report.md, trades.csv, equity.csv, equity.png")


if __name__ == "__main__":
    main()
