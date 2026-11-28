"""Kiểm tra: bị Binance chặn theo vùng (HTTP 451) thì đổi sang địa chỉ dự phòng ngay, không chờ thử lại."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import download_data


class FakeResponse:
    def __init__(self, status, payload=None):
        self.status_code, self._payload, self.headers = status, payload, {}

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


def test_blocked_region_switches_base_immediately(monkeypatch):
    calls = []

    def fake_get(url, **kwargs):
        calls.append(url)
        return FakeResponse(451) if "api.binance.com" in url else FakeResponse(200, [[1, "2"]])

    monkeypatch.setattr(download_data.requests, "get", fake_get)
    monkeypatch.setattr(download_data.time, "sleep", lambda s: (_ for _ in ()).throw(AssertionError("không được chờ")))
    monkeypatch.setattr(download_data, "BASE_URLS", ["https://api.binance.com", "https://data-api.binance.vision"])
    assert download_data.get_klines("BTCUSDT", "4h", 0) == [[1, "2"]]
    assert download_data.get_klines("BTCUSDT", "4h", 0) == [[1, "2"]]
    # Lần 1: thử api.binance.com một lần rồi đổi; lần 2: đi thẳng địa chỉ dùng được.
    assert ["api.binance.com" in u for u in calls] == [True, False, False]
