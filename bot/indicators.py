"""Các chỉ báo. Mọi hàm chỉ dùng dữ liệu đến hết nến hiện tại (không nhìn trước)."""
import pandas as pd


def ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False, min_periods=period).mean()


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Average True Range theo cách làm mượt của Wilder."""
    prev_close = df["close"].shift(1)
    true_range = pd.concat(
        [df["high"] - df["low"], (df["high"] - prev_close).abs(), (df["low"] - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    return true_range.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()


def surge(df: pd.DataFrame, period: int) -> pd.Series:
    """Mức tăng giá đóng cửa của nến hiện tại, tính bằng số lần độ lệch chuẩn (σ).

    σ là độ lệch chuẩn mức tăng giảm của `period` nến TRƯỚC nến hiện tại.
    """
    change = df["close"].pct_change()
    return change / change.rolling(period).std().shift(1)


def lowest_low(df: pd.DataFrame, period: int) -> pd.Series:
    """Đáy thấp nhất của `period` nến TRƯỚC nến hiện tại."""
    return df["low"].rolling(period).min().shift(1)


def daily_adx(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """ADX, +DI và -DI khung ngày (làm mượt kiểu Wilder), gắn vào từng nến của `df`.

    Nến ngày D chỉ biết sau khi ngày D kết thúc, nên giá trị của ngày D
    được áp cho các nến trong ngày D+1 (để không nhìn trước).
    Trong giai đoạn chưa đủ dữ liệu, kết quả là NaN.
    """
    day = df.resample("1D").agg({"high": "max", "low": "min", "close": "last"}).dropna()
    up, down = day["high"].diff(), -day["low"].diff()
    plus_dm = up.where((up > down) & (up > 0), 0.0)
    minus_dm = down.where((down > up) & (down > 0), 0.0)
    smooth = dict(alpha=1 / period, adjust=False, min_periods=period)
    atr_day = atr(day, period)
    plus_di = 100 * plus_dm.ewm(**smooth).mean() / atr_day
    minus_di = 100 * minus_dm.ewm(**smooth).mean() / atr_day
    adx = (100 * (plus_di - minus_di).abs() / (plus_di + minus_di)).ewm(**smooth).mean()
    out = pd.DataFrame({"adx": adx, "plus_di": plus_di, "minus_di": minus_di})
    out.index = out.index + pd.Timedelta(days=1)
    out = out.reindex(df.index.floor("1D"))
    out.index = df.index
    return out
