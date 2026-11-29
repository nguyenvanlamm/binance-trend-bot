"""Vốn còn lại bao nhiêu? Chạy tín hiệu như một tài khoản thật: không lãi kép, có phí.

    python research/capital_sim.py                    # khung 1h, 5 tín hiệu bắt hồi, mọi cách bán
    python research/capital_sim.py --slippage 0       # chỉ tính phí sàn, không trượt giá
    python research/capital_sim.py --timeframe 4h --combos z_up2:up:h12,z_dn2:up:prev_high
                                                      # chỉ chạy vài tổ hợp tín hiệu:giai đoạn:cách bán

Luật của tài khoản mô phỏng:
- Vốn ban đầu lấy từ config (initial_capital), chia đều cho số coin. Mỗi lệnh luôn dùng đúng
  phần đó (ví dụ 500 USDT / 5 coin = 100 USDT mỗi lệnh): lãi không tái đầu tư, lỗ không giảm cỡ lệnh.
- Mỗi coin giữ tối đa một lệnh. Tiền mặt không đủ một lệnh thì bỏ qua tín hiệu.
- Mua ở giá mở cửa nến ngay sau tín hiệu; cách bán giống research/exit_study.py.
- Phí tính cả hai chiều, trừ thẳng vào tiền mặt.
"""
import argparse
import heapq
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))
from bot.config import load_config  # noqa: E402
from exit_study import (EPOCH, MAX_HOLD, RULE_MAX_HOLD, RULES, SCOPES, exit_label, exits_for, is_exit,  # noqa: E402
                        prepare)
from signal_study import bar_of, load  # noqa: E402

MAIN_EXITS = ("rsi2_gt70", "prev_high", "h4", "h1")


def run_account(prep: dict, signal: str, scope: str, exit_name: str, capital: float,
                fee: float, slip: float, stake: float | None = None) -> dict:
    """Một tài khoản, một tín hiệu, một cách bán, mọi coin. Trả về kết quả và danh sách lệnh đã đóng.

    `stake` là số tiền cố định của mỗi lệnh; bỏ trống thì chia đều vốn cho số coin.
    """
    stake = stake or capital / len(prep)
    hold = int(exit_name[1:]) if exit_name not in RULES else None
    max_hold = RULE_MAX_HOLD.get(exit_name, MAX_HOLD)
    events = []
    for order, (sym, d) in enumerate(prep.items()):
        for t in np.flatnonzero(d["sig"][signal] & d["scope"][scope]):
            events.append((d["ticks"][t], order, sym, int(t)))
    events.sort()

    cash, busy, open_pos, closed, seq = capital, dict.fromkeys(prep, -1), [], [], 0
    skipped_no_cash = 0
    for tick, _, sym, t in events:
        d = prep[sym]
        O, C, ticks, n = d["O"], d["C"], d["ticks"], len(d["O"])
        if t < busy[sym] or t + 1 >= n:
            continue
        if hold is not None:
            e = last = t + hold                          # bán ở giá đóng cửa nến e
        else:
            e = min(d["nxt"][exit_name][t + 1], t + max_hold)
            last = e + 1                                 # bán ở giá mở cửa nến e+1
        if last >= n or ticks[last] - ticks[t] != last - t:
            continue
        now = tick + 1                                   # thời điểm mở nến t+1
        while open_pos and open_pos[0][0] <= now:        # nhận tiền của các lệnh đã bán xong
            _, _, proceeds, row = heapq.heappop(open_pos)
            cash += proceeds
            closed.append(row)
        if cash < stake - 1e-9:
            skipped_no_cash += 1
            continue
        fill_in = O[t + 1] * (1 + slip)
        qty = stake / (fill_in * (1 + fee))
        fill_out = (C[e] if hold is not None else O[last]) * (1 - slip)
        proceeds = qty * fill_out * (1 - fee)
        fees = qty * fill_in * fee + qty * fill_out * fee
        exit_tick = ticks[e] + 1                         # đóng nến e = mở nến e+1
        cash -= stake
        seq += 1
        heapq.heappush(open_pos, (exit_tick, seq, proceeds,
                                  {"symbol": sym, "exit_tick": exit_tick, "pnl": proceeds - stake, "fees": fees}))
        busy[sym] = e if hold is not None else last
    while open_pos:
        _, _, proceeds, row = heapq.heappop(open_pos)
        cash += proceeds
        closed.append(row)

    tr = pd.DataFrame(closed, columns=["symbol", "exit_tick", "pnl", "fees"]).sort_values("exit_tick")
    equity = capital + tr["pnl"].cumsum()
    return {"signal": signal, "scope": scope, "exit": exit_name, "stake": stake, "trades": len(tr),
            "skipped_no_cash": skipped_no_cash, "win_%": (tr["pnl"] > 0).mean() * 100 if len(tr) else np.nan,
            "final": cash, "pnl": cash - capital, "fees": tr["fees"].sum(),
            "pnl_before_fees": cash - capital + tr["fees"].sum(),
            "lowest": min(capital, equity.min()) if len(tr) else capital,
            "highest": max(capital, equity.max()) if len(tr) else capital,
            "max_drawdown": (equity.cummax().clip(lower=capital) - equity).max() if len(tr) else 0.0,
            "_trades": tr}


def year_end_equity(tr: pd.DataFrame, capital: float, years, timeframe: str = "1h") -> dict:
    when = EPOCH + tr["exit_tick"] * bar_of(timeframe)
    return {y: capital + tr.loc[(when.dt.year <= y).to_numpy(), "pnl"].sum() for y in years}


def buy_and_hold(candles: dict, capital: float, start: str, fee: float, slip: float) -> float:
    """Mốc so sánh: chia đều vốn, mua mỗi coin ở nến đầu tiên có từ `start`, giữ đến hết dữ liệu."""
    total, t0 = 0.0, pd.Timestamp(start, tz="UTC")
    for df in candles.values():
        px = df[df.index >= t0]
        total += capital / len(candles) / (px["open"].iloc[0] * (1 + slip) * (1 + fee)) * px["close"].iloc[-1]
    return total


TABLE_HEAD = ["| Vốn cuối (USDT) | Lãi/lỗ | Số lệnh | Thắng | Phí đã trả | Lãi/lỗ trước phí | Thấp nhất | Cao nhất | Sụt sâu nhất | Bỏ vì hết tiền |",
              "|---|---|---|---|---|---|---|---|---|---|"]


def table_row(x) -> str:
    return (f"| {x['final']:.0f} | {x['pnl']:+.0f} | {int(x['trades'])} | {x['win_%']:.0f}% | {x['fees']:.0f} | "
            f"{x['pnl_before_fees']:+.0f} | {x['lowest']:.0f} | {x['highest']:.0f} | {x['max_drawdown']:.0f} | {int(x['skipped_no_cash'])} |")


def build_report(res, yearly, cfg, labels, capital, stake, fee, slip, hold_value, span, timeframe, combos) -> str:
    L = [f"# Vốn còn lại bao nhiêu? Khung {timeframe}, không lãi kép, có phí", "",
         f"- Dữ liệu: {', '.join(cfg.symbols)} | nến {timeframe} | {span[0]:%Y-%m-%d} đến {span[1]:%Y-%m-%d}",
         f"- Vốn đầu {capital:.0f} USDT, mỗi lệnh cố định {stake:.0f} USDT (không tái đầu tư lãi), mỗi coin tối đa một lệnh.",
         f"- Phí {fee * 100:.2f}%/chiều, trượt giá {slip * 100:.2f}%/chiều. Tiền mặt không đủ một lệnh thì bỏ qua tín hiệu.",
         f"- Mốc so sánh: chia đều vốn mua và giữ {len(cfg.symbols)} coin từ đầu: {hold_value:,.0f} USDT.", ""]
    r = res.set_index(["signal", "scope", "exit"])
    if combos:
        L += ["## Các tổ hợp được chọn", "", "| Tín hiệu | Giai đoạn | Cách bán " + TABLE_HEAD[0], "|---|---|---" + TABLE_HEAD[1]]
        for sig, scope, e in combos:
            L.append(f"| {labels[sig]} | {SCOPES[scope]} | {exit_label(e)} " + table_row(r.loc[(sig, scope, e)]))
        y = yearly.copy()
        y.insert(0, "Tổ hợp", [f"{labels[s]} / {SCOPES[sc]} / {exit_label(e)}" for s, sc, e in zip(y["signal"], y["scope"], y["exit"])])
        y = y.drop(columns=["signal", "scope", "exit"]).set_index("Tổ hợp").round(0).astype(int)
        L += ["", "## Vốn cuối mỗi năm (USDT)", "", y.to_markdown(), ""]
        return "\n".join(L)
    for scope, title in SCOPES.items():
        for e in MAIN_EXITS:
            L += [f"## {title}, bán: {exit_label(e)}", "", "| Tín hiệu " + TABLE_HEAD[0], "|---" + TABLE_HEAD[1]]
            for sig in labels:
                L.append(f"| {labels[sig]} " + table_row(r.loc[(sig, scope, e)]))
            L.append("")
    y = yearly[(yearly["scope"] == "up") & (yearly["exit"] == MAIN_EXITS[0])].set_index("signal").drop(columns=["scope", "exit"])
    y = y.reindex(list(labels)).round(0).astype(int)
    y.index = [labels[i] for i in y.index]
    L += [f"## Vốn cuối mỗi năm (USDT): {SCOPES['up'].lower()}, bán {exit_label(MAIN_EXITS[0])}", "", y.to_markdown(), "",
          "Bảng đầy đủ mọi cách bán: capital_summary.csv, capital_by_year.csv.", ""]
    return "\n".join(L)


def parse_combos(text: str) -> list[tuple[str, str, str]]:
    combos = []
    for part in text.split(","):
        sig, scope, exit_name = (x.strip() for x in part.split(":"))
        if scope not in SCOPES or not is_exit(exit_name):
            raise SystemExit(f"Tổ hợp không hợp lệ: {part} (giai đoạn: {', '.join(SCOPES)}; "
                             f"cách bán: h<số nến> hoặc {', '.join(RULES)})")
        combos.append((sig, scope, exit_name))
    return combos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--data", default="data")
    ap.add_argument("--start", default="2020-01-01")
    ap.add_argument("--timeframe", default="1h", help="15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d")
    ap.add_argument("--combos", help="tín_hiệu:giai_đoạn:cách_bán, cách nhau dấu phẩy; bỏ trống = 5 tín hiệu bắt hồi, mọi cách bán")
    ap.add_argument("--capital", type=float, help="mặc định: initial_capital trong config")
    ap.add_argument("--stake", type=float, help="tiền mỗi lệnh; mặc định: vốn chia đều cho số coin")
    ap.add_argument("--fee", type=float, help="phí mỗi chiều, ví dụ 0.001")
    ap.add_argument("--slippage", type=float, help="trượt giá mỗi chiều, ví dụ 0.0005")
    ap.add_argument("--out", help="mặc định: research/results_<khung>_capital")
    args = ap.parse_args()

    cfg, tf = load_config(ROOT / args.config), args.timeframe
    capital = args.capital or cfg.initial_capital
    stake = args.stake or capital / len(cfg.symbols)
    fee = cfg.costs.fee_rate if args.fee is None else args.fee
    slip = cfg.costs.slippage if args.slippage is None else args.slippage
    out = ROOT / (args.out or f"research/results_{tf}_capital")
    out.mkdir(parents=True, exist_ok=True)
    candles = {s: load(s, ROOT / args.data, tf) for s in cfg.symbols}
    combos = parse_combos(args.combos) if args.combos else None
    prep, labels = prepare(candles, args.start, tf, list(dict.fromkeys(c[0] for c in combos)) if combos else "default")
    todo = combos or [(sig, scope, e) for sig in labels for scope in SCOPES for e in exits_for(tf)]
    last = max(df.index[-1] for df in candles.values())
    years = range(pd.Timestamp(args.start).year, last.year + 1)

    rows, yearly = [], []
    for sig, scope, e in todo:
        r = run_account(prep, sig, scope, e, capital, fee, slip, stake)
        yearly.append({"signal": sig, "scope": scope, "exit": e, **year_end_equity(r.pop("_trades"), capital, years, tf)})
        rows.append(r)
    res, yearly = pd.DataFrame(rows), pd.DataFrame(yearly)
    res.round(2).to_csv(out / "capital_summary.csv", index=False)
    yearly.round(2).to_csv(out / "capital_by_year.csv", index=False)
    hold_value = buy_and_hold(candles, capital, args.start, fee, slip)
    report = build_report(res, yearly, cfg, labels, capital, stake, fee, slip, hold_value,
                          (pd.Timestamp(args.start), last), tf, combos)
    (out / "report.md").write_text(report, encoding="utf-8")
    print(report)
    print(f"Đã lưu vào {out}/")


if __name__ == "__main__":
    main()
