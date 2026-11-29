"""Bán ở nến nào? Mua theo tín hiệu, thử nhiều thời điểm bán, có phí và trượt giá.

    python research/download_candles.py                         # tải dữ liệu 1h trước
    python research/exit_study.py                               # khung 1h, 5 tín hiệu bắt hồi
    python research/exit_study.py --timeframe 4h --signals all  # khung 4h, mọi tín hiệu
    python research/exit_study.py --signals red5,z_dn3          # chọn tín hiệu theo tên

Cách mô phỏng:
- Tín hiệu tính trên nến đã đóng (nến t), mua ở giá mở cửa nến t+1.
- Bán theo số nến: giữ N nến, bán ở giá đóng cửa nến t+N. Ngoài các mốc theo số nến, mỗi khung có thêm
  các mốc theo thời gian (1, 2, 3, 4, 7, 14, 28 ngày) để so được giữa các khung.
- Bán theo điều kiện: điều kiện xét trên nến đã đóng, bán ở giá mở cửa nến kế tiếp;
  quá số nến tối đa mà chưa có điều kiện thì bán.
- Mỗi coin chỉ giữ một lệnh của một tín hiệu tại một thời điểm: đang giữ thì bỏ qua tín hiệu mới.
- Phí và trượt giá lấy từ config.yaml, tính cả hai chiều.
- Giai đoạn thị trường (tăng / giảm / sideway) lấy tại thời điểm có tín hiệu.
- Xếp hạng: cách bán của mỗi tín hiệu được chọn bằng dữ liệu trước mốc SPLIT, rồi xem lại ở phần sau mốc.
- t-stat gom cụm theo tháng: các lệnh cùng tháng (của cả 5 coin) coi như một quan sát.
"""
import argparse
import multiprocessing
import os
import sys
from bisect import bisect_left
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
from bot.config import load_config  # noqa: E402
from bot.indicators import ema  # noqa: E402
from signal_study import (REGIMES, SPLIT, TIME_GROUPS, bar_of, build_signals, cluster_t, load, regime_adx,  # noqa: E402
                          rsi)

SIGNALS = {
    "red5": "5 nến đỏ liên tiếp",
    "pullback_rsi2": "RSI(2) < 5 khi giá trên EMA200",
    "z_dn3": "Nến giảm rất mạnh (< -3σ)",
    "brkdn20": "Đóng dưới đáy 20 nến",
    "rsi14_lt20": "RSI(14) < 20",
}
HOLDS = (1, 2, 3, 4, 6, 8, 12, 18, 24, 36, 48, 72, 96, 168)     # số nến giữ, dùng cho mọi khung
HOLD_TIMES = ("1D", "2D", "3D", "4D", "7D", "14D", "28D")       # thêm: các mốc theo thời gian, đổi ra số nến
MAX_HOLD = 72
TREND_MAX_HOLD = 360
RULES = {
    "green": "Nến xanh đầu tiên",
    "prev_high": "Đóng trên đỉnh nến trước",
    "rsi2_gt50": "RSI(2) > 50",
    "rsi2_gt70": "RSI(2) > 70",
    "sma5": "Đóng trên SMA5",
    "ema20": "Đóng trên EMA20",
    "below_ema20": "Đóng dưới EMA20",
    "below_ll10": "Đóng dưới đáy 10 nến",
}
RULE_MAX_HOLD = {"below_ema20": TREND_MAX_HOLD, "below_ll10": TREND_MAX_HOLD}   # còn lại: MAX_HOLD
SCOPES = {"all": "Mọi giai đoạn", **REGIMES}
EPOCH = pd.Timestamp("2019-01-01", tz="UTC")


def holds_for(timeframe: str) -> tuple[int, ...]:
    """Các số nến giữ được thử ở khung này: HOLDS cộng với HOLD_TIMES đổi ra số nến."""
    bar = bar_of(timeframe)
    extra = {int(pd.Timedelta(x) / bar) for x in HOLD_TIMES
             if pd.Timedelta(x) >= bar and pd.Timedelta(x) % bar == pd.Timedelta(0)}
    return tuple(sorted(set(HOLDS) | extra))


def exits_for(timeframe: str) -> list[str]:
    return [f"h{h}" for h in holds_for(timeframe)] + list(RULES)


def is_exit(name: str) -> bool:
    return name in RULES or (name[:1] == "h" and name[1:].isdigit() and int(name[1:]) > 0)


def exit_conditions(df: pd.DataFrame) -> dict:
    o, h, l, c = df["open"], df["high"], df["low"], df["close"]
    r2, e20 = rsi(c, 2), ema(c, 20)
    cond = {"green": c > o, "prev_high": c > h.shift(1), "rsi2_gt50": r2 > 50, "rsi2_gt70": r2 > 70,
            "sma5": c > c.rolling(5).mean(), "ema20": c > e20,
            "below_ema20": c < e20, "below_ll10": c < l.rolling(10).min().shift(1)}
    return {k: v.fillna(False).to_numpy(dtype=bool) for k, v in cond.items()}


def next_true(cond: np.ndarray) -> np.ndarray:
    """nxt[i] = vị trí nhỏ nhất j >= i mà cond[j] đúng; không có thì bằng len(cond)."""
    n = len(cond)
    nxt = np.full(n + 1, n, dtype=np.int64)
    for i in range(n - 1, -1, -1):
        nxt[i] = i if cond[i] else nxt[i + 1]
    return nxt


def bar_ticks(index: pd.DatetimeIndex, timeframe: str) -> np.ndarray:
    """Số thứ tự nến tính từ EPOCH: hai nến liền nhau hơn kém đúng 1, chỗ sàn thiếu nến thì nhảy số."""
    return ((index - EPOCH) / bar_of(timeframe)).to_numpy().astype(np.int64)


def simulate(sig_pos, O, C, L, ticks, cost_mult, hold=None, nxt=None, max_hold=MAX_HOLD):
    """Trả về 5 mảng, mỗi phần tử một lệnh: vị trí nến tín hiệu, vị trí nến thoát, lãi gộp, lãi ròng,
    mức sụt sâu nhất trong lúc giữ.

    cost_mult = (1 - slip) * (1 - fee) / ((1 + slip) * (1 + fee)).
    """
    n = len(O)
    t = np.asarray(sig_pos, dtype=np.int64)
    t = t[t + 1 < n]
    if hold is not None:
        e = last = t + hold                             # bán ở giá đóng cửa nến e
    else:
        e = np.minimum(nxt[t + 1], t + max_hold)        # điều kiện đúng ở nến e, bán ở giá mở cửa nến e+1
        last = e + 1
    ok = last < n                                       # hết dữ liệu trước khi bán
    t, e, last = t[ok], e[ok], last[ok]
    ok = ticks[last] - ticks[t] == last - t             # sàn thiếu nến trong lúc giữ
    t, e, last = t[ok], e[ok], last[ok]

    # mỗi lúc chỉ giữ một lệnh: lệnh kế tiếp là tín hiệu đầu tiên kể từ nến `last` của lệnh trước
    starts, frees, keep, i = t.tolist(), last.tolist(), [], 0
    while i < len(starts):
        keep.append(i)
        i = bisect_left(starts, frees[i], i + 1)
    keep = np.asarray(keep, dtype=np.int64)
    t, e, last = t[keep], e[keep], last[keep]
    if len(t) == 0:
        return t, e, np.empty(0), np.empty(0), np.empty(0)

    entry = O[t + 1]
    gross = (C[e] if hold is not None else O[last]) / entry
    cuts = np.empty(2 * len(t), dtype=np.int64)         # đáy thấp nhất của các nến t+1 .. e
    cuts[0::2], cuts[1::2] = t + 1, e + 1
    low = np.minimum.reduceat(L, cuts[:-1] if cuts[-1] >= n else cuts)[0::2]
    return t, e, gross - 1, gross * cost_mult - 1, low / entry - 1


def pick_signals(meta: dict, which) -> dict:
    """'default' = 5 tín hiệu bắt hồi; 'all' = mọi tín hiệu trừ giờ/thứ; hoặc danh sách tên (chuỗi cách nhau dấu phẩy)."""
    if which is None or which == "default":
        return dict(SIGNALS)
    if which == "all":
        return {k: label for k, (group, label) in meta.items() if group not in TIME_GROUPS}
    names = [x.strip() for x in which.split(",") if x.strip()] if isinstance(which, str) else list(which)
    unknown = [x for x in names if x not in meta]
    if unknown:
        raise SystemExit(f"Không có tín hiệu: {', '.join(unknown)}")
    return {k: meta[k][1] for k in names}


def prepare(candles: dict, start: str, timeframe: str = "1h", which="default") -> tuple[dict, dict]:
    """Tính sẵn mọi thứ chỉ phụ thuộc vào nến: giá, tín hiệu, giai đoạn, điều kiện bán. Trả về (dữ liệu, nhãn)."""
    t0, split, btc = pd.Timestamp(start, tz="UTC"), pd.Timestamp(SPLIT, tz="UTC"), candles.get("BTCUSDT")
    built, meta = {}, {}
    for sym, df in candles.items():
        built[sym], m = build_signals(df, None if sym == "BTCUSDT" else btc, timeframe)
        meta.update(m)                                   # tín hiệu "BTC dẫn dắt" không có ở chính BTC
    labels = pick_signals(meta, which)
    prep = {}
    for sym, df in candles.items():
        sig, regime = built[sym], regime_adx(df)
        usable = np.asarray(df.index >= t0) & pd.notna(regime)
        none = np.zeros(len(df), dtype=bool)
        prep[sym] = {
            "O": df["open"].to_numpy(), "C": df["close"].to_numpy(), "L": df["low"].to_numpy(),
            "ticks": bar_ticks(df.index, timeframe), "time": df.index,
            "oos": np.asarray(df.index >= split), "year": df.index.year.to_numpy(),
            "month": (df.index.year * 12 + df.index.month - EPOCH.year * 12).to_numpy(),
            "sig": {k: sig[k].to_numpy() if k in sig else none for k in labels},
            "scope": {"all": usable, **{r: usable & (regime == r) for r in REGIMES}},
            "nxt": {k: next_true(v) for k, v in exit_conditions(df).items()},
        }
    return prep, labels


def baseline(prep: dict, holds) -> dict:
    """Mức nền: mua ở MỌI nến của giai đoạn rồi giữ N nến. Trả về {(kỳ, giai đoạn, cách bán): lãi gộp trung bình}."""
    acc = defaultdict(lambda: [0.0, 0])
    for p in prep.values():
        O, C, ticks, n = p["O"], p["C"], p["ticks"], len(p["O"])
        for hold in holds:
            if hold >= n:
                continue
            t = np.arange(n - hold)
            ok = ticks[t + hold] - ticks[t] == hold
            fwd = C[t + hold] / O[t + 1] - 1
            oos = p["oos"][:n - hold]
            for scope, m in p["scope"].items():
                mm = m[:n - hold] & ok
                for per, pm in (("all", mm), ("is", mm & ~oos), ("oos", mm & oos)):
                    a = acc[(per, scope, f"h{hold}")]
                    a[0] += fwd[pm].sum()
                    a[1] += int(pm.sum())
    return {k: s / c for k, (s, c) in acc.items() if c}


def trade_stats(bars, gross, net, mae, month, base: float) -> dict:
    wins, losses = net[net > 0].sum(), -net[net <= 0].sum()
    return {"trades": len(net), "bars_avg": bars.mean(), "win_%": (net > 0).mean() * 100,
            "net_bp": net.mean() * 1e4, "net_median_bp": np.median(net) * 1e4,
            "gross_bp": gross.mean() * 1e4, "base_gross_bp": base * 1e4,
            "excess_bp": (gross.mean() - base) * 1e4, "t_net": cluster_t(net, month),
            "profit_factor": wins / losses if losses > 0 else np.nan,
            "sum_net_%": net.sum() * 100, "net_per_bar_bp": net.sum() / bars.sum() * 1e4,
            "mae_median_%": np.median(mae) * 100, "mae_p05_%": np.quantile(mae, 0.05) * 100,
            "worst_trade_%": net.min() * 100}


_JOB = {}        # dữ liệu dùng chung cho các tiến trình con (tạo bằng fork nên không phải sao chép)


def signal_stats(name: str) -> tuple[list, list, list]:
    """Mọi tổ hợp (giai đoạn, cách bán) của một tín hiệu, gộp cả các coin. Trả về (thống kê, theo năm, theo coin)."""
    prep, base, exits, cost_mult = _JOB["prep"], _JOB["base"], _JOB["exits"], _JOB["cost_mult"]
    symbols = list(prep)
    rows, by_year, by_sym = [], [], []
    for scope in SCOPES:
        pos = [np.flatnonzero(p["sig"][name] & p["scope"][scope]) for p in prep.values()]
        for exit_name in exits:
            kw = ({"hold": int(exit_name[1:])} if exit_name not in RULES
                  else {"max_hold": RULE_MAX_HOLD.get(exit_name, MAX_HOLD)})
            parts = []
            for code, p in enumerate(prep.values()):
                if exit_name in RULES:
                    kw["nxt"] = p["nxt"][exit_name]
                t, e, gross, net, mae = simulate(pos[code], p["O"], p["C"], p["L"], p["ticks"], cost_mult, **kw)
                if len(t):
                    parts.append((np.full(len(t), code), p["oos"][t + 1], p["year"][t + 1], p["month"][t + 1],
                                  e - t, gross, net, mae))
            if not parts:
                continue
            sym, oos, year, month, bars, gross, net, mae = (np.concatenate(x) for x in zip(*parts))
            key = {"signal": name, "scope": scope, "exit": exit_name}
            for per, m in (("all", np.ones(len(net), dtype=bool)), ("is", ~oos), ("oos", oos)):
                if m.any():
                    rows.append({"period": per, **key, **trade_stats(
                        bars[m], gross[m], net[m], mae[m], month[m], base.get((per, scope, exit_name), np.nan))})
            for col, values, out in (("year", year, by_year), ("symbol", sym, by_sym)):
                for v in np.unique(values):
                    x = net[values == v]
                    out.append({**key, col: int(v) if col == "year" else symbols[v], "trades": len(x),
                                "net_bp": x.mean() * 1e4, "sum_net_pct": x.sum() * 100})
    return rows, by_year, by_sym


def study(candles: dict, cfg, start: str, timeframe: str = "1h", which="default",
          jobs: int = 1) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """Chạy mọi tổ hợp (tín hiệu, giai đoạn, cách bán). Trả về (thống kê, theo năm, theo coin, nhãn tín hiệu)."""
    fee, slip = cfg.costs.fee_rate, cfg.costs.slippage
    prep, labels = prepare(candles, start, timeframe, which)
    _JOB.update(prep=prep, base=baseline(prep, holds_for(timeframe)), exits=exits_for(timeframe),
                cost_mult=(1 - slip) * (1 - fee) / ((1 + slip) * (1 + fee)))
    if jobs > 1:
        with ProcessPoolExecutor(jobs, mp_context=multiprocessing.get_context("fork")) as pool:
            results = list(pool.map(signal_stats, labels))
    else:
        results = [signal_stats(name) for name in labels]
    _JOB.clear()
    stats, by_year, by_sym = (pd.DataFrame([r for res in results for r in res[i]]) for i in range(3))
    stats.insert(2, "label", stats["signal"].map(labels))
    return stats, by_year, by_sym, labels


def leaderboard(stats: pd.DataFrame, scope: str, min_trades: int, top: int = 12) -> pd.DataFrame:
    """Mỗi tín hiệu: chọn cách bán có t-stat lãi ròng cao nhất ở 2020-23, rồi ghép kết quả 2024-26 của đúng cách đó."""
    s = stats[stats["scope"] == scope]
    is_ = s[(s["period"] == "is") & (s["trades"] >= min_trades)].dropna(subset=["t_net"])
    if is_.empty:
        return is_
    best = is_.loc[is_.groupby("signal")["t_net"].idxmax()].sort_values("t_net", ascending=False).head(top)
    oos = s[s["period"] == "oos"].set_index(["signal", "exit"])
    extra = oos.reindex(pd.MultiIndex.from_frame(best[["signal", "exit"]]))
    for col in ("trades", "win_%", "net_bp", "t_net", "sum_net_%", "excess_bp"):
        best[f"oos_{col}"] = extra[col].to_numpy()
    return best


def exit_label(name: str) -> str:
    return RULES.get(name) or f"Giữ {name[1:]} nến"


def build_report(stats, by_year, span, symbols, cost_bp, labels, timeframe="1h", min_trades=100) -> str:
    st = stats.set_index(["period", "signal", "scope", "exit"])
    L = [f"# Bán ở nến nào? Khung {timeframe}, có phí", "",
         f"- Dữ liệu: {', '.join(symbols)} | nến {timeframe} | {span[0]:%Y-%m-%d} đến "
         f"{span[1]:%Y-%m-%d} | {len(labels)} tín hiệu",
         "- Mua ở giá mở cửa nến ngay sau tín hiệu. Mỗi coin chỉ giữ một lệnh của một tín hiệu tại một thời điểm.",
         f"- Lãi ròng đã trừ phí + trượt giá khứ hồi {cost_bp:.0f} bp (1 bp = 0,01%).",
         f"- Bán theo điều kiện: xét trên nến đã đóng, bán ở giá mở cửa nến kế tiếp, giữ tối đa {MAX_HOLD} nến "
         f"({TREND_MAX_HOLD} nến với hai kiểu bán theo xu hướng).",
         "- 2020-23 là giai đoạn dùng để chọn cách bán; 2024-26 là giai đoạn kiểm tra lại.", ""]

    # --- bảng xếp hạng: chọn bằng 2020-23, kiểm tra bằng 2024-26
    boards = {scope: leaderboard(stats, scope, min_trades) for scope in SCOPES}
    for scope, title in SCOPES.items():
        b = boards[scope]
        L += [f"## {title}: xếp hạng tín hiệu + cách bán", "",
              f"Mỗi tín hiệu lấy cách bán tốt nhất ở 2020-23 (t-stat lãi ròng, ít nhất {min_trades} lệnh). "
              "Mỗi ô: lãi ròng mỗi lệnh (bp) / tỷ lệ thắng / số lệnh.", "",
              "| Tín hiệu | Cách bán | Giữ TB (nến) | 2020-23 | t | Tổng lãi 2020-23 | 2024-26 | t | Tổng lãi 2024-26 |",
              "|---|---|---|---|---|---|---|---|---|"]
        for _, r in b.iterrows():
            oos = "-" if pd.isna(r["oos_trades"]) else f"{r['oos_net_bp']:+.0f} / {r['oos_win_%']:.0f}% / {int(r['oos_trades'])}"
            oos_t = "-" if pd.isna(r["oos_t_net"]) else f"{r['oos_t_net']:+.1f}"
            oos_sum = "-" if pd.isna(r["oos_sum_net_%"]) else f"{r['oos_sum_net_%']:+.0f}%"
            L.append(f"| {labels[r['signal']]} | {exit_label(r['exit'])} | {r['bars_avg']:.1f} | "
                     f"{r['net_bp']:+.0f} / {r['win_%']:.0f}% / {int(r['trades'])} | {r['t_net']:+.1f} | {r['sum_net_%']:+.0f}% | "
                     f"{oos} | {oos_t} | {oos_sum} |")
        L.append("")

    detail = list(labels) if len(labels) <= 8 else list(dict.fromkeys(
        s for scope in ("up", "all") for s in boards[scope]["signal"].head(3)))
    holds = [f"h{h}" for h in (1, 2, 3, 4, 6, 8, 12, 24, 48)]
    for scope in ("up", "all"):
        L += [f"## {SCOPES[scope]}: tín hiệu đóng góp thêm bao nhiêu theo số nến giữ", "",
              "Lãi gộp của lệnh theo tín hiệu trừ đi lãi gộp khi mua ở một nến bất kỳ của cùng giai đoạn "
              "rồi giữ cùng số nến (bp, cả giai đoạn 2020-26).", "",
              "| Tín hiệu | " + " | ".join(h[1:] + " nến" for h in holds) + " |", "|---|" + "---|" * len(holds)]
        for sig in detail:
            cells = [f"{st.loc[('all', sig, scope, h), 'excess_bp']:+.0f}" if ("all", sig, scope, h) in st.index else "-" for h in holds]
            L.append(f"| {labels[sig]} | " + " | ".join(cells) + " |")
        L.append("")

    exits = ["h1", "h2", "h4", "h8", "h24", "h72", "green", "prev_high", "rsi2_gt70", "sma5", "below_ema20", "below_ll10"]
    for scope, title in SCOPES.items():
        L += [f"## {title}: lãi ròng mỗi lệnh theo cách bán", "",
              "Mỗi ô: lãi ròng trung bình (bp) / tỷ lệ lệnh có lãi sau phí / số lệnh.", ""]
        for sig in detail:
            L += [f"**{labels[sig]}**", "", "| Cách bán | Giữ TB (nến) | 2020-23 | 2024-26 | t 2020-23 | t 2024-26 |", "|---|---|---|---|---|---|"]
            for e in exits:
                cells, ts = [], []
                for per in ("is", "oos"):
                    key = (per, sig, scope, e)
                    if key in st.index:
                        r = st.loc[key]
                        cells.append(f"{r['net_bp']:+.0f} / {r['win_%']:.0f}% / {int(r['trades'])}")
                        ts.append(f"{r['t_net']:+.1f}")
                    else:
                        cells.append("-")
                        ts.append("-")
                bars = st.loc[("all", sig, scope, e), "bars_avg"] if ("all", sig, scope, e) in st.index else np.nan
                L.append(f"| {exit_label(e)} | {bars:.1f} | {cells[0]} | {cells[1]} | {ts[0]} | {ts[1]} |")
            L.append("")

    top = boards["up"].head(5)
    if len(top):
        L += [f"## {SCOPES['up']}: lãi ròng mỗi lệnh theo năm (bp), 5 tổ hợp đứng đầu", ""]
        y = by_year[by_year["scope"] == "up"].set_index(["signal", "exit"])
        rows = []
        for _, r in top.iterrows():
            part = y.loc[(r["signal"], r["exit"])].set_index("year")["net_bp"].round(0)
            rows.append(part.rename(f"{labels[r['signal']]} | {exit_label(r['exit'])}"))
        L += [pd.DataFrame(rows).to_markdown(), ""]
    L += ["Bảng đầy đủ: exit_stats.csv (period: all / is = 2020-23 / oos = 2024-26), "
          "exit_stats_by_year.csv, exit_stats_by_symbol.csv.", ""]
    return "\n".join(L)


def cost_bp(cfg) -> float:
    """Phí + trượt giá khứ hồi, tính bằng bp."""
    return (1 - (1 - cfg.costs.slippage) * (1 - cfg.costs.fee_rate)
            / ((1 + cfg.costs.slippage) * (1 + cfg.costs.fee_rate))) * 1e4


def run(cfg, timeframe: str = "1h", which="default", start: str = "2020-01-01", data_dir: Path = ROOT / "data",
        out: Path | None = None, min_trades: int = 100, jobs: int = 1) -> tuple[pd.DataFrame, str]:
    """Chạy nghiên cứu cho một khung, lưu file vào `out`. Trả về (thống kê, báo cáo)."""
    out = out or ROOT / f"research/results_{timeframe}_exit"
    out.mkdir(parents=True, exist_ok=True)
    candles = {s: load(s, data_dir, timeframe) for s in cfg.symbols}
    stats, by_year, by_sym, labels = study(candles, cfg, start, timeframe, which, jobs)
    stats.round(3).to_csv(out / "exit_stats.csv", index=False)
    by_year.round(2).to_csv(out / "exit_stats_by_year.csv", index=False)
    by_sym.round(2).to_csv(out / "exit_stats_by_symbol.csv", index=False)
    span = (pd.Timestamp(start), max(df.index[-1] for df in candles.values()))
    report = build_report(stats, by_year, span, cfg.symbols, cost_bp(cfg), labels, timeframe, min_trades)
    (out / "report.md").write_text(report, encoding="utf-8")
    return stats, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--data", default="data")
    ap.add_argument("--start", default="2020-01-01")
    ap.add_argument("--timeframe", default="1h", help="15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d")
    ap.add_argument("--signals", default="default", help="default | all | tên tín hiệu cách nhau dấu phẩy")
    ap.add_argument("--min-trades", type=int, default=100, help="số lệnh tối thiểu ở 2020-23 để được xếp hạng")
    ap.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1), help="số tiến trình chạy song song")
    ap.add_argument("--out", help="mặc định: research/results_<khung>_exit")
    args = ap.parse_args()

    cfg = load_config(ROOT / args.config)
    out = ROOT / (args.out or f"research/results_{args.timeframe}_exit")
    stats, report = run(cfg, args.timeframe, args.signals, args.start, ROOT / args.data, out, args.min_trades, args.jobs)
    print(report)
    print(f"{int(stats.loc[stats['period'] == 'all', 'trades'].sum()):,} lệnh mô phỏng. Đã lưu vào {out}/")


if __name__ == "__main__":
    main()
