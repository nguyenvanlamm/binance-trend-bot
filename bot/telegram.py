"""Gửi tin nhắn Telegram qua Bot API (chỉ cần thư viện requests)."""
import os
from pathlib import Path

import requests

API = "https://api.telegram.org/bot{token}/{method}"


def load_env(path: str | Path = ".env") -> None:
    """Đọc file .env dạng KEY=VALUE vào biến môi trường (không ghi đè biến đã có)."""
    p = Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def credentials() -> tuple[str, str]:
    return os.environ.get("TELEGRAM_BOT_TOKEN", ""), os.environ.get("TELEGRAM_CHAT_ID", "")


def _call(token: str, method: str, payload: dict | None = None) -> dict:
    """Gọi một hàm của Bot API. Thông báo lỗi không bao giờ chứa token."""
    try:
        r = requests.post(API.format(token=token, method=method), json=payload or {}, timeout=20)
        data = r.json()
    except (requests.RequestException, ValueError) as exc:
        raise RuntimeError(f"Không gọi được Telegram: {str(exc).replace(token, '***')}") from None
    if not data.get("ok"):
        raise RuntimeError(f"Telegram báo lỗi {r.status_code}: {data.get('description')}")
    return data


def send_message(token: str, chat_id: str, text: str) -> None:
    _call(token, "sendMessage", {"chat_id": chat_id, "text": text, "parse_mode": "HTML",
                                 "disable_web_page_preview": True})


def find_chats(token: str) -> list[tuple[int, str]]:
    """Các cuộc trò chuyện vừa nhắn cho bot, để lấy TELEGRAM_CHAT_ID."""
    chats = {}
    for update in _call(token, "getUpdates")["result"]:
        msg = update.get("message") or update.get("channel_post") or {}
        chat = msg.get("chat")
        if chat:
            chats[chat["id"]] = chat.get("title") or chat.get("username") or chat.get("first_name", "")
    return list(chats.items())
