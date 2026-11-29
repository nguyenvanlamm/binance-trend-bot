"""Tải nến từ Binance, giữ thêm khối lượng mua chủ động (taker buy) và số giao dịch.

    python research/download_candles.py                  # nến 1h, 5 cặp trong config.yaml, từ 2019-07-01
    python research/download_candles.py --interval 15m   # nến 15m (cần cho khung 15m và 30m)
    python research/download_candles.py --start 2019-01-01

Khung từ 1h trở lên được gộp từ file 1h, khung dưới 1h được gộp từ file 15m (xem research/signal_study.py).
"""
import argparse
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bot.config import load_config  # noqa: E402
from download_data import get_klines  # noqa: E402

COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time",
        "quote_volume", "trades", "taker_buy_volume", "taker_buy_quote", "ignore"]
KEEP = ["open", "high", "low", "close", "volume", "quote_volume", "trades", "taker_buy_volume"]


def download(symbol: str, start: str, interval: str = "1h") -> pd.DataFrame:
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
        time.sleep(0.2)
    df = pd.DataFrame(rows, columns=COLS)
    df = df[df["close_time"] < now_ms]            # bỏ nến chưa đóng
    df["timestamp"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df = df.drop_duplicates("timestamp").set_index("timestamp")
    return df[KEEP].astype(float)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--interval", default="1h", help="khung nến của Binance: 15m, 1h...")
    ap.add_argument("--start", default="2019-07-01")
    ap.add_argument("--out", default="data")
    args = ap.parse_args()
    symbols = load_config(args.config).symbols
    out_dir = Path(args.out)
    out_dir.mkdir(exist_ok=True)

    def job(symbol):
        df = download(symbol, args.start, args.interval)
        path = out_dir / f"{symbol}_{args.interval}.csv"
        df.to_csv(path, date_format="%Y-%m-%d %H:%M:%S")
        return f"{symbol}: {len(df)} nến, {df.index[0]} -> {df.index[-1]}  ({path})"

    with ThreadPoolExecutor(max_workers=3) as pool:
        for line in pool.map(job, symbols):
            print(line)


if __name__ == "__main__":
    main()
