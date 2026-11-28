"""Đọc dữ liệu nến từ thư mục data/."""
from pathlib import Path

import pandas as pd

COLUMNS = ["open", "high", "low", "close", "volume"]


def load_candles(symbol: str, timeframe: str, data_dir: str | Path = "data") -> pd.DataFrame:
    """Trả về DataFrame nến, chỉ mục là thời điểm MỞ nến (UTC)."""
    path = Path(data_dir) / f"{symbol}_{timeframe}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Thiếu {path}. Hãy chạy: python download_data.py")
    df = pd.read_csv(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    df = df.set_index("timestamp").sort_index()
    df = df[~df.index.duplicated(keep="last")]
    return df[COLUMNS].astype(float)


def load_all(symbols, timeframe, data_dir="data") -> dict:
    return {s: load_candles(s, timeframe, data_dir) for s in symbols}
