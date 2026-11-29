"""So sánh các cách vào và thoát lệnh trong đúng bộ máy quản lý vốn của bot.

Khác research/capital_sim.py (mỗi lệnh 100 USDT cố định, không stop): ở đây giữ nguyên cách bot tính khối lượng
(rủi ro mỗi lệnh, trần mỗi vị thế, số vị thế tối đa, giới hạn lỗ trong ngày), stop theo ATR, phí và trượt giá
của backtest/engine.py; chỉ thay tín hiệu vào, bộ lọc xu hướng, cách thoát và khung nến.

    python research/bot_compare.py
    python research/bot_compare.py --timeframes 4h,12h --risk 0.02
"""
import argparse
import copy
import sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backtest.engine import BacktestResult, simulate  # noqa: E402
from backtest.report import curve_stats, max_drawdown, trade_stats  # noqa: E402
from bot.config import load_config  # noqa: E402
from bot.indicators import atr, ema  # noqa: E402
from signal_study import SPLIT, bar_of, build_signals, load, regime_adx  # noqa: E402

TIMEFRAMES = ("4h", "8h", "12h", "1d")
ENTRIES = {"brk20": "Đóng trên đỉnh 20 nến", "z_up2": "Nến tăng mạnh (> +2σ)"}
TRENDS = {"ema200": "giá ngày trên EMA200", "adx": "ADX ngày ≥ 25 và +DI > −DI"}
# tên: (kiểu thoát, tham số, hệ số ATR của stop, có nâng stop theo giá không)
EXITS = {
    "trail3": ("stop", None, 3.0, True),
    "trail4": ("stop", None, 4.0, True),
    "hold2d": ("hold", "2D", 3.0, False),
    "hold4d": ("hold", "4D", 3.0, False),
    "hold7d": ("hold", "7D", 3.0, False),
    "ll10": ("rule", "exit_ll10", 3.0, False),
    "ll10_trail4": ("rule", "exit_ll10", 4.0, True),
}
EXIT_TEXT = {"trail3": "Stop bám giá 3 ATR", "trail4": "Stop bám giá 4 ATR", "hold2d": "Bán sau 2 ngày",
             "hold4d": "Bán sau 4 ngày", "hold7d": "Bán sau 7 ngày", "ll10": "Đóng dưới đáy 10 nến",
             "ll10_trail4": "Đóng dưới đáy 10 nến hoặc stop bám giá 4 ATR"}
CURRENT = ("4h", "z_up2", "adx", "ll10")               # cách bot đang chạy (bot/strategy.py)
PREVIOUS = ("4h", "brk20", "ema200", "trail3")         # cách bot chạy trước đó
EMA_PERIOD = 200                                       # bộ lọc "ema200": EMA của giá đóng cửa ngày


def daily_trend_ok(df: pd.DataFrame, ema_period: int = EMA_PERIOD) -> pd.Series:
    """Bộ lọc của bot trước đây: True nếu giá đóng cửa của ngày ĐÃ KẾT THÚC gần nhất nằm trên EMA ngày.

    Kết quả của ngày D được áp cho các nến trong ngày D+1; chưa đủ dữ liệu để tính EMA thì là False.
    """
    daily_close = df["close"].resample("1D").last().dropna()
    daily_ema = ema(daily_close, ema_period)
    above = (daily_close > daily_ema).astype(float).where(daily_ema.notna()).shift(1)
    aligned = above.reindex(df.index.floor("1D")).fillna(0.0).to_numpy().astype(bool)
    return pd.Series(aligned, index=df.index, name="trend_ok")


def build_frames(candles: dict, cfg, timeframe: str) -> dict:
    """Mỗi coin một bảng: nến, ATR và momentum như của bot, cùng mọi cột tín hiệu / bộ lọc / tín hiệu bán."""
    btc = candles.get("BTCUSDT")
    frames = {}
    for sym, df in candles.items():
        out = df.copy()
        out["atr"] = atr(df, cfg.strategy.atr_period)
        out["momentum"] = df["close"].pct_change(cfg.strategy.momentum_period)
        sig, _ = build_signals(df, None if sym == "BTCUSDT" else btc, timeframe)
        for name in ENTRIES:
            out[f"sig_{name}"] = sig[name].fillna(False).astype(bool)
        out["trend_ema200"] = daily_trend_ok(df)
        out["trend_adx"] = regime_adx(df) == "up"
        out["exit_ll10"] = (df["close"] < df["low"].rolling(10).min().shift(1)).fillna(False)
        frames[sym] = out
    return frames


def run_variant(frames: dict, cfg, timeframe: str, entry: str, trend: str, exit_name: str) -> BacktestResult:
    kind, arg, mult, trail = EXITS[exit_name]
    c = copy.deepcopy(cfg)
    c.strategy.atr_stop_mult = mult
    use = {}
    for sym, f in frames.items():
        g = f[["open", "high", "low", "close", "atr", "momentum"]].copy()
        g["entry_signal"] = f[f"sig_{entry}"] & f[f"trend_{trend}"] & f["atr"].notna()
        if kind == "rule":
            g["exit_signal"] = f[arg]
        use[sym] = g
    max_bars = int(pd.Timedelta(arg) / bar_of(timeframe)) if kind == "hold" else None
    return simulate(use, c, trail=trail, max_bars=max_bars)


def summarize(res: BacktestResult, capital: float, timeframe: str) -> dict:
    eq, tr = res.equity, res.trades
    st = curve_stats(eq)
    ts = trade_stats(tr, bar_of(timeframe) / pd.Timedelta(hours=1))
    split = pd.Timestamp(SPLIT, tz="UTC")
    first, second = eq[eq.index < split], eq[eq.index >= split]
    mid = float(first.iloc[-1])
    years = (eq.index[-1] - eq.index[0]).total_seconds() / (365.25 * 86400)
    return {
        "von_cuoi": st["final"], "lai_kep_nam_%": st["cagr"] * 100, "sut_max_%": st["max_drawdown"] * 100,
        "lai/sut": st["cagr"] / -st["max_drawdown"] if st["max_drawdown"] < 0 else np.nan,
        "sharpe": st["sharpe"], "so_lenh": ts["n"], "lenh/nam": ts["n"] / years,
        "thang_%": ts.get("win_rate", np.nan) * 100, "profit_factor": ts.get("profit_factor", np.nan),
        "te_nhat_%": ts.get("worst_pct", np.nan), "ngay_giu": ts.get("avg_days_held", np.nan),
        "von_trong_coin_%": float(res.invested.mean() * 100),
        "von_cuoi_2023": mid, "lai_2020_23_%": (mid / capital - 1) * 100,
        "lai_2024_26_%": (st["final"] / mid - 1) * 100,
        "sut_2020_23_%": max_drawdown(first) * 100, "sut_2024_26_%": max_drawdown(second) * 100,
        "phi": res.total_fees,
    }


_JOB = {}        # dữ liệu dùng chung cho các tiến trình con (tạo bằng fork nên không phải sao chép)


def job(key: tuple) -> dict:
    timeframe, entry, trend, exit_name = key
    res = run_variant(_JOB["frames"][timeframe], _JOB["cfg"], timeframe, entry, trend, exit_name)
    row = {"khung": timeframe, "vao": entry, "loc": trend, "thoat": exit_name}
    row.update(summarize(res, _JOB["cfg"].initial_capital, timeframe))
    row["nam"] = (res.equity.groupby(res.equity.index.year).last()).to_dict()
    return row


def compare(cfg, timeframes, data_dir: Path, jobs: int = 8) -> pd.DataFrame:
    frames = {}
    for tf in timeframes:
        candles = {s: load(s, data_dir, tf) for s in cfg.symbols}
        frames[tf] = build_frames(candles, cfg, tf)
    _JOB.update(frames=frames, cfg=cfg)
    keys = [(tf, e, t, x) for tf in timeframes for e in ENTRIES for t in TRENDS for x in EXITS]
    with ProcessPoolExecutor(max_workers=jobs, mp_context=get_context("fork")) as pool:
        rows = list(pool.map(job, keys))
    return pd.DataFrame(rows)


def fmt_row(r) -> str:
    return (f"| {r.khung} | {ENTRIES[r.vao]} | {TRENDS[r['loc']]} | {EXIT_TEXT[r.thoat]} | {r.von_cuoi:,.0f} | "
            f"{r['lai_kep_nam_%']:+.1f}% | {r['sut_max_%']:.1f}% | {r['lai/sut']:.2f} | {r.so_lenh:.0f} | "
            f"{r['thang_%']:.0f}% | {r.profit_factor:.2f} | {r['lai_2020_23_%']:+.0f}% | {r['lai_2024_26_%']:+.0f}% | "
            f"{r['von_trong_coin_%']:.0f}% |")


HEAD = ["| Khung | Vào lệnh | Bộ lọc xu hướng | Thoát | Vốn cuối | Lãi kép/năm | Sụt tối đa | Lãi/sụt | Số lệnh | Thắng "
        "| Profit factor | Lãi đến hết 2023 | Lãi từ 2024 | Vốn nằm trong coin |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]


def build_report(df: pd.DataFrame, cfg, span: str) -> str:
    def rows_of(key):
        hit = df[(df.khung == key[0]) & (df.vao == key[1]) & (df["loc"] == key[2]) & (df.thoat == key[3])]
        return [fmt_row(r) for _, r in hit.iterrows()]

    lines = ["# So sánh cách vào/thoát trong bộ máy quản lý vốn của bot", "",
             f"- Giai đoạn: {span} | cặp: {', '.join(cfg.symbols)}",
             f"- Vốn đầu {cfg.initial_capital:.0f} USDT, có lãi kép; rủi ro mỗi lệnh {cfg.risk.risk_per_trade:.1%}, "
             f"mỗi vị thế tối đa {cfg.risk.max_position_pct:.0%} vốn, tối đa {cfg.risk.max_open_positions} vị thế",
             f"- Phí {cfg.costs.fee_rate:.2%}/chiều, trượt giá {cfg.costs.slippage:.2%}/chiều",
             "- Lãi/sụt = lãi kép mỗi năm chia cho mức sụt vốn tối đa", "",
             "## Bot đang chạy", "", *HEAD, *rows_of(CURRENT), "",
             "## Bot trước đó", "", *HEAD, *rows_of(PREVIOUS), ""]
    for tf in df.khung.unique():
        lines += [f"## Khung {tf}", "", *HEAD,
                  *[fmt_row(r) for _, r in df[df.khung == tf].sort_values("lai/sut", ascending=False).iterrows()], ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "config.yaml"))
    ap.add_argument("--timeframes", default=",".join(TIMEFRAMES))
    ap.add_argument("--risk", type=float, help="rủi ro mỗi lệnh, ví dụ 0.02 (mặc định theo config)")
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--out", default=str(ROOT / "research" / "results_bot_compare"))
    args = ap.parse_args()

    cfg = load_config(args.config)
    if args.risk:
        cfg.risk.risk_per_trade = args.risk
    df = compare(cfg, args.timeframes.split(","), Path(args.data), args.jobs)
    years = pd.DataFrame(df.pop("nam").tolist()).round(0)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    pd.concat([df, years], axis=1).round(3).to_csv(out / "bot_compare.csv", index=False)
    last = load(cfg.symbols[0], Path(args.data), "1h").index[-1]
    report = build_report(df, cfg, f"{cfg.start} đến {last:%Y-%m-%d}")
    (out / "report.md").write_text(report, encoding="utf-8")
    print(report)
    print(f"Đã lưu vào {out}/: report.md, bot_compare.csv")


if __name__ == "__main__":
    main()
