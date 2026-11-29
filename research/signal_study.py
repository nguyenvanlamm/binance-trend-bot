"""Nghiên cứu tín hiệu: dấu hiệu nào ở nến VỪA ĐÓNG dự báo nến KẾ TIẾP tăng?

    python research/download_candles.py               # tải dữ liệu 1h trước
    python research/signal_study.py                   # khung 1h, kết quả trong research/results_1h/
    python research/signal_study.py --timeframe 4h    # khung 4h (gộp từ nến 1h), research/results_4h/
    python research/signal_study.py --timeframe 15m   # khung dưới 1h: cần download_candles.py --interval 15m

Cách đo (không nhìn trước tương lai):
- Mọi tín hiệu tính trên nến đã đóng (nến t). Vào lệnh ở giá mở cửa nến t+1,
  thoát ở giá đóng cửa nến t+1. "Nến sau tăng" = close[t+1] > open[t+1].
- Giai đoạn thị trường (tăng / giảm / sideway) tính trên nến NGÀY đã kết thúc,
  áp cho các nến của ngày hôm sau.
- Độ dài chỉ báo tính theo số nến của khung đang xét (RSI 14 nến, EMA 200 nến...), như trên biểu đồ.
- Mỗi tín hiệu được so với mức nền của chính giai đoạn đó (mọi nến trong giai đoạn).
- t-stat gom cụm theo thời điểm, vì 5 coin chạy cùng chiều nên không độc lập.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from bot.config import load_config  # noqa: E402
from bot.indicators import atr, ema  # noqa: E402

HOUR = pd.Timedelta(hours=1)
HORIZONS = (1, 4, 12, 24)
REGIMES = {"up": "Xu hướng tăng", "down": "Xu hướng giảm", "side": "Sideway"}
SPLIT = "2024-01-01"            # trước mốc này: tìm tín hiệu; sau mốc này: kiểm tra lại


# --------------------------------------------------------------------------- dữ liệu

def bar_of(timeframe: str) -> pd.Timedelta:
    """Độ dài một nến, nhận tên khung kiểu Binance: 15m, 1h, 4h, 1d."""
    return pd.Timedelta(timeframe.replace("d", "D"))


def base_interval(timeframe: str) -> str:
    """File nến gốc dùng cho khung này: từ 1h trở lên gộp từ nến 1h, dưới 1h gộp từ nến 15m."""
    return "1h" if bar_of(timeframe) >= HOUR else "15m"


def load(symbol: str, data_dir: Path, timeframe: str = "1h") -> pd.DataFrame:
    """Đọc nến tải từ Binance rồi gộp lên khung cần dùng, mốc 00:00 UTC như nến của sàn."""
    base = base_interval(timeframe)
    path = data_dir / f"{symbol}_{base}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Thiếu {path}. Hãy chạy: python research/download_candles.py --interval {base}")
    df = pd.read_csv(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df = df.set_index("timestamp").sort_index()
    return resample_candles(df[~df.index.duplicated(keep="last")].astype(float), timeframe, base)


AGG = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum",
       "quote_volume": "sum", "trades": "sum", "taker_buy_volume": "sum"}


def resample_candles(df: pd.DataFrame, timeframe: str, base: str = "1h") -> pd.DataFrame:
    """Gộp nến khung `base` thành khung lớn hơn. Nến cuối chưa đủ thời gian thì bỏ (nến chưa đóng)."""
    bar, step = bar_of(timeframe), bar_of(base)
    if bar == step:
        return df
    if bar < step or bar % step != pd.Timedelta(0):
        raise ValueError(f"Không gộp được nến {base} thành nến {timeframe}")
    grouped = df.resample(bar)
    out = grouped.agg({k: v for k, v in AGG.items() if k in df.columns})
    out = out[grouped["close"].count() > 0]
    if df.index[-1] + step < out.index[-1] + bar:
        out = out.iloc[:-1]
    return out


def daily_bars(df: pd.DataFrame) -> pd.DataFrame:
    d = df.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last"})
    return d.dropna()


def to_hourly(daily: pd.Series, hourly_index: pd.DatetimeIndex) -> np.ndarray:
    """Kết quả của ngày D chỉ dùng được từ ngày D+1."""
    s = daily.copy()
    s.index = s.index + pd.Timedelta(days=1)
    return s.reindex(hourly_index.floor("1D")).to_numpy()


def regime_adx(df: pd.DataFrame, period: int = 14, threshold: float = 25.0) -> np.ndarray:
    """ADX ngày >= ngưỡng: có xu hướng, chiều theo +DI / -DI. Dưới ngưỡng: sideway."""
    d = daily_bars(df)
    up, dn = d["high"].diff(), -d["low"].diff()
    plus_dm = up.where((up > dn) & (up > 0), 0.0)
    minus_dm = dn.where((dn > up) & (dn > 0), 0.0)
    pc = d["close"].shift(1)
    tr = pd.concat([d["high"] - d["low"], (d["high"] - pc).abs(), (d["low"] - pc).abs()], axis=1).max(axis=1)
    w = dict(alpha=1 / period, adjust=False, min_periods=period)
    atr_d = tr.ewm(**w).mean()
    pdi = 100 * plus_dm.ewm(**w).mean() / atr_d
    mdi = 100 * minus_dm.ewm(**w).mean() / atr_d
    adx = (100 * (pdi - mdi).abs() / (pdi + mdi)).ewm(**w).mean()
    reg = pd.Series("side", index=d.index, dtype=object)
    reg[(adx >= threshold) & (pdi > mdi)] = "up"
    reg[(adx >= threshold) & (mdi > pdi)] = "down"
    reg[adx.isna()] = None
    return to_hourly(reg, df.index)


def regime_ret30(df: pd.DataFrame, z_cut: float = 0.5) -> np.ndarray:
    """Định nghĩa thứ hai để đối chiếu: lợi nhuận 30 ngày chia cho độ biến động."""
    lc = np.log(daily_bars(df)["close"])
    z = (lc - lc.shift(30)) / (lc.diff().rolling(90).std() * np.sqrt(30))
    reg = pd.Series("side", index=lc.index, dtype=object)
    reg[z > z_cut] = "up"
    reg[z < -z_cut] = "down"
    reg[z.isna()] = None
    return to_hourly(reg, df.index)


# --------------------------------------------------------------------------- chỉ báo

def rsi(close: pd.Series, period: int) -> pd.Series:
    d = close.diff()
    w = dict(alpha=1 / period, adjust=False, min_periods=period)
    gain, loss = d.clip(lower=0).ewm(**w).mean(), (-d.clip(upper=0)).ewm(**w).mean()
    return 100 - 100 / (1 + gain / loss)


def cross_up(a, b):
    return (a > b) & (a.shift(1) <= b.shift(1))


def cross_dn(a, b):
    return (a < b) & (a.shift(1) >= b.shift(1))


def run_len(flag: pd.Series, n: int) -> pd.Series:
    return flag.astype(int).rolling(n).sum() == n


def build_signals(df: pd.DataFrame, btc: pd.DataFrame | None, timeframe: str = "1h") -> tuple[pd.DataFrame, dict]:
    """Trả về (bảng tín hiệu True/False theo nến, {tên: (nhóm, mô tả)})."""
    bar = bar_of(timeframe)
    per_day = max(1, int(pd.Timedelta(days=1) / bar))
    o, h, l, c, v = (df[k] for k in ("open", "high", "low", "close", "volume"))
    rng, body = h - l, (c - o).abs()
    green, red = c > o, c < o
    ret = c.pct_change()
    sigma = ret.rolling(168).std().shift(1)          # độ biến động 168 nến gần nhất, không gồm nến hiện tại
    z = ret / sigma
    z24 = c.pct_change(per_day) / (sigma * np.sqrt(per_day))
    a14 = atr(df, 14)
    a_prev = a14.shift(1)
    e9, e20, e21, e50, e200 = (ema(c, n) for n in (9, 20, 21, 50, 200))
    macd = ema(c, 12) - ema(c, 26)
    macd_sig = macd.ewm(span=9, adjust=False, min_periods=9).mean()
    hh20, ll20 = h.rolling(20).max().shift(1), l.rolling(20).min().shift(1)
    hh55, ll55 = h.rolling(55).max().shift(1), l.rolling(55).min().shift(1)
    r14, r2 = rsi(c, 14), rsi(c, 2)
    ma20, sd20 = c.rolling(20).mean(), c.rolling(20).std(ddof=0)
    bb_up, bb_lo = ma20 + 2 * sd20, ma20 - 2 * sd20
    bw_rank = ((bb_up - bb_lo) / ma20).rolling(240).rank(pct=True)
    k_raw = 100 * (c - l.rolling(14).min()) / (h.rolling(14).max() - l.rolling(14).min())
    stoch_k = k_raw.rolling(3).mean()
    stoch_d = stoch_k.rolling(3).mean()
    vol_ratio = v / v.rolling(20).mean().shift(1)
    tbr = df["taker_buy_volume"] / v.where(v > 0)
    pos = (c - l) / rng.where(rng > 0)                # vị trí giá đóng trong biên độ nến
    lower_wick, upper_wick = np.minimum(o, c) - l, h - np.maximum(o, c)
    big = rng >= a_prev

    S, meta = {}, {}

    def add(name, group, label, cond):
        S[name] = cond.fillna(False).to_numpy(dtype=bool)
        meta[name] = (group, label)

    # --- động lượng / xu hướng
    add("green1", "động lượng", "Nến vừa đóng xanh", green)
    add("red1", "động lượng", "Nến vừa đóng đỏ", red)
    add("green3", "động lượng", "3 nến xanh liên tiếp", run_len(green, 3))
    add("green5", "động lượng", "5 nến xanh liên tiếp", run_len(green, 5))
    add("red3", "động lượng", "3 nến đỏ liên tiếp", run_len(red, 3))
    add("red5", "động lượng", "5 nến đỏ liên tiếp", run_len(red, 5))
    trend = f"xu hướng {timeframe}"
    add("above_ema200", trend, f"Giá trên EMA200 ({timeframe})", c > e200)
    add("below_ema200", trend, f"Giá dưới EMA200 ({timeframe})", c < e200)
    add("ema_stack_up", trend, "Giá > EMA20 > EMA50 > EMA200", (c > e20) & (e20 > e50) & (e50 > e200))
    add("ema_stack_dn", trend, "Giá < EMA20 < EMA50 < EMA200", (c < e20) & (e20 < e50) & (e50 < e200))
    add("ema9x21_up", "giao cắt", "EMA9 cắt lên EMA21", cross_up(e9, e21))
    add("ema9x21_dn", "giao cắt", "EMA9 cắt xuống EMA21", cross_dn(e9, e21))
    add("px_x_ema50_up", "giao cắt", "Giá cắt lên EMA50", cross_up(c, e50))
    add("px_x_ema200_up", "giao cắt", "Giá cắt lên EMA200", cross_up(c, e200))
    add("px_x_ema200_dn", "giao cắt", "Giá cắt xuống EMA200", cross_dn(c, e200))
    add("macd_x_up", "giao cắt", "MACD cắt lên đường tín hiệu", cross_up(macd, macd_sig))
    add("macd_x_dn", "giao cắt", "MACD cắt xuống đường tín hiệu", cross_dn(macd, macd_sig))
    add("macd_x_up_neg", "giao cắt", "MACD cắt lên khi đang dưới 0", cross_up(macd, macd_sig) & (macd < 0))
    add("brk20", "phá vỡ", "Đóng trên đỉnh 20 nến", c > hh20)
    add("brk55", "phá vỡ", "Đóng trên đỉnh 55 nến", c > hh55)
    add("brkdn20", "phá vỡ", "Đóng dưới đáy 20 nến", c < ll20)
    add("brkdn55", "phá vỡ", "Đóng dưới đáy 55 nến", c < ll55)
    add("z_up2", "nến mạnh", "Nến tăng mạnh (> +2σ)", z > 2)
    add("z_up3", "nến mạnh", "Nến tăng rất mạnh (> +3σ)", z > 3)
    add("z_dn2", "nến mạnh", "Nến giảm mạnh (< -2σ)", z < -2)
    add("z_dn3", "nến mạnh", "Nến giảm rất mạnh (< -3σ)", z < -3)
    add("ret24_up2", "nến mạnh", "24h qua tăng mạnh (> +2σ)", z24 > 2)
    add("ret24_dn2", "nến mạnh", "24h qua giảm mạnh (< -2σ)", z24 < -2)

    # --- dao động
    add("rsi14_lt30", "RSI/Stoch/BB", "RSI(14) < 30", r14 < 30)
    add("rsi14_lt20", "RSI/Stoch/BB", "RSI(14) < 20", r14 < 20)
    add("rsi14_gt70", "RSI/Stoch/BB", "RSI(14) > 70", r14 > 70)
    add("rsi14_gt80", "RSI/Stoch/BB", "RSI(14) > 80", r14 > 80)
    add("rsi14_x_up30", "RSI/Stoch/BB", "RSI(14) cắt lên 30", (r14 > 30) & (r14.shift(1) <= 30))
    add("rsi14_x_dn70", "RSI/Stoch/BB", "RSI(14) cắt xuống 70", (r14 < 70) & (r14.shift(1) >= 70))
    add("rsi2_lt5", "RSI/Stoch/BB", "RSI(2) < 5", r2 < 5)
    add("rsi2_gt95", "RSI/Stoch/BB", "RSI(2) > 95", r2 > 95)
    add("stoch_x_up_os", "RSI/Stoch/BB", "Stoch %K cắt lên %D ở vùng < 20", cross_up(stoch_k, stoch_d) & (stoch_k < 20))
    add("stoch_x_dn_ob", "RSI/Stoch/BB", "Stoch %K cắt xuống %D ở vùng > 80", cross_dn(stoch_k, stoch_d) & (stoch_k > 80))
    add("bb_below", "RSI/Stoch/BB", "Đóng dưới dải Bollinger dưới", c < bb_lo)
    add("bb_above", "RSI/Stoch/BB", "Đóng trên dải Bollinger trên", c > bb_up)
    add("bb_reentry_up", "RSI/Stoch/BB", "Quay lại trong Bollinger từ phía dưới", (c > bb_lo) & (c.shift(1) < bb_lo.shift(1)))
    add("far_below_ema20", "RSI/Stoch/BB", "Giá dưới EMA20 hơn 3 ATR", (c - e20) / a14 < -3)
    add("far_above_ema20", "RSI/Stoch/BB", "Giá trên EMA20 hơn 3 ATR", (c - e20) / a14 > 3)

    # --- mẫu nến
    po, pcl = o.shift(1), c.shift(1)
    add("bull_engulf", "mẫu nến", "Nhấn chìm tăng", green & (pcl < po) & (c >= po) & (o <= pcl))
    add("bear_engulf", "mẫu nến", "Nhấn chìm giảm", red & (pcl > po) & (c <= po) & (o >= pcl))
    hammer = (lower_wick >= 0.6 * rng) & big
    add("hammer", "mẫu nến", "Búa: râu dưới >= 60% biên độ, biên độ >= ATR", hammer)
    add("hammer_at_low", "mẫu nến", "Búa tại đáy 20 nến", hammer & (l <= ll20))
    add("shooting_star", "mẫu nến", "Sao băng: râu trên >= 60% biên độ, biên độ >= ATR", (upper_wick >= 0.6 * rng) & big)
    add("strong_close", "mẫu nến", "Đóng sát đỉnh nến (10% trên), biên độ >= ATR", (pos >= 0.9) & big)
    add("weak_close", "mẫu nến", "Đóng sát đáy nến (10% dưới), biên độ >= ATR", (pos <= 0.1) & big)
    add("inside_bar", "mẫu nến", "Inside bar", (h < h.shift(1)) & (l > l.shift(1)))
    add("nr7", "mẫu nến", "NR7: biên độ hẹp nhất 7 nến", rng <= rng.rolling(7).min())
    add("doji", "mẫu nến", "Doji: thân <= 10% biên độ", (body <= 0.1 * rng) & (rng > 0))
    add("wide_range", "mẫu nến", "Biên độ > 2 x ATR", rng > 2 * a_prev)

    # --- khối lượng / dòng lệnh
    add("vol2_green", "khối lượng", "Volume > 2x TB20, nến xanh", (vol_ratio > 2) & green)
    add("vol2_red", "khối lượng", "Volume > 2x TB20, nến đỏ", (vol_ratio > 2) & red)
    add("vol3_green", "khối lượng", "Volume > 3x TB20, nến xanh", (vol_ratio > 3) & green)
    add("vol3_red", "khối lượng", "Volume > 3x TB20, nến đỏ", (vol_ratio > 3) & red)
    add("vol_low", "khối lượng", "Volume < 0.5x TB20", vol_ratio < 0.5)
    add("tbr_hi", "khối lượng", "Mua chủ động > 55% volume", tbr > 0.55)
    add("tbr_lo", "khối lượng", "Mua chủ động < 45% volume", tbr < 0.45)
    add("capitulation", "khối lượng", "Bán tháo: nến < -2σ, volume > 3x, RSI < 30", (z < -2) & (vol_ratio > 3) & (r14 < 30))

    # --- biến động
    squeeze = bw_rank <= 0.10
    add("squeeze", "biến động", "Bollinger co hẹp (10% hẹp nhất 240 nến)", squeeze)
    add("squeeze_brk_up", "biến động", "Phá lên Bollinger sau khi co hẹp", squeeze.shift(1, fill_value=False) & (c > bb_up))
    add("squeeze_brk_dn", "biến động", "Phá xuống Bollinger sau khi co hẹp", squeeze.shift(1, fill_value=False) & (c < bb_lo))

    # --- kết hợp (đặt ra từ trước theo logic quen thuộc, không dò từ dữ liệu)
    add("pullback_rsi14", "kết hợp", "RSI(14) < 30 khi giá trên EMA200", (r14 < 30) & (c > e200))
    add("pullback_rsi2", "kết hợp", "RSI(2) < 5 khi giá trên EMA200", (r2 < 5) & (c > e200))
    add("dip_below200", "kết hợp", "RSI(14) < 30 khi giá dưới EMA200", (r14 < 30) & (c < e200))
    add("red3_above200", "kết hợp", "3 nến đỏ khi giá trên EMA200", run_len(red, 3) & (c > e200))
    add("z_dn2_above200", "kết hợp", "Nến < -2σ khi giá trên EMA200", (z < -2) & (c > e200))
    add("brk20_vol2", "kết hợp", "Phá đỉnh 20 nến kèm volume > 2x", (c > hh20) & (vol_ratio > 2))
    add("brk20_above200", "kết hợp", "Phá đỉnh 20 nến khi giá trên EMA200", (c > hh20) & (c > e200))
    add("brk55_strong", "kết hợp", "Phá đỉnh 55 nến, đóng sát đỉnh nến", (c > hh55) & (pos >= 0.9))

    # --- BTC dẫn dắt (chỉ áp cho altcoin)
    if btc is not None:
        b_ret = btc["close"].pct_change()
        bz = (b_ret / b_ret.rolling(168).std().shift(1)).reindex(df.index)
        add("btc_up2", "BTC dẫn dắt", "BTC vừa tăng > +2σ", bz > 2)
        add("btc_dn2", "BTC dẫn dắt", "BTC vừa giảm < -2σ", bz < -2)
        add("alt_lag_up", "BTC dẫn dắt", "BTC tăng > +1σ mà coin chưa tăng", (bz > 1) & (z < 0))
        add("alt_lag_dn", "BTC dẫn dắt", "BTC giảm < -1σ mà coin chưa giảm", (bz < -1) & (z > 0))

    # --- thời gian: giờ MỞ của nến sẽ vào lệnh (nến t+1), theo UTC
    nxt = df.index + bar
    for hr in range(0, 24, max(1, int(bar / HOUR))):
        add(f"hour_{hr:02d}", "giờ (UTC)", f"Nến mở lúc {hr:02d}:00 UTC ({(hr + 7) % 24:02d}:00 VN)", pd.Series(nxt.hour == hr, index=df.index))
    for i, name in enumerate(["Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "Chủ nhật"]):
        add(f"dow_{i}", "thứ", f"Nến thuộc {name} (UTC)", pd.Series(nxt.day_of_week == i, index=df.index))

    return pd.DataFrame(S, index=df.index), meta


def build_frame(symbol: str, df: pd.DataFrame, btc: pd.DataFrame | None, start: str,
                timeframe: str = "1h") -> tuple[pd.DataFrame, dict]:
    sig, meta = build_signals(df, btc, timeframe)
    bar = bar_of(timeframe)
    o, c = df["open"], df["close"]
    idx = df.index.to_series()
    entry = o.shift(-1)
    out = pd.DataFrame(index=df.index)
    for k in HORIZONS:
        contiguous = (idx.shift(-k) - idx) == k * bar       # bỏ chỗ sàn bảo trì (thiếu nến)
        out[f"fwd{k}"] = (c.shift(-k) / entry - 1).where(contiguous)
    out["regime"] = regime_adx(df)
    out["regime_alt"] = regime_ret30(df)
    out["symbol"] = symbol
    out = pd.concat([out, sig], axis=1)
    out = out[(out.index >= pd.Timestamp(start, tz="UTC")) & out["fwd1"].notna()
              & out["regime"].notna() & out["regime_alt"].notna()]
    return out.rename_axis("timestamp").reset_index(), meta


# --------------------------------------------------------------------------- thống kê

def cluster_t(x: np.ndarray, codes: np.ndarray) -> float:
    """t-stat của trung bình x, sai số chuẩn gom cụm theo thời điểm."""
    if len(x) < 2:
        return np.nan
    m = x.mean()
    sums = np.bincount(codes, weights=x - m)
    se = np.sqrt((sums ** 2).sum()) / len(x)
    return m / se if se > 0 else np.nan


def summarize(fr: pd.DataFrame, names: list[str], scope: np.ndarray) -> pd.DataFrame:
    """Thống kê từng tín hiệu trong phạm vi `scope` (mặt nạ dòng), so với mức nền của phạm vi đó."""
    sub = fr.loc[scope]
    if sub.empty:
        return pd.DataFrame()
    codes = sub["tcode"].to_numpy()
    fwd = {k: sub[f"fwd{k}"].to_numpy() for k in HORIZONS}
    x = fwd[1]
    up = (x > 0).astype(float)
    base_mean, base_up = x.mean(), up.mean()
    base_k = {k: np.nanmean(fwd[k]) for k in HORIZONS}
    rows = [{"signal": "_baseline", "n": len(x), "freq_%": 100.0, "up_%": base_up * 100, "d_up_pp": 0.0,
             "mean_bp": base_mean * 1e4, "ex_bp": 0.0, "t_ex": np.nan, "t_up": np.nan,
             "median_bp": np.median(x) * 1e4, "avg_win_bp": x[x > 0].mean() * 1e4, "avg_loss_bp": x[x <= 0].mean() * 1e4,
             **{f"ex{k}_bp": 0.0 for k in HORIZONS[1:]}, **{f"mean{k}_bp": base_k[k] * 1e4 for k in HORIZONS[1:]}}]
    for name in names:
        m = sub[name].to_numpy()
        n = int(m.sum())
        if n < 30:
            continue
        xs, us, cs = x[m], up[m], codes[m]
        row = {"signal": name, "n": n, "freq_%": n / len(x) * 100, "up_%": us.mean() * 100,
               "d_up_pp": (us.mean() - base_up) * 100, "mean_bp": xs.mean() * 1e4,
               "ex_bp": (xs.mean() - base_mean) * 1e4, "t_ex": cluster_t(xs - base_mean, cs),
               "t_up": cluster_t(us - base_up, cs), "median_bp": np.median(xs) * 1e4,
               "avg_win_bp": xs[xs > 0].mean() * 1e4 if (xs > 0).any() else np.nan,
               "avg_loss_bp": xs[xs <= 0].mean() * 1e4 if (xs <= 0).any() else np.nan}
        for k in HORIZONS[1:]:
            mk = np.nanmean(fwd[k][m])
            row[f"ex{k}_bp"] = (mk - base_k[k]) * 1e4
            row[f"mean{k}_bp"] = mk * 1e4
        rows.append(row)
    return pd.DataFrame(rows)


def all_stats(fr: pd.DataFrame, names: list[str], regime_col: str) -> pd.DataFrame:
    ts = fr["timestamp"]
    periods = {"all": np.ones(len(fr), bool), "is": (ts < pd.Timestamp(SPLIT, tz="UTC")).to_numpy(),
               "oos": (ts >= pd.Timestamp(SPLIT, tz="UTC")).to_numpy()}
    regimes = {"all": np.ones(len(fr), bool), **{r: (fr[regime_col] == r).to_numpy() for r in REGIMES}}
    parts = []
    for pname, pm in periods.items():
        for rname, rm in regimes.items():
            t = summarize(fr, names, pm & rm)
            t.insert(0, "regime", rname)
            t.insert(0, "period", pname)
            parts.append(t)
    return pd.concat(parts, ignore_index=True)


def stack_frames(frames: list[pd.DataFrame], meta: dict) -> tuple[pd.DataFrame, list[str]]:
    fr = pd.concat(frames, ignore_index=True)
    names = list(meta)
    sig = fr[names].astype("boolean").fillna(False).astype(bool)   # "BTC dẫn dắt" trống ở dòng của BTC
    fr = pd.concat([fr.drop(columns=names), sig], axis=1).copy()
    fr["tcode"] = pd.factorize(fr["timestamp"])[0]
    fr["year"] = fr["timestamp"].dt.year
    return fr, names


# --------------------------------------------------------------------------- báo cáo

TIME_GROUPS = ("giờ (UTC)", "thứ")


def build_report(fr, stats, share, symbols, cost_bp, timeframe="1h", min_n=300) -> str:
    base = stats[stats["signal"] == "_baseline"].set_index(["period", "regime"])
    sig = stats[(stats["signal"] != "_baseline") & ~stats["group"].isin(TIME_GROUPS)]
    L = [f"# Nghiên cứu tín hiệu khung {timeframe}: dấu hiệu nào báo trước nến sau tăng?", "",
         f"- Dữ liệu: {', '.join(symbols)} | nến {timeframe} | {fr['timestamp'].min():%Y-%m-%d} đến "
         f"{fr['timestamp'].max():%Y-%m-%d} | {len(fr):,} nến",
         "- Cách đo: tín hiệu tính trên nến vừa đóng, mua ở giá mở cửa nến kế tiếp, bán ở giá đóng cửa nến đó.",
         "- Giai đoạn: ADX(14) ngày >= 25 và +DI > -DI là tăng, -DI > +DI là giảm, ADX < 25 là sideway "
         "(tính trên ngày đã kết thúc).",
         f"- 1 bp = 0,01%. Phí + trượt giá khứ hồi theo config: {cost_bp:.0f} bp. Các con số lãi dưới đây CHƯA trừ phí.",
         f"- Cột 2020-23 và 2024-26 là mức chênh tỷ lệ nến tăng so với nền ở từng nửa dữ liệu (kiểm tra độ bền).", "",
         "## Mức nền: mua bất kỳ nến nào", "",
         "| Giai đoạn | Tỷ lệ thời gian | Nến sau tăng | Lãi TB nến sau (bp) | Lãi TB sau 24 nến (bp) |", "|---|---|---|---|---|"]
    for r, label in [("all", "Tất cả"), *REGIMES.items()]:
        b = base.loc[("all", r)]
        L.append(f"| {label} | {b['n'] / len(fr) * 100:.0f}% | {b['up_%']:.1f}% | {b['mean_bp']:+.1f} | {b['mean24_bp']:+.1f} |")
    L += ["", "Tỷ lệ thời gian của từng giai đoạn theo năm (%):", "", share.to_markdown(), ""]

    def table(rows):
        out = ["| Tín hiệu | Số lần | Nến sau tăng | So với nền | Lãi TB (bp) | t | 2020-23 | 2024-26 | Lãi TB 2024-26 (bp) |",
               "|---|---|---|---|---|---|---|---|---|"]
        for _, r in rows.iterrows():
            out.append(f"| {r['label']} | {int(r['n'])} | {r['up_%']:.1f}% | {r['d_up_pp']:+.1f} | {r['mean_bp']:+.1f} | "
                       f"{r['t_up']:+.1f} | {r['is_d']:+.1f} | {r['oos_d']:+.1f} | {r['oos_mean']:+.1f} |")
        return out

    for r, label in [("all", "Tất cả giai đoạn"), *REGIMES.items()]:
        a = sig[(sig["period"] == "all") & (sig["regime"] == r) & (sig["n"] >= min_n)].set_index("signal")
        for per in ("is", "oos"):
            p = sig[(sig["period"] == per) & (sig["regime"] == r)].set_index("signal")
            a[f"{per}_d"], a[f"{per}_mean"] = p["d_up_pp"], p["mean_bp"]
        a = a.dropna(subset=["is_d", "oos_d"]).sort_values("d_up_pp", ascending=False)
        L += [f"## {label}", "", "Tín hiệu làm tăng xác suất nến sau xanh nhiều nhất:", "", *table(a.head(10)), "",
              "Tín hiệu làm GIẢM xác suất nến sau xanh nhiều nhất (đừng mua đuổi):", "", *table(a.tail(6).iloc[::-1]), ""]

    t = stats[(stats["period"] == "all") & (stats["regime"] == "all") & (stats["group"] == "giờ (UTC)")]
    t = t.sort_values("d_up_pp", ascending=False)
    if len(t) > 6:                                   # khung nhỏ có nhiều giờ mở nến: chỉ nêu 3 giờ tốt nhất và 3 giờ xấu nhất
        t = t.iloc[[0, 1, 2, -3, -2, -1]]
    L += ["## Theo giờ trong ngày", "",
          "| Nến mở lúc | Nến sau tăng | So với nền | Lãi TB (bp) | t |", "|---|---|---|---|---|"]
    for _, r in t.iterrows():
        L.append(f"| {r['label'].replace('Nến mở lúc ', '')} | {r['up_%']:.1f}% | {r['d_up_pp']:+.1f} | {r['mean_bp']:+.1f} | {r['t_up']:+.1f} |")
    L += ["", "Bảng đầy đủ: signal_stats.csv (cột period: all / is = 2020-23 / oos = 2024-26), "
          "signal_stats_by_year.csv, signal_stats_by_symbol.csv, signal_stats_regime_alt.csv "
          "(giai đoạn định nghĩa theo lợi nhuận 30 ngày, để đối chiếu).", ""]
    return "\n".join(L)


# --------------------------------------------------------------------------- chạy

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--data", default="data")
    ap.add_argument("--start", default="2020-01-01")
    ap.add_argument("--timeframe", default="1h", help="15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d")
    ap.add_argument("--out", help="mặc định: research/results_<khung>")
    args = ap.parse_args()

    cfg, tf = load_config(ROOT / args.config), args.timeframe
    data_dir, out = ROOT / args.data, ROOT / (args.out or f"research/results_{tf}")
    out.mkdir(parents=True, exist_ok=True)
    candles = {s: load(s, data_dir, tf) for s in cfg.symbols}
    btc = candles.get("BTCUSDT")

    frames, meta = [], {}
    for s, df in candles.items():
        f, m = build_frame(s, df, None if s == "BTCUSDT" else btc, args.start, tf)
        frames.append(f)
        meta.update(m)
    fr, names = stack_frames(frames, meta)
    stats = all_stats(fr, names, "regime")
    stats_alt = all_stats(fr, names, "regime_alt")
    for t in (stats, stats_alt):
        t.insert(3, "group", t["signal"].map(lambda s: meta.get(s, ("", ""))[0]))
        t.insert(4, "label", t["signal"].map(lambda s: meta.get(s, ("", "Mức nền (mọi nến)"))[1]))
    stats.round(3).to_csv(out / "signal_stats.csv", index=False)
    stats_alt.round(3).to_csv(out / "signal_stats_regime_alt.csv", index=False)

    by_year = []
    for y, g in fr.groupby("year"):
        t = summarize(fr, names, (fr["year"] == y).to_numpy())
        t.insert(0, "year", y)
        by_year.append(t)
    pd.concat(by_year).round(3).to_csv(out / "signal_stats_by_year.csv", index=False)

    by_sym = []
    for s in cfg.symbols:
        t = summarize(fr, names, (fr["symbol"] == s).to_numpy())
        t.insert(0, "symbol", s)
        by_sym.append(t)
    pd.concat(by_sym).round(3).to_csv(out / "signal_stats_by_symbol.csv", index=False)

    share = (fr.groupby("year")["regime"].value_counts(normalize=True).unstack().fillna(0) * 100).round(1)
    share.to_csv(out / "regime_share_by_year.csv")
    cost_bp = 2 * (cfg.costs.fee_rate + cfg.costs.slippage) * 1e4
    min_n = max(100, int(300 * HOUR / bar_of(tf)))          # khung lớn có ít nến hơn
    report = build_report(fr, stats, share, cfg.symbols, cost_bp, tf, min_n)
    (out / "report.md").write_text(report, encoding="utf-8")
    print(report)
    print(f"Đã lưu vào {out}/")


if __name__ == "__main__":
    main()
