"""Tính chỉ số hiệu suất và xuất báo cáo."""
from pathlib import Path

import numpy as np
import pandas as pd


def max_drawdown(equity: pd.Series) -> float:
    return float((equity / equity.cummax() - 1).min())


def curve_stats(equity: pd.Series) -> dict:
    daily = equity.resample("1D").last().dropna()
    returns = daily.pct_change().dropna()
    years = (equity.index[-1] - equity.index[0]).total_seconds() / (365.25 * 86400)
    total = equity.iloc[-1] / equity.iloc[0] - 1
    sharpe = returns.mean() / returns.std() * np.sqrt(365) if returns.std() > 0 else 0.0
    return {
        "final": float(equity.iloc[-1]),
        "total_return": float(total),
        "cagr": float((1 + total) ** (1 / years) - 1) if years > 0 and total > -1 else float("nan"),
        "max_drawdown": max_drawdown(equity),
        "sharpe": float(sharpe),
    }


def trade_stats(trades: pd.DataFrame, bar_hours: float = 4.0) -> dict:
    if trades.empty:
        return {"n": 0}
    wins, losses = trades[trades.pnl > 0], trades[trades.pnl <= 0]
    gross_win, gross_loss = wins.pnl.sum(), -losses.pnl.sum()
    return {
        "n": len(trades),
        "win_rate": len(wins) / len(trades),
        "profit_factor": float(gross_win / gross_loss) if gross_loss > 0 else float("inf"),
        "avg_win_pct": float(wins.pnl_pct.mean()) if len(wins) else 0.0,
        "avg_loss_pct": float(losses.pnl_pct.mean()) if len(losses) else 0.0,
        "best_pct": float(trades.pnl_pct.max()),
        "worst_pct": float(trades.pnl_pct.min()),
        "avg_days_held": float(trades.bars_held.mean() * bar_hours / 24),
        "top5_share": float(trades.pnl.nlargest(5).sum() / trades.pnl.sum())
        if trades.pnl.sum() > 0 else float("nan"),
    }


def yearly_returns(curves: dict) -> pd.DataFrame:
    """Lợi nhuận theo từng năm dương lịch của mỗi đường vốn (%)."""
    out = {}
    for name, eq in curves.items():
        year_end = eq.groupby(eq.index.year).last()
        prev = year_end.shift(1)
        prev.iloc[0] = eq.iloc[0]
        out[name] = (year_end / prev - 1) * 100
    return pd.DataFrame(out).round(1)


def per_symbol(trades: pd.DataFrame) -> pd.DataFrame:
    if trades.empty:
        return pd.DataFrame()
    g = trades.groupby("symbol")
    return pd.DataFrame({
        "so_lenh": g.size(),
        "ty_le_thang_%": (g.apply(lambda t: (t.pnl > 0).mean(), include_groups=False) * 100).round(1),
        "lai_lo_USDT": g.pnl.sum().round(2),
    }).sort_values("lai_lo_USDT", ascending=False)


def pct(x: float) -> str:
    return "n/a" if x != x else f"{x * 100:+.1f}%"


def build_report(result, benchmarks: dict, cfg, bar_hours: float = 4.0) -> str:
    eq = result.equity
    curves = {"Bot": eq, **benchmarks}
    stats = {name: curve_stats(c) for name, c in curves.items()}
    ts = trade_stats(result.trades, bar_hours)
    s = cfg.strategy
    lines = [
        "# Báo cáo backtest",
        "",
        f"- Giai đoạn: {eq.index[0]:%Y-%m-%d} đến {eq.index[-1]:%Y-%m-%d}",
        f"- Cặp: {', '.join(cfg.symbols)} | khung {cfg.timeframe}",
        f"- Chiến lược: mua khi nến tăng hơn {s.surge_sigma:g}σ (σ của {s.sigma_period} nến trước) và ADX({s.adx_period}) "
        f"ngày >= {s.adx_min:g} với +DI > -DI; stop cố định {s.atr_stop_mult:g} x ATR({s.atr_period}); "
        f"bán khi nến đóng dưới đáy {s.exit_low_period} nến",
        f"- Vốn đầu: {cfg.initial_capital:.0f} USDT | phí {cfg.costs.fee_rate * 100:.2f}%/chiều | "
        f"trượt giá {cfg.costs.slippage * 100:.2f}%/chiều",
        "",
        "## So sánh",
        "",
        "| | Vốn cuối (USDT) | Tổng lãi | Lãi kép/năm | Sụt vốn tối đa | Sharpe |",
        "|---|---|---|---|---|---|",
    ]
    for name, st in stats.items():
        lines.append(f"| {name} | {st['final']:.0f} | {pct(st['total_return'])} | {pct(st['cagr'])} | "
                     f"{pct(st['max_drawdown'])} | {st['sharpe']:.2f} |")
    lines += ["", "## Lệnh của bot", ""]
    if ts["n"] == 0:
        lines.append("Không có lệnh nào.")
    else:
        lines += [
            f"- Số lệnh: {ts['n']}",
            f"- Tỷ lệ thắng: {ts['win_rate'] * 100:.1f}%",
            f"- Profit factor (tổng lãi / tổng lỗ): {ts['profit_factor']:.2f}",
            f"- Lệnh thắng trung bình: {ts['avg_win_pct']:+.1f}% | lệnh thua trung bình: {ts['avg_loss_pct']:+.1f}%",
            f"- Lệnh tốt nhất: {ts['best_pct']:+.1f}% | tệ nhất: {ts['worst_pct']:+.1f}%",
            f"- Thời gian giữ trung bình: {ts['avg_days_held']:.1f} ngày",
            f"- 5 lệnh lớn nhất chiếm {ts['top5_share'] * 100:.0f}% tổng lãi ròng",
            f"- Tổng phí đã trả: {result.total_fees:.2f} USDT",
            f"- Tỷ lệ vốn nằm trong coin (trung bình): {result.invested.mean() * 100:.0f}% | "
            f"thời gian có vị thế: {(result.invested > 0).mean() * 100:.0f}%",
        ]
    lines += ["", "## Lợi nhuận theo năm (%)", "", yearly_returns(curves).to_markdown()]
    ps = per_symbol(result.trades)
    if not ps.empty:
        lines += ["", "## Theo từng cặp", "", ps.to_markdown()]
    return "\n".join(lines) + "\n"


def save_outputs(result, benchmarks: dict, report: str, out_dir: str | Path = "results"):
    out = Path(out_dir)
    out.mkdir(exist_ok=True)
    (out / "report.md").write_text(report, encoding="utf-8")
    result.trades.to_csv(out / "trades.csv", index=False)
    pd.DataFrame({"bot": result.equity, **{k: v for k, v in benchmarks.items()}}).to_csv(out / "equity.csv")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True,
                                   gridspec_kw={"height_ratios": [3, 1]})
    ax1.plot(result.equity.index, result.equity, label="Bot", linewidth=1.8)
    for name, c in benchmarks.items():
        ax1.plot(c.index, c, label=name, linewidth=1.1, alpha=0.8)
    ax1.set_yscale("log")
    ax1.set_ylabel("Giá trị tài khoản (USDT, thang log)")
    ax1.legend()
    ax1.grid(alpha=0.3)
    dd = (result.equity / result.equity.cummax() - 1) * 100
    ax2.fill_between(dd.index, dd, 0, alpha=0.5)
    ax2.set_ylabel("Sụt vốn của bot (%)")
    ax2.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(out / "equity.png", dpi=120)
    plt.close(fig)
