"""Dựng dữ liệu nến 4h từ kho lưu trữ nến 1 phút trên GitHub.

Chỉ dùng khi không truy cập được API Binance (ví dụ trong sandbox).
Trên máy cá nhân, hãy dùng download_data.py để lấy thẳng từ Binance.

Nguồn: github.com/parshant231234-eng/<SYMBOL>-Historical-Data (bên thứ ba,
không phải Binance) - nên đối chiếu lại với dữ liệu tải trực tiếp từ sàn.
"""
import io
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

BASE = "https://raw.githubusercontent.com/parshant231234-eng/{s}-Historical-Data/main/1m/{y}/{m:02d}/{s}_1m_{y}-{m:02d}.csv"
COLS = ["timestamp", "open", "high", "low", "close", "volume"]


def fetch_month(symbol: str, year: int, month: int):
    url = BASE.format(s=symbol, y=year, m=month)
    for attempt in range(4):
        try:
            r = requests.get(url, timeout=120)
            if r.status_code == 404:
                return None
            r.raise_for_status()
            df = pd.read_csv(io.BytesIO(r.content), usecols=COLS)
            break
        except Exception as exc:  # thử lại khi lỗi mạng
            if attempt == 3:
                print(f"LOI {symbol} {year}-{month:02d}: {exc}", flush=True)
                return None
    df["ts"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    g = df.groupby(df["ts"].dt.floor("4h"))
    out = g.agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                close=("close", "last"), volume=("volume", "sum"), minutes=("close", "size"))
    return out


def build(symbol: str, start_year: int, end: tuple, out_dir: Path):
    months = [(y, m) for y in range(start_year, end[0] + 1) for m in range(1, 13)
              if (y, m) <= end]
    with ThreadPoolExecutor(8) as ex:
        parts = list(ex.map(lambda ym: fetch_month(symbol, *ym), months))
    parts = [p for p in parts if p is not None]
    df = pd.concat(parts).sort_index()
    df = df.groupby(level=0).agg(open=("open", "first"), high=("high", "max"), low=("low", "min"),
                                 close=("close", "last"), volume=("volume", "sum"),
                                 minutes=("minutes", "sum"))
    df.index.name = "timestamp"
    out = out_dir / f"{symbol}_4h.csv"
    df.to_csv(out, date_format="%Y-%m-%d %H:%M:%S")
    print(f"{symbol}: {len(df)} nen 4h, {df.index[0]} -> {df.index[-1]}, {len(parts)} thang", flush=True)


if __name__ == "__main__":
    out_dir = Path(__file__).resolve().parent.parent / "data"
    out_dir.mkdir(exist_ok=True)
    symbols = sys.argv[1:] or ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
    for s in symbols:
        build(s, 2019, (2026, 11), out_dir)
