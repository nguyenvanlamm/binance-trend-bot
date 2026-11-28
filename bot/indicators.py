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


def donchian_high(df: pd.DataFrame, period: int) -> pd.Series:
    """Đỉnh cao nhất của `period` nến TRƯỚC nến hiện tại."""
    return df["high"].rolling(period).max().shift(1)


def daily_trend_ok(df: pd.DataFrame, ema_period: int = 200) -> pd.Series:
    """True nếu giá đóng cửa của ngày ĐÃ KẾT THÚC gần nhất nằm trên EMA ngày.

    Nến ngày D chỉ biết sau khi ngày D kết thúc, nên kết quả của ngày D
    được áp cho các nến trong ngày D+1 (dịch 1 ngày để không nhìn trước).
    Trong giai đoạn chưa đủ dữ liệu để tính EMA, kết quả là False.
    """
    daily_close = df["close"].resample("1D").last().dropna()
    daily_ema = ema(daily_close, ema_period)
    above = (daily_close > daily_ema).astype(float).where(daily_ema.notna())
    above = above.shift(1)
    aligned = above.reindex(df.index.floor("1D")).fillna(0.0).to_numpy().astype(bool)
    return pd.Series(aligned, index=df.index, name="trend_ok")
