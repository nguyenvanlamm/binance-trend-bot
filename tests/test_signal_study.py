"""Kiểm tra nghiên cứu tín hiệu 1h: không nhìn trước tương lai, lợi nhuận nến sau tính đúng."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "research"))

import signal_study as study  # noqa: E402


def fake_candles(n=4000, seed=1):
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(0.0001, 0.008, n)))
    open_ = np.concatenate([[100.0], close[:-1]])
    spread = np.abs(rng.normal(0, 0.004, n))
    volume = rng.lognormal(3, 0.6, n)
    idx = pd.date_range("2021-01-01", periods=n, freq="1h", tz="UTC")
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * (1 + spread),
                         "low": np.minimum(open_, close) * (1 - spread), "close": close,
                         "volume": volume, "taker_buy_volume": volume * rng.uniform(0.3, 0.7, n)}, index=idx)


def test_signals_and_regime_do_not_look_ahead():
    """Tín hiệu và giai đoạn tại nến k phải giống hệt dù có hay không có dữ liệu sau k."""
    df, btc = fake_candles(n=9000, seed=1), fake_candles(n=9000, seed=2)
    cut = df.index[7000]
    full, _ = study.build_signals(df, btc)
    part, _ = study.build_signals(df[:cut], btc[:cut])
    assert full.to_numpy().any()
    assert (full[:cut].to_numpy() == part.to_numpy()).all()
    for regime in (study.regime_adx, study.regime_ret30):
        a = pd.Series(regime(df), index=df.index)[:cut].fillna("-")
        b = pd.Series(regime(df[:cut]), index=df[:cut].index).fillna("-")
        assert (a == b).all()
        assert len(set(a) - {"-"}) >= 2          # dữ liệu giả phải có nhiều hơn một giai đoạn


def test_forward_return_is_next_candle_and_skips_gaps():
    df = fake_candles(n=3500).drop(pd.Timestamp("2021-05-01 10:00", tz="UTC"))   # một nến bị thiếu
    fr, _ = study.build_frame("X", df, None, "2021-01-01")
    fr = fr.set_index("timestamp")
    t = fr.index[100]
    nxt = df.loc[t + pd.Timedelta(hours=1)]
    assert np.isclose(fr.loc[t, "fwd1"], nxt["close"] / nxt["open"] - 1)
    assert pd.Timestamp("2021-05-01 09:00", tz="UTC") not in fr.index            # nến ngay trước chỗ thiếu bị loại
    assert np.isnan(fr.loc[pd.Timestamp("2021-05-01 08:00", tz="UTC"), "fwd4"])


def test_cluster_t_counts_same_timestamp_once():
    """5 coin cùng một thời điểm, cùng một kết quả thì không được tính như 5 mẫu độc lập."""
    rng = np.random.default_rng(0)
    x = rng.normal(0.5, 1, 400)
    single = study.cluster_t(x, np.arange(400))
    repeated = study.cluster_t(np.repeat(x, 5), np.repeat(np.arange(400), 5))
    assert np.isclose(single, repeated)


def test_exit_simulation_prices_costs_and_no_overlap():
    """Bộ mô phỏng bán: giá vào/ra đúng nến, trừ đủ phí, không chồng lệnh, bỏ chỗ thiếu nến."""
    import exit_study as ex

    O = np.array([10.0, 10, 11, 12, 13, 14, 15, 16, 17, 18])
    C = O + 0.5
    L = O - 1.0
    hours = np.arange(10)
    cost = 0.99

    # giữ 2 nến: tín hiệu ở nến 1 thì mua ở open[2], bán ở close[3]; tín hiệu ở nến 2 bị bỏ vì đang giữ
    t, e, gross, net, mae = ex.simulate(np.array([1, 2, 3]), O, C, L, hours, cost, hold=2)
    assert list(zip(t, e)) == [(1, 3), (3, 5)]
    assert np.isclose(gross[0], C[3] / O[2] - 1)
    assert np.isclose(net[0], C[3] / O[2] * cost - 1)
    assert np.isclose(mae[0], L[2:4].min() / O[2] - 1)
    assert np.isclose(mae[1], L[4:6].min() / O[4] - 1)

    # bán theo điều kiện: điều kiện đúng ở nến 4 thì bán ở open[5]
    nxt = ex.next_true(np.array([0, 0, 0, 0, 1, 0, 0, 0, 0, 0], dtype=bool))
    t, e, gross, _, mae = ex.simulate(np.array([1]), O, C, L, hours, cost, nxt=nxt)
    assert (t[0], e[0]) == (1, 4) and np.isclose(gross[0], O[5] / O[2] - 1)
    assert np.isclose(mae[0], L[2:5].min() / O[2] - 1)

    # quá max_hold mà chưa có điều kiện thì bán
    never = ex.next_true(np.zeros(10, dtype=bool))
    t, e, *_ = ex.simulate(np.array([1]), O, C, L, hours, cost, nxt=never, max_hold=3)
    assert (t[0], e[0]) == (1, 4)

    # lệnh bán ở nến cuối cùng của dữ liệu vẫn được tính, đáy lấy tới hết nến đó
    t, e, _, _, mae = ex.simulate(np.array([7]), O, C, L, hours, cost, hold=2)
    assert (t[0], e[0]) == (7, 9) and np.isclose(mae[0], L[8:10].min() / O[8] - 1)

    # sàn thiếu nến trong lúc giữ thì không vào lệnh
    gap = hours.copy()
    gap[3:] += 1
    assert len(ex.simulate(np.array([1]), O, C, L, gap, cost, hold=2)[0]) == 0


def test_capital_account_matches_trade_list_and_never_compounds():
    """Tài khoản mô phỏng: lãi/lỗ bằng đúng tổng các lệnh x cỡ lệnh cố định; hết tiền thì ngừng vào lệnh."""
    import capital_sim as cap
    import exit_study as ex

    candles = {"AUSDT": fake_candles(n=9000, seed=3), "BUSDT": fake_candles(n=9000, seed=4)}
    prep, _ = cap.prepare(candles, "2021-03-01")
    for sym, d in prep.items():                      # tín hiệu xuất hiện đủ dày để có nhiều lệnh
        c, o = candles[sym]["close"], candles[sym]["open"]
        d["sig"]["red3_proxy"] = ((c < o).astype(int).rolling(3).sum() == 3).to_numpy()
    fee, slip, capital = 0.001, 0.0005, 1000.0
    cost = (1 - slip) * (1 - fee) / ((1 + slip) * (1 + fee))
    for exit_name, kw in (("h4", {"hold": 4}), ("rsi2_gt70", {})):
        acc = cap.run_account(prep, "red3_proxy", "all", exit_name, capital, fee, slip, stake=10.0)
        expected, n = 0.0, 0
        for d in prep.values():
            pos = np.flatnonzero(d["sig"]["red3_proxy"] & d["scope"]["all"])
            net = ex.simulate(pos, d["O"], d["C"], d["O"], d["ticks"], cost,
                              **(kw or {"nxt": d["nxt"][exit_name]}))[3]
            expected += net.sum() * 10.0
            n += len(net)
        assert acc["trades"] == n > 50 and acc["skipped_no_cash"] == 0
        assert np.isclose(acc["pnl"], expected)                       # mỗi lệnh luôn đúng 10, không lãi kép
        assert acc["fees"] > 0 and np.isclose(acc["pnl_before_fees"] - acc["pnl"], acc["fees"])

    # phí cực lớn, mỗi lệnh nửa vốn: tài khoản cạn tới khi không đủ một lệnh thì ngừng, không bao giờ âm
    broke = cap.run_account(prep, "red3_proxy", "all", "h1", capital, 0.05, 0.0)
    assert 0 <= broke["final"] < capital / 2 and broke["skipped_no_cash"] > 0


def test_resampled_4h_candles_match_their_hours_and_drop_unfinished_bar():
    """Nến 4h gộp từ 1h: OHLCV đúng với 4 nến con, mốc 00:00 UTC, nến cuối chưa đủ giờ thì bỏ."""
    df = fake_candles(n=4000 + 2)                         # dư 2 giờ: nến 4h cuối chưa đóng
    h4 = study.resample_candles(df, "4h")
    assert (h4.index.hour % 4 == 0).all() and len(h4) == 1000
    part = df.iloc[8:12]
    bar = h4.iloc[2]
    assert bar["open"] == part["open"].iloc[0] and bar["close"] == part["close"].iloc[-1]
    assert bar["high"] == part["high"].max() and bar["low"] == part["low"].min()
    assert np.isclose(bar["volume"], part["volume"].sum())
    assert study.resample_candles(df, "1h") is df


def test_4h_signals_do_not_look_ahead_and_account_matches_trades():
    import capital_sim as cap
    import exit_study as ex

    h1 = {"AUSDT": fake_candles(n=24000, seed=5), "BUSDT": fake_candles(n=24000, seed=6)}
    candles = {k: study.resample_candles(v, "4h") for k, v in h1.items()}
    df = candles["AUSDT"]
    cut = df.index[4500]
    full, _ = study.build_signals(df, candles["BUSDT"], "4h")
    part, _ = study.build_signals(df[:cut], candles["BUSDT"][:cut], "4h")
    assert (full[:cut].to_numpy() == part.to_numpy()).all()
    assert "hour_04" in full and "hour_05" not in full       # nến 4h chỉ mở lúc 0, 4, 8... giờ UTC

    prep, labels = cap.prepare(candles, "2021-03-01", "4h", ["z_up2"])
    acc = cap.run_account(prep, "z_up2", "all", "h12", 1000.0, 0.001, 0.0005, stake=10.0)
    cost = (1 - 0.0005) * (1 - 0.001) / ((1 + 0.0005) * (1 + 0.001))
    expected = sum(ex.simulate(np.flatnonzero(d["sig"]["z_up2"] & d["scope"]["all"]),
                               d["O"], d["C"], d["O"], d["ticks"], cost, hold=12)[3].sum()
                   for d in prep.values()) * 10.0
    assert acc["trades"] > 20 and np.isclose(acc["pnl"], expected)


def slow_simulate(sig_pos, O, C, L, ticks, cost_mult, hold=None, nxt=None, max_hold=72):
    """Bản viết thẳng từng lệnh một, dùng để đối chiếu với bản nhanh trong exit_study."""
    n, busy, out = len(O), -1, []
    for t in sig_pos:
        if t < busy or t + 1 >= n:
            continue
        if hold is not None:
            e = last = t + hold
        else:
            e = min(nxt[t + 1], t + max_hold)
            last = e + 1
        if last >= n or ticks[last] - ticks[t] != last - t:
            continue
        gross = (C[e] if hold is not None else O[last]) / O[t + 1]
        out.append((t, e, gross - 1, gross * cost_mult - 1, L[t + 1:e + 1].min() / O[t + 1] - 1))
        busy = last
    return out


def test_fast_simulation_equals_trade_by_trade_loop():
    """Bộ mô phỏng nhanh cho đúng từng lệnh như vòng lặp viết thẳng, kể cả khi sàn thiếu nến."""
    import exit_study as ex

    rng = np.random.default_rng(7)
    df = fake_candles(n=3000, seed=8)
    O, C, L = (df[k].to_numpy() for k in ("open", "close", "low"))
    ticks = np.arange(3000) + np.cumsum(rng.random(3000) < 0.004)          # vài chỗ thiếu nến
    for density in (0.02, 0.3, 0.9):
        pos = np.flatnonzero(rng.random(3000) < density)
        nxt = ex.next_true(rng.random(3000) < 0.15)
        for kw in ({"hold": 1}, {"hold": 7}, {"hold": 400}, {"nxt": nxt}, {"nxt": nxt, "max_hold": 3}):
            want = slow_simulate(pos, O, C, L, ticks, 0.997, **kw)
            got = ex.simulate(pos, O, C, L, ticks, 0.997, **kw)
            assert len(got[0]) == len(want) > 0
            assert np.allclose(np.column_stack(got), np.array(want), rtol=1e-12, atol=0)


def test_30m_candles_from_15m_and_hold_lengths_per_timeframe():
    """Khung dưới 1h gộp từ nến 15m; mỗi khung có thêm các mốc giữ 1-28 ngày đổi ra số nến."""
    import exit_study as ex
    import timeframe_scan as scan

    m15 = fake_candles(n=4001).set_axis(pd.date_range("2021-01-01", periods=4001, freq="15min", tz="UTC"))
    m30 = study.resample_candles(m15, "30min", "15min")
    assert len(m30) == 2000 and m30["close"].iloc[5] == m15["close"].iloc[11]      # nến 30m cuối chưa đóng: bỏ
    assert np.isclose(m30["volume"].iloc[5], m15["volume"].iloc[10:12].sum())
    assert study.base_interval("30m") == "15m" and study.base_interval("1d") == "1h"
    try:
        study.resample_candles(m15, "20min", "15min")
        raise AssertionError("20m không gộp được từ 15m")
    except ValueError:
        pass

    assert set(ex.HOLDS) <= set(ex.holds_for("4h")) and {42, 84} <= set(ex.holds_for("4h"))
    assert {7, 14, 28} <= set(ex.holds_for("1d")) and 2688 in ex.holds_for("15m")
    for tf in scan.TIMEFRAMES:                       # mọi ý tưởng đặt sẵn đều có cách bán tương ứng ở mọi khung
        for _, _, exit_name in scan.IDEAS.values():
            assert scan.idea_exit(exit_name, tf) in ex.exits_for(tf)
    assert scan.idea_exit("2D", "4h") == "h12" and scan.idea_exit("2D", "1d") == "h2"


def test_exit_study_stats_match_the_trades_and_parallel_run():
    """Bảng thống kê của exit_study bằng đúng các lệnh mô phỏng; chạy song song cho cùng kết quả."""
    from types import SimpleNamespace

    import exit_study as ex

    cfg = SimpleNamespace(costs=SimpleNamespace(fee_rate=0.001, slippage=0.0005))
    cost = (1 - 0.0005) * (1 - 0.001) / ((1 + 0.0005) * (1 + 0.001))
    candles = {"AUSDT": fake_candles(n=9000, seed=3), "BUSDT": fake_candles(n=9000, seed=4)}
    stats, by_year, by_sym, labels = ex.study(candles, cfg, "2021-03-01", "1h", "red3,z_dn2")
    again = ex.study(candles, cfg, "2021-03-01", "1h", "red3,z_dn2", jobs=2)[0]
    pd.testing.assert_frame_equal(stats, again)
    assert set(labels) == {"red3", "z_dn2"} and set(stats["exit"]) == set(ex.exits_for("1h"))

    prep, _ = ex.prepare(candles, "2021-03-01", "1h", "red3")
    for exit_name, kw in (("h4", {"hold": 4}), ("prev_high", {})):
        net = np.concatenate([ex.simulate(np.flatnonzero(d["sig"]["red3"] & d["scope"]["all"]), d["O"], d["C"], d["L"],
                                          d["ticks"], cost, **(kw or {"nxt": d["nxt"][exit_name]}))[3]
                              for d in prep.values()])
        row = stats[(stats["period"] == "all") & (stats["signal"] == "red3") & (stats["scope"] == "all")
                    & (stats["exit"] == exit_name)].iloc[0]
        assert row["trades"] == len(net) > 100 and np.isclose(row["net_bp"], net.mean() * 1e4)
        assert np.isclose(row["sum_net_%"], net.sum() * 100)
        year_rows = by_year[(by_year["signal"] == "red3") & (by_year["scope"] == "all") & (by_year["exit"] == exit_name)]
        assert year_rows["trades"].sum() == len(net) and np.isclose(year_rows["sum_net_pct"].sum(), net.sum() * 100)
    # giữ đúng 4 nến thì "mua nến bất kỳ" cũng giữ 4 nến: phần hơn = lãi gộp trừ mức nền
    h4 = stats[(stats["period"] == "all") & (stats["signal"] == "red3") & (stats["scope"] == "all") & (stats["exit"] == "h4")].iloc[0]
    assert np.isclose(h4["excess_bp"], h4["gross_bp"] - h4["base_gross_bp"])
