"""Theo dõi thị trường và nhắn Telegram mỗi khi bot mua hoặc bán (chế độ mô phỏng).

Chưa đặt lệnh thật và không cần API key Binance. Mỗi lần chạy: tải nến mới nhất
từ Binance (cả nến 4h đang chạy), phát lại bộ máy backtest trên một tài khoản mô
phỏng bắt đầu từ lần chạy đầu tiên, rồi báo các lệnh mua/bán mới qua Telegram.

    python run_live.py --test       # kiểm tra kết nối Telegram, tìm chat id
    python run_live.py --dry-run    # chạy một lần, in tin nhắn ra màn hình thay vì gửi
    python run_live.py              # chạy một lần (dùng với cron, mỗi 5 phút)
    python run_live.py --loop       # chạy liên tục, kiểm tra mỗi 5 phút

Muốn tài khoản mô phỏng bắt đầu lại từ đầu thì xóa file trạng thái trong live_data/.
"""
import argparse
import json
import time
from pathlib import Path

import pandas as pd

from bot.config import load_config
from bot.data import load_candles
from bot.live import (add_current_candle, buy_key, find_trades, format_buy, format_sell,
                      pending_notifications, sell_key)
from bot.telegram import credentials, find_chats, load_env, send_message
from download_data import download, get_klines

HISTORY_START = "2019-01-01"   # đủ dài để ADX ngày và σ giống hệt khi backtest


def log(msg: str) -> None:
    print(f"[{pd.Timestamp.now(tz='UTC'):%Y-%m-%d %H:%M:%S} UTC] {msg}", flush=True)


def update_candles(symbol: str, timeframe: str, cache_dir: Path) -> pd.DataFrame:
    """Nến đã đóng, lưu đệm trong cache_dir và chỉ tải thêm phần còn thiếu."""
    path = cache_dir / f"{symbol}_{timeframe}.csv"
    if path.exists():
        old = load_candles(symbol, timeframe, cache_dir)
        new = download(symbol, timeframe, old.index[-1].strftime("%Y-%m-%d %H:%M:%S"))
        df = pd.concat([old, new])
        df = df[~df.index.duplicated(keep="last")].sort_index()
        if len(df) == len(old):           # chưa có nến mới đóng
            return df
    else:
        log(f"{symbol}: tải lịch sử từ {HISTORY_START} (chỉ lần đầu)...")
        df = download(symbol, timeframe, HISTORY_START)
    df.to_csv(path, date_format="%Y-%m-%d %H:%M:%S")
    return df


def running_candle(symbol: str, timeframe: str, ts: pd.Timestamp):
    """(mở, cao, thấp, giá hiện tại) của nến đang chạy, None nếu sàn chưa có."""
    ms = int(ts.timestamp() * 1000)
    rows = get_klines(symbol, timeframe, ms, limit=1)
    if rows and int(rows[0][0]) == ms:
        return tuple(float(x) for x in rows[0][1:5])
    return None


def load_state(path: Path) -> dict | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def save_state(path: Path, state: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def run_once(cfg, cache_dir: Path, state_path: Path, send, dry_run: bool,
             last_logged: pd.Timestamp | None = None) -> pd.Timestamp:
    """Chạy một lượt, trả về thời điểm mở của nến đang chạy.

    Dòng trạng thái chỉ in khi sang nến mới hoặc có tin cần gửi, để log không bị dài.
    """
    candles = {s: update_candles(s, cfg.timeframe, cache_dir) for s in cfg.symbols}
    last_closed = max(df.index[-1] for df in candles.values())
    now_candle = last_closed + pd.Timedelta(cfg.timeframe)
    rows = {}
    for sym, df in candles.items():
        if df.index[-1] == last_closed:       # bỏ qua coin đã ngừng giao dịch
            row = running_candle(sym, cfg.timeframe, now_candle)
            if row is None:
                c = float(df["close"].iloc[-1])
                row = (c, c, c, c)
            rows[sym] = row

    state = load_state(state_path)
    if state is None:
        # Tài khoản mô phỏng bắt đầu với initial_capital ở nến vừa đóng;
        # chỉ báo những lệnh vào từ nến đang chạy trở đi.
        state = {"paper_start": f"{last_closed:%Y-%m-%d %H:%M:%S}",
                 "notify_from": f"{now_candle:%Y-%m-%d %H:%M:%S}", "notified": []}
        log(f"Bắt đầu tài khoản mô phỏng {cfg.initial_capital:g} USDT từ {state['paper_start']} UTC")
        if not dry_run:
            save_state(state_path, state)

    cfg.start, cfg.end = state["paper_start"], None
    trades = find_trades(add_current_candle(candles, rows, now_candle), cfg)
    events = pending_notifications(trades, pd.Timestamp(state["notify_from"], tz="UTC"),
                                   now_candle, state["notified"])
    if events or now_candle != last_logged:
        holding = sorted(t["symbol"] for t in trades if t["still_open"])
        log(f"Nến đang chạy: {now_candle:%Y-%m-%d %H:%M} UTC · đang giữ: "
            f"{', '.join(holding) or 'không có'} · tin cần gửi: {len(events)}")

    for kind, t in events:
        text = format_buy(t, cfg, now_candle) if kind == "buy" else format_sell(t, cfg, now_candle)
        if dry_run:
            print("\n" + text + "\n", flush=True)
            continue
        send(text)
        state["notified"].append(buy_key(t) if kind == "buy" else sell_key(t))
        save_state(state_path, state)      # lưu sau từng tin để không gửi trùng
        log(f"Đã báo lệnh {'mua' if kind == 'buy' else 'bán'} {t['symbol']}")
    return now_candle


def test_telegram(token: str, chat_id: str, symbols) -> int:
    if not token:
        print("Thiếu TELEGRAM_BOT_TOKEN. Tạo bot với @BotFather rồi ghi token vào file .env "
              "(xem .env.example).")
        return 1
    if not chat_id:
        chats = find_chats(token)
        if not chats:
            print("Thiếu TELEGRAM_CHAT_ID. Hãy nhắn một tin bất kỳ cho bot trên Telegram "
                  "rồi chạy lại lệnh này để xem chat id.")
            return 1
        print("Thiếu TELEGRAM_CHAT_ID. Các cuộc trò chuyện vừa nhắn cho bot:")
        for cid, name in chats:
            print(f"  TELEGRAM_CHAT_ID={cid}   ({name})")
        print("Chép dòng phù hợp vào file .env rồi chạy lại --test.")
        return 1
    send_message(token, chat_id, "✅ Đã kết nối Telegram. Bot sẽ nhắn mỗi khi mua hoặc bán: "
                 + ", ".join(symbols))
    print("Đã gửi tin nhắn thử, hãy kiểm tra Telegram.")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--data-dir", default="live_data", help="nơi lưu nến và trạng thái")
    ap.add_argument("--test", action="store_true", help="gửi tin nhắn thử")
    ap.add_argument("--dry-run", action="store_true", help="in tin nhắn ra màn hình, không gửi, không lưu trạng thái")
    ap.add_argument("--loop", action="store_true", help="chạy liên tục")
    ap.add_argument("--every", type=int, default=5, help="với --loop: kiểm tra mỗi bao nhiêu phút (mặc định 5)")
    args = ap.parse_args()

    load_env()
    token, chat_id = credentials()
    cfg = load_config(args.config)
    if args.test:
        return test_telegram(token, chat_id, cfg.symbols)
    if not args.dry_run and not (token and chat_id):
        print("Thiếu TELEGRAM_BOT_TOKEN hoặc TELEGRAM_CHAT_ID trong .env. Chạy --test để được hướng dẫn, "
              "hoặc dùng --dry-run để xem thử.")
        return 1

    cache_dir = Path(args.data_dir)
    cache_dir.mkdir(exist_ok=True)
    state_path = cache_dir / f"state_{Path(args.config).stem}.json"

    def send(text):
        send_message(token, chat_id, text)

    if not args.loop:
        run_once(cfg, cache_dir, state_path, send, args.dry_run)
        return 0

    every = pd.Timedelta(minutes=max(args.every, 1))
    log(f"Theo dõi {', '.join(cfg.symbols)} khung {cfg.timeframe}, kiểm tra mỗi {args.every} phút. "
        "Ctrl+C để dừng.")
    last_candle = None
    try:
        while True:
            try:
                last_candle = run_once(cfg, cache_dir, state_path, send, args.dry_run, last_candle)
            except Exception as exc:           # lỗi mạng: thử lại ở lượt sau
                log(f"Lỗi: {exc}")
            # Mốc kiểm tra chia đều theo giờ UTC, nên luôn có một lượt ngay sau khi nến 4h đóng.
            now = pd.Timestamp.now(tz="UTC")
            wake = now.floor(every) + every + pd.Timedelta(seconds=20)
            time.sleep(max((wake - now).total_seconds(), 1))
    except KeyboardInterrupt:
        log("Đã dừng.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
