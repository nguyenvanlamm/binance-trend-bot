"""So các khung nến: khung nào có tín hiệu vào + cách bán tốt nhất?

    python research/download_candles.py --interval 15m     # cần cho khung 15m và 30m
    python research/timeframe_scan.py                      # 15m 30m 1h 2h 4h 6h 8h 12h 1d
    python research/timeframe_scan.py --reuse              # dùng lại exit_stats.csv đã có của từng khung
    python research/timeframe_scan.py --timeframes 2h,4h,6h

Cách so (giống nhau cho mọi khung):
- Mỗi khung chạy research/exit_study.py với mọi tín hiệu, mọi cách bán, 4 giai đoạn thị trường.
- CHỌN tổ hợp chỉ bằng dữ liệu 2020-23 (t-stat lãi ròng cao nhất, đủ số lệnh tối thiểu),
  rồi mới xem tổ hợp đó làm ăn ra sao ở 2024-26. Bảng nào chọn khác đi đều ghi rõ.
- Mỗi tổ hợp được chọn chạy thêm tài khoản mô phỏng của research/capital_sim.py
  (vốn trong config, mỗi lệnh một phần cố định, không lãi kép, có phí và trượt giá).
"""
import argparse
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
import exit_study as ex  # noqa: E402
from bot.config import load_config  # noqa: E402
from capital_sim import buy_and_hold, run_account, year_end_equity  # noqa: E402
from signal_study import SPLIT, bar_of, load  # noqa: E402

TIMEFRAMES = ("15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d")
SPLIT_YEAR = pd.Timestamp(SPLIT).year                 # năm đầu của giai đoạn kiểm tra lại
# cùng một ý tưởng đem thử ở mọi khung; cách bán ghi theo thời gian thì đổi ra số nến của từng khung
IDEAS = {
    "Nến tăng mạnh (> +2σ), bán sau 2 ngày": ("z_up2", "up", "2D"),
    "Nến tăng mạnh (> +2σ), bán khi đóng dưới đáy 10 nến": ("z_up2", "up", "below_ll10"),
    "Phá đỉnh 20 nến, bán sau 3 ngày": ("brk20", "up", "3D"),
    "Nến giảm mạnh (< -2σ), bán khi đóng trên đỉnh nến trước": ("z_dn2", "up", "prev_high"),
}
# một tín hiệu đem thử ở mọi khung x mọi thời gian giữ: xem lợi thế có đổi đều theo khung không
GRID = ("z_up2", "up")
GRID_HOLDS = ("12h", "1D", "2D", "4D", "7D", "14D")


def idea_exit(exit_name: str, timeframe: str) -> str | None:
    """'2D' -> 'h12' ở khung 4h; tên điều kiện bán giữ nguyên. Không chia hết thì trả về None."""
    if exit_name in ex.RULES:
        return exit_name
    span, bar = pd.Timedelta(exit_name), bar_of(timeframe)
    return f"h{int(span / bar)}" if span >= bar and span % bar == pd.Timedelta(0) else None


def hold_text(bars: float, timeframe: str) -> str:
    hours = bars * bar_of(timeframe) / pd.Timedelta(hours=1)
    return f"{hours:.0f} giờ" if hours < 48 else f"{hours / 24:.1f} ngày"


def span_text(span: str) -> str:
    hours = pd.Timedelta(span) / pd.Timedelta(hours=1)
    return f"{hours:.0f} giờ" if hours < 24 else f"{hours / 24:.0f} ngày"


def exit_text(name: str, timeframe: str) -> str:
    if name in ex.RULES:
        return ex.RULES[name]
    return f"Sau {name[1:]} nến ({hold_text(int(name[1:]), timeframe)})"


def champions(stats: pd.DataFrame, min_trades: int) -> pd.DataFrame:
    """Mỗi (tín hiệu, giai đoạn): cách bán có t-stat 2020-23 cao nhất, kèm kết quả 2024-26 của đúng cách đó."""
    boards = [ex.leaderboard(stats, scope, min_trades, top=10_000) for scope in ex.SCOPES]
    out = pd.concat([b for b in boards if len(b)], ignore_index=True)
    return out.sort_values("t_net", ascending=False, ignore_index=True)


def accounts(cfg, candles: dict, start: str, timeframe: str, combos: list) -> pd.DataFrame:
    """Chạy tài khoản mô phỏng cho các tổ hợp (tín hiệu, giai đoạn, cách bán) của một khung."""
    prep, _ = ex.prepare(candles, start, timeframe, list(dict.fromkeys(c[0] for c in combos)))
    last = max(df.index[-1] for df in candles.values())
    years = range(pd.Timestamp(start).year, last.year + 1)
    rows = []
    for sig, scope, exit_name in combos:
        r = run_account(prep, sig, scope, exit_name, cfg.initial_capital, cfg.costs.fee_rate, cfg.costs.slippage)
        by_year = year_end_equity(r.pop("_trades"), cfg.initial_capital, years, timeframe)
        rows.append({"timeframe": timeframe, **r, "equity_is": by_year[SPLIT_YEAR - 1],
                     "gain_oos": r["final"] - by_year[SPLIT_YEAR - 1],
                     **{f"y{y}": v for y, v in by_year.items()}})
    return pd.DataFrame(rows)


def cell(net_bp, win, trades) -> str:
    return "-" if pd.isna(trades) else f"{net_bp / 100:+.2f}% / {win:.0f}% / {int(trades)}"


def num(x, fmt="{:+.1f}") -> str:
    return "-" if pd.isna(x) else fmt.format(x)


def build_report(cfg, champs: pd.DataFrame, acc: pd.DataFrame, stats: dict, min_trades: int, top: int,
                 hold_value: float, cost: float) -> str:
    labels = {tf: dict(zip(s["signal"], s["label"])) for tf, s in stats.items()}
    a = acc.set_index(["timeframe", "signal", "scope", "exit"])
    period = f"{SPLIT_YEAR}-{str(max(int(c[1:]) for c in acc.columns if c[:1] == 'y' and c[1:].isdigit()))[2:]}"
    L = ["# So các khung nến: tín hiệu vào + cách bán nào tốt nhất?", "",
         f"- Dữ liệu: {', '.join(cfg.symbols)} | khung {', '.join(stats)} | từ 2020 đến nay.",
         f"- Lãi ròng đã trừ phí + trượt giá khứ hồi {cost:.0f} bp. Mỗi ô lãi: lãi ròng mỗi lệnh / tỷ lệ thắng / số lệnh.",
         f"- Tổ hợp được CHỌN chỉ bằng 2020-{str(SPLIT_YEAR - 1)[2:]} (t-stat lãi ròng cao nhất, ít nhất {min_trades} lệnh); "
         f"cột {period} là kết quả sau đó của đúng tổ hợp ấy.",
         f"- Vốn: tài khoản {cfg.initial_capital:.0f} USDT, mỗi lệnh {cfg.initial_capital / len(cfg.symbols):.0f} USDT, "
         f"không lãi kép. Mốc so sánh mua và giữ {len(cfg.symbols)} coin từ 2020: {hold_value:,.0f} USDT.", ""]

    def row(tf, r, with_tf=True):
        k = a.loc[(tf, r["signal"], r["scope"], r["exit"])]
        head = f"| {tf} " if with_tf else ""
        return (f"{head}| {labels[tf][r['signal']]} | {ex.SCOPES[r['scope']]} | {exit_text(r['exit'], tf)} | "
                f"{hold_text(r['bars_avg'], tf)} | {cell(r['net_bp'], r['win_%'], r['trades'])} | {r['t_net']:+.1f} | "
                f"{cell(r['oos_net_bp'], r['oos_win_%'], r['oos_trades'])} | {num(r['oos_t_net'])} | "
                f"{k['equity_is']:.0f} | {k['final']:.0f} | {k['max_drawdown']:.0f} |")

    head = (f"| Tín hiệu | Giai đoạn | Cách bán | Giữ TB | 2020-{str(SPLIT_YEAR - 1)[2:]} | t | {period} | t | "
            f"Vốn cuối {SPLIT_YEAR - 1} | Vốn hiện tại | Sụt sâu nhất |")
    sep = "|---|---|---|---|---|---|---|---|---|---|---|"

    L += ["## Tổ hợp đứng đầu của từng khung", "", "| Khung " + head, "|---" + sep]
    for tf in stats:
        c = champs[champs["timeframe"] == tf]
        if len(c):
            L.append(row(tf, c.iloc[0]))
    L.append("")

    L += [f"## Mỗi khung: {top} tổ hợp đứng đầu giữ được bao nhiêu ở {period}", "",
          f"| Khung | Số tổ hợp đủ lệnh | Lãi/lệnh TB 2020-{str(SPLIT_YEAR - 1)[2:]} | Lãi/lệnh TB {period} | "
          f"Còn lãi ở {period} | Tổng lãi {period} của cả {top} (USDT, mỗi lệnh "
          f"{cfg.initial_capital / len(cfg.symbols):.0f}) |", "|---|---|---|---|---|---|"]
    for tf in stats:
        c = champs[champs["timeframe"] == tf]
        t = c.head(top)
        if len(t) == 0:
            L.append(f"| {tf} | 0 | - | - | - | - |")
            continue
        gains = [a.loc[(tf, r["signal"], r["scope"], r["exit"]), "gain_oos"] for _, r in t.iterrows()]
        L.append(f"| {tf} | {len(c)} | {t['net_bp'].mean() / 100:+.2f}% | {t['oos_net_bp'].mean() / 100:+.2f}% | "
                 f"{int((t['oos_net_bp'] > 0).sum())}/{len(t)} | {np.sum(gains):+.0f} |")
    L.append("")

    L += ["## Cùng một ý tưởng ở mọi khung (chỉ vào khi xu hướng tăng)", "",
          "Các tổ hợp này đặt sẵn, không chọn theo kết quả. Cột 'hơn mua nến bất kỳ': lãi gộp của lệnh theo tín hiệu "
          "trừ lãi gộp khi mua ở một nến bất kỳ của xu hướng tăng rồi giữ cùng số nến.", ""]
    for title, (sig, scope, exit_name) in IDEAS.items():
        L += [f"**{title}**", "",
              f"| Khung | Giữ TB | 2020-{str(SPLIT_YEAR - 1)[2:]} | t | {period} | t | Hơn mua nến bất kỳ "
              f"(2020-{str(SPLIT_YEAR - 1)[2:]} / {period}) | Vốn cuối {SPLIT_YEAR - 1} | Vốn hiện tại | Sụt sâu nhất |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for tf, s in stats.items():
            e = idea_exit(exit_name, tf)
            st = s[(s["signal"] == sig) & (s["scope"] == scope) & (s["exit"] == e)].set_index("period")
            if e is None or "is" not in st.index or (tf, sig, scope, e) not in a.index:
                continue
            i, o, k = st.loc["is"], st.loc["oos"] if "oos" in st.index else None, a.loc[(tf, sig, scope, e)]
            excess = "-" if pd.isna(i["excess_bp"]) else f"{i['excess_bp'] / 100:+.2f}% / {o['excess_bp'] / 100:+.2f}%"
            L.append(f"| {tf} | {hold_text(i['bars_avg'], tf)} | {cell(i['net_bp'], i['win_%'], i['trades'])} | {i['t_net']:+.1f} | "
                     f"{cell(o['net_bp'], o['win_%'], o['trades'])} | {num(o['t_net'])} | {excess} | "
                     f"{k['equity_is']:.0f} | {k['final']:.0f} | {k['max_drawdown']:.0f} |")
        L.append("")

    sig, scope = GRID
    name = next(lab[sig] for lab in labels.values() if sig in lab)
    L += [f"## {name} trong {ex.SCOPES[scope].lower()}: mọi khung x mọi thời gian giữ", "",
          f"Lãi ròng mỗi lệnh 2020-{str(SPLIT_YEAR - 1)[2:]} / {period}; trong ngoặc là phần hơn so với mua nến bất kỳ "
          "của cùng giai đoạn rồi giữ cùng thời gian.", "",
          "| Khung | " + " | ".join(span_text(h) for h in GRID_HOLDS) + " |", "|---|" + "---|" * len(GRID_HOLDS)]
    money = ["| Khung | " + " | ".join(span_text(h) for h in GRID_HOLDS) + f" | {ex.RULES['below_ll10']} |",
             "|---|" + "---|" * (len(GRID_HOLDS) + 1)]
    for tf, s in stats.items():
        st = s[(s["signal"] == sig) & (s["scope"] == scope)].set_index(["period", "exit"])
        edge, cash = [], []
        for e in [idea_exit(h, tf) for h in GRID_HOLDS] + ["below_ll10"]:
            if e is None or ("is", e) not in st.index or ("oos", e) not in st.index:
                edge.append("-")
                cash.append("-")
                continue
            i, o, k = st.loc[("is", e)], st.loc[("oos", e)], a.loc[(tf, sig, scope, e)]
            edge.append(f"{i['net_bp'] / 100:+.2f}% / {o['net_bp'] / 100:+.2f}% "
                        f"({i['excess_bp'] / 100:+.2f} / {o['excess_bp'] / 100:+.2f})")
            cash.append(f"{k['equity_is']:.0f} → {k['final']:.0f} ({k['max_drawdown']:.0f})")
        L.append(f"| {tf} | " + " | ".join(edge[:-1]) + " |")
        money.append(f"| {tf} | " + " | ".join(cash) + " |")
    L += ["", f"Cùng các ô đó tính ra tiền: vốn cuối {SPLIT_YEAR - 1} → vốn hiện tại (sụt sâu nhất), USDT.", "", *money, ""]

    L += [f"## {top} tổ hợp đứng đầu của mỗi khung", ""]
    for tf in stats:
        c = champs[champs["timeframe"] == tf].head(top)
        L += [f"**Khung {tf}**", "", head, sep[4:]] + [row(tf, r, with_tf=False) for _, r in c.iterrows()] + [""]
    L += ["File: timeframe_champions.csv (mọi tổ hợp đủ lệnh, đã ghép kết quả sau mốc), timeframe_accounts.csv "
          "(tài khoản mô phỏng, vốn cuối từng năm).", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--data", default="data")
    ap.add_argument("--start", default="2020-01-01")
    ap.add_argument("--timeframes", default=",".join(TIMEFRAMES))
    ap.add_argument("--min-trades", type=int, default=100, help="số lệnh tối thiểu ở 2020-23 để được xếp hạng")
    ap.add_argument("--top", type=int, default=10, help="số tổ hợp đứng đầu của mỗi khung được chạy tài khoản")
    ap.add_argument("--reuse", action="store_true", help="dùng lại research/results_<khung>_exit/exit_stats.csv nếu có")
    ap.add_argument("--jobs", type=int, default=min(16, os.cpu_count() or 1))
    ap.add_argument("--out", default="research/results_timeframes")
    args = ap.parse_args()

    cfg, data_dir, out = load_config(ROOT / args.config), ROOT / args.data, ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    stats, champs, acc, hold_value = {}, [], [], None
    for tf in [x.strip() for x in args.timeframes.split(",") if x.strip()]:
        path = ROOT / f"research/results_{tf}_exit/exit_stats.csv"
        if args.reuse and path.exists():
            stats[tf] = pd.read_csv(path)
        else:
            stats[tf], _ = ex.run(cfg, tf, "all", args.start, data_dir, min_trades=args.min_trades, jobs=args.jobs)
        c = champions(stats[tf], args.min_trades)
        c.insert(0, "timeframe", tf)
        champs.append(c)

        combos = [(r["signal"], r["scope"], r["exit"]) for _, r in c.head(args.top).iterrows()]
        for sig, scope, exit_name in IDEAS.values():
            e = idea_exit(exit_name, tf)
            if e and sig in set(stats[tf]["signal"]):
                combos.append((sig, scope, e))
        combos += [(*GRID, e) for e in [idea_exit(h, tf) for h in GRID_HOLDS] + ["below_ll10"] if e]
        candles = {s: load(s, data_dir, tf) for s in cfg.symbols}
        acc.append(accounts(cfg, candles, args.start, tf, list(dict.fromkeys(combos))))
        if tf == "1h" or hold_value is None:
            hold_value = buy_and_hold(candles, cfg.initial_capital, args.start, cfg.costs.fee_rate, cfg.costs.slippage)
        print(f"{tf}: {len(stats[tf]) // 3:,} tổ hợp, {len(c)} đủ lệnh để xếp hạng", flush=True)

    champs, acc = pd.concat(champs, ignore_index=True), pd.concat(acc, ignore_index=True)
    champs.round(3).to_csv(out / "timeframe_champions.csv", index=False)
    acc.round(2).to_csv(out / "timeframe_accounts.csv", index=False)
    report = build_report(cfg, champs, acc, stats, args.min_trades, args.top, hold_value, ex.cost_bp(cfg))
    (out / "report.md").write_text(report, encoding="utf-8")
    print(report)
    print(f"Đã lưu vào {out}/")


if __name__ == "__main__":
    main()
