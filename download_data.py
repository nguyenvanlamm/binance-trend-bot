"""Tải nến lịch sử trực tiếp từ Binance (API công khai, không cần API key).

    python download_data.py                 # theo config.yaml, từ 2019-01-01
    python download_data.py --start 2021-01-01
"""
import argparse
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from bot.config import load_config

BASE_URLS = ["https://api.binance.com", "https://data-api.binance.vision"]


def get_klines(symbol: str, interval: str, start_ms: int, limit: int = 1000) -> list:
    last_error = None
    for base in list(BASE_URLS):
        for attempt in range(3):
            try:
                r = requests.get(f"{base}/api/v3/klines", timeout=30, params={
                    "symbol": symbol, "interval": interval, "startTime": start_ms, "limit": limit})
                if r.status_code == 429:          # vượt giới hạn tần suất
                    time.sleep(int(r.headers.get("Retry-After", 10)))
                    continue
                if r.status_code == 451:          # chặn theo vùng (ví dụ máy chủ ở Mỹ): đổi địa chỉ ngay
                    last_error = RuntimeError(f"{base} không phục vụ vùng này (HTTP 451)")
                    break
                r.raise_for_status()
                if base != BASE_URLS[0]:          # nhớ địa chỉ dùng được cho các lần gọi sau
                    BASE_URLS.remove(base)
                    BASE_URLS.insert(0, base)
                return r.json()
            except requests.RequestException as exc:
                last_error = exc
                time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"Không tải được {symbol}: {last_error}")


def download(symbol: str, interval: str, start: str) -> pd.DataFrame:
    start_ms = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    rows = []
    while True:
        batch = get_klines(symbol, interval, start_ms)
        if not batch:
            break
        rows.extend(batch)
        start_ms = batch[-1][0] + 1
        if len(batch) < 1000:
            break
        time.sleep(0.25)
    df = pd.DataFrame(rows).iloc[:, :7]
    df.columns = ["open_time", "open", "high", "low", "close", "volume", "close_time"]
    df = df[df["close_time"] < now_ms]            # bỏ nến chưa đóng
    df["timestamp"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df = df.drop_duplicates("timestamp").set_index("timestamp")
    return df[["open", "high", "low", "close", "volume"]].astype(float)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--start", default="2019-01-01")
    args = ap.parse_args()
    cfg = load_config(args.config)
    out_dir = Path(cfg.data_dir)
    out_dir.mkdir(exist_ok=True)
    for symbol in cfg.symbols:
        try:
            df = download(symbol, cfg.timeframe, args.start)
        except Exception as exc:   # ví dụ coin đã bị hủy niêm yết
            print(f"{symbol}: bỏ qua ({exc})")
            continue
        path = out_dir / f"{symbol}_{cfg.timeframe}.csv"
        df.to_csv(path, date_format="%Y-%m-%d %H:%M:%S")
        print(f"{symbol}: {len(df)} nến, {df.index[0]} -> {df.index[-1]}  ({path})")


if __name__ == "__main__":
    main()
