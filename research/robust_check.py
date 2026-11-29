"""Kiểm tra độ bền của các phương án vào/thoát lệnh, trong bộ máy quản lý vốn của bot (backtest/engine.py).

  1. Lệch mốc bắt đầu nến từng giờ (nến 4h có 4 mốc, 12h có 12 mốc...) rồi lấy trung bình:
     kết quả chỉ đẹp ở đúng một mốc là kết quả do may.
  2. Đổi tham số quanh phương án được chọn.
  3. Chạy trên các rổ coin khác (config_midcap_*.yaml) chưa từng dùng để tìm tín hiệu.

    python research/robust_check.py
"""
import argparse
import copy
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from bot.config import load_config  # noqa: E402
from bot.data import load_all  # noqa: E402
from backtest.engine import simulate  # noqa: E402
from bot.indicators import atr  # noqa: E402
from bot_compare import daily_trend_ok, summarize  # noqa: E402
from signal_study import HOUR, bar_of, load, regime_adx, resample_candles  # noqa: E402

TIMEFRAMES = ("1h", "2h", "4h", "6h", "8h", "12h", "1d")
OTHER_BASKETS = {"Rổ vốn hóa vừa 2021": "config_midcap_2021.yaml", "Rổ vốn hóa vừa hiện nay": "config_midcap_now.yaml"}


@dataclass(frozen=True)
class Variant:
    entry: str = "z"            # "z": nến tăng hơn `level` lần σ; "brk": đóng trên đỉnh `level` nến
    level: float = 2.0
    trend: str | None = "adx"   # "adx", "ema200" hoặc None (không lọc)
    exit: str = "ll"            # "trail": stop bám giá; "hold": bán sau `arg`; "ll": đóng dưới đáy `arg` nến
    arg: str | None = "10"
    atr: float = 3.0            # stop cách giá vào `atr` lần ATR
    sigma: int = 168            # số nến dùng để tính σ
    risk: float | None = None   # rủi ro mỗi lệnh, None = theo config

    @property
    def name(self) -> str:
        entry = f"Nến tăng > {self.level:g}σ" if self.entry == "z" else f"Đóng trên đỉnh {self.level:g} nến"
        trend = {"adx": "ADX ngày", "ema200": "EMA200 ngày", None: "không lọc"}[self.trend]
        out = {"trail": f"stop bám giá {self.atr:g} ATR", "hold": f"bán sau {self.arg} ngày".replace("D ", " "),
               "ll": f"đóng dưới đáy {self.arg} nến"}[self.exit]
        extra = "" if self.exit == "trail" or self.atr == 3 else f", stop {self.atr:g} ATR"
        extra += "" if self.sigma == 168 else f", σ {self.sigma} nến"
        extra += "" if self.risk is None else f", rủi ro {self.risk:.1%}"
        return f"{entry} | {trend} | {out}{extra}"


PREVIOUS = Variant("brk", 20, "ema200", "trail", None)    # cách bot chạy trước đó
PICK = Variant()                                          # cách bot đang chạy (bot/strategy.py)
CORE = [PREVIOUS, replace(PREVIOUS, atr=4.0), replace(PREVIOUS, exit="ll", arg="10"), replace(PREVIOUS, exit="hold", arg="7D"),
        Variant(trend="ema200", exit="trail", arg=None), Variant(trend="ema200"),
        Variant(trend="ema200", exit="hold", arg="4D"), Variant(trend="ema200", exit="hold", arg="7D"),
        replace(PREVIOUS, trend="adx", exit="ll", arg="10"), PICK,
        Variant(exit="hold", arg="4D"), Variant(exit="hold", arg="7D")]
SENSITIVITY = ([replace(PICK, level=x) for x in (1.0, 1.5, 2.5, 3.0)] + [replace(PICK, arg=x) for x in ("5", "20", "30")]
               + [replace(PICK, atr=x) for x in (2.0, 4.0)] + [replace(PICK, sigma=x) for x in (84, 336)]
               + [replace(PICK, risk=x) for x in (0.005, 0.015, 0.02)] + [replace(PICK, trend=None)])
BY_TIMEFRAME = [PREVIOUS, PICK, Variant(exit="hold", arg="4D"), Variant(exit="hold", arg="7D")]

_DATA = {}       # dữ liệu dùng chung cho các tiến trình con (tạo bằng fork nên không phải sao chép)


def shifted_bars(hourly: pd.DataFrame, timeframe: str, offset: int) -> pd.DataFrame:
    """Gộp nến 1h thành nến `timeframe` bắt đầu lệch `offset` giờ so với 00:00 UTC."""
    df = hourly.copy()
    df.index = df.index - offset * HOUR
    out = resample_candles(df, timeframe, "1h")
    out.index = out.index + offset * HOUR
    return out


def by_day(flag: np.ndarray, source: pd.DatetimeIndex, target: pd.DatetimeIndex) -> np.ndarray:
    """Bộ lọc xu hướng có một giá trị cho mỗi ngày UTC: lấy theo ngày, không theo giờ mở nến."""
    daily = pd.Series(flag, index=source.floor("1D"))
    daily = daily[~daily.index.duplicated()]
    return daily.reindex(target.floor("1D")).fillna(False).to_numpy(dtype=bool)


def run(key: tuple) -> dict:
    basket, timeframe, offset, v = key
    cfg = copy.deepcopy(_DATA["cfg"][basket])
    cfg.strategy.atr_stop_mult = v.atr
    if v.risk:
        cfg.risk.risk_per_trade = v.risk
    frames = {}
    for sym, base in _DATA["candles"][basket].items():
        # bộ lọc xu hướng luôn tính trên ngày UTC thật (từ dữ liệu gốc), không phụ thuộc mốc nến
        df = shifted_bars(base, timeframe, offset) if _DATA["hourly"][basket] else base
        f = df[["open", "high", "low", "close"]].copy()
        f["atr"] = atr(df, cfg.strategy.atr_period)
        f["momentum"] = df["close"].pct_change(cfg.strategy.momentum_period)
        if v.entry == "z":
            ret = df["close"].pct_change()
            sig = ret / ret.rolling(v.sigma).std().shift(1) > v.level
        else:
            sig = df["close"] > df["high"].rolling(int(v.level)).max().shift(1)
        if v.trend == "adx":
            ok = by_day(regime_adx(base) == "up", base.index, df.index)
        elif v.trend == "ema200":
            ok = by_day(daily_trend_ok(base).to_numpy(), base.index, df.index)
        else:
            ok = True
        f["entry_signal"] = sig & ok & f["atr"].notna()
        if v.exit == "ll":
            f["exit_signal"] = (df["close"] < df["low"].rolling(int(v.arg)).min().shift(1)).fillna(False)
        frames[sym] = f
    max_bars = int(pd.Timedelta(v.arg) / bar_of(timeframe)) if v.exit == "hold" else None
    res = simulate(frames, cfg, trail=(v.exit == "trail"), max_bars=max_bars)
    row = {"ro": basket, "khung": timeframe, "lech_gio": offset, "phuong_an": v.name}
    row.update(summarize(res, cfg.initial_capital, timeframe))
    return row


def averaged(df: pd.DataFrame) -> pd.DataFrame:
    """Trung bình qua các mốc nến; lãi/sụt tính từ hai số trung bình."""
    g = df.groupby(["ro", "khung", "phuong_an"], sort=False)
    out = g.agg(so_moc=("lech_gio", "size"), von_cuoi=("von_cuoi", "mean"), von_min=("von_cuoi", "min"),
                von_max=("von_cuoi", "max"), lai_nam=("lai_kep_nam_%", "mean"), sut=("sut_max_%", "mean"),
                so_lenh=("so_lenh", "mean"), thang=("thang_%", "mean"), pf=("profit_factor", "mean"),
                lai_truoc=("lai_2020_23_%", "mean"), lai_sau=("lai_2024_26_%", "mean"),
                lai_sau_min=("lai_2024_26_%", "min"), sut_sau=("sut_2024_26_%", "mean")).reset_index()
    out["lai/sut"] = out.lai_nam / -out.sut
    return out


HEAD = ["| Vốn cuối | (thấp nhất - cao nhất) | Lãi kép/năm | Sụt tối đa | Lãi/sụt | Số lệnh | Thắng | Lãi đến hết 2023 "
        "| Lãi từ 2024 | (mốc tệ nhất) | Sụt từ 2024 |", "|---|---|---|---|---|---|---|---|---|---|---|"]


def cells(r) -> str:
    return (f"| {r.von_cuoi:,.0f} | {r.von_min:,.0f} - {r.von_max:,.0f} | {r.lai_nam:+.1f}% | {r.sut:.1f}% | "
            f"{r['lai/sut']:.2f} | {r.so_lenh:.0f} | {r.thang:.0f}% | {r.lai_truoc:+.0f}% | {r.lai_sau:+.0f}% | "
            f"{r.lai_sau_min:+.0f}% | {r.sut_sau:.1f}% |")


def table(rows: pd.DataFrame, first: str, label) -> list[str]:
    return [f"| {first} {HEAD[0]}", f"|---{HEAD[1]}", *[f"| {label(r)} {cells(r)}" for _, r in rows.iterrows()], ""]


def build_report(avg: pd.DataFrame, cfg, main: str, timeframe: str, span: str) -> str:
    m = avg[avg.ro == main]
    names = lambda vs: [v.name for v in vs]                                      # noqa: E731
    pick = lambda d, vs: d.set_index("phuong_an").loc[names(vs)].reset_index()   # noqa: E731
    lines = ["# Kiểm tra độ bền các phương án vào/thoát lệnh", "",
             f"- Giai đoạn: {span} | cặp: {', '.join(cfg.symbols)}",
             f"- Vốn đầu {cfg.initial_capital:.0f} USDT, có lãi kép; rủi ro mỗi lệnh {cfg.risk.risk_per_trade:.1%} "
             f"(trừ khi ghi khác), mỗi vị thế tối đa {cfg.risk.max_position_pct:.0%} vốn, "
             f"tối đa {cfg.risk.max_open_positions} vị thế; đã trừ phí và trượt giá",
             "- Mỗi dòng là trung bình qua mọi mốc bắt đầu nến (lệch từng giờ so với 00:00 UTC); "
             "lãi/sụt = lãi kép mỗi năm chia cho mức sụt vốn tối đa",
             f"- Bot đang chạy phương án \"{PICK.name}\"; dòng đầu mỗi bảng khung {timeframe} là cách bot chạy trước đó", "",
             f"## Khung {timeframe}: các phương án chính", "",
             *table(pick(m[m.khung == timeframe], CORE), "Phương án", lambda r: r.phuong_an),
             f"## Khung {timeframe}: đổi tham số quanh phương án \"{PICK.name}\"", "",
             *table(pick(m[m.khung == timeframe], [PICK] + SENSITIVITY), "Phương án", lambda r: r.phuong_an)]
    for v in BY_TIMEFRAME:
        rows = m[m.phuong_an == v.name]
        lines += [f"## Theo khung nến: {v.name}", "", *table(rows, "Khung (số mốc)", lambda r: f"{r.khung} ({r.so_moc})")]
    for basket in avg.ro.unique():
        if basket != main:
            rows = pick(avg[avg.ro == basket], CORE)
            lines += [f"## {basket} (khung {timeframe}, nến gốc của sàn)", "", *table(rows, "Phương án", lambda r: r.phuong_an)]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "config.yaml"))
    ap.add_argument("--data", default=str(ROOT / "data"))
    ap.add_argument("--jobs", type=int, default=16)
    ap.add_argument("--out", default=str(ROOT / "research" / "results_robust"))
    args = ap.parse_args()

    main_name = "5 coin của bot"
    cfg = load_config(args.config)
    data = Path(args.data)
    _DATA.update(cfg={main_name: cfg}, hourly={main_name: True},
                 candles={main_name: {s: load(s, data, "1h") for s in cfg.symbols}})
    for name, path in OTHER_BASKETS.items():
        c = load_config(ROOT / path)
        try:
            _DATA["candles"][name] = load_all(c.symbols, c.timeframe, data)
        except FileNotFoundError:
            continue
        _DATA["cfg"][name], _DATA["hourly"][name] = c, False
    tf = cfg.timeframe
    hours = lambda t: int(bar_of(t) / HOUR)                                      # noqa: E731
    keys = [(main_name, tf, off, v) for off in range(hours(tf)) for v in CORE + SENSITIVITY]
    keys += [(main_name, t, off, v) for t in TIMEFRAMES if t != tf for off in range(hours(t)) for v in BY_TIMEFRAME]
    keys += [(name, _DATA["cfg"][name].timeframe, 0, v) for name in _DATA["cfg"] if name != main_name for v in CORE]
    with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context("fork")) as pool:
        df = pd.DataFrame(list(pool.map(run, keys, chunksize=2)))

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    df.round(3).to_csv(out / "robust_runs.csv", index=False)
    avg = averaged(df)
    avg.round(3).to_csv(out / "robust_average.csv", index=False)
    last = _DATA["candles"][main_name][cfg.symbols[0]].index[-1]
    report = build_report(avg, cfg, main_name, tf, f"{cfg.start} đến {last:%Y-%m-%d}")
    (out / "report.md").write_text(report, encoding="utf-8")
    print(report)
    print(f"Đã lưu vào {out}/: report.md, robust_average.csv, robust_runs.csv ({len(df)} lần chạy)")


if __name__ == "__main__":
    main()
