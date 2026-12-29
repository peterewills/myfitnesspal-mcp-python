"""Unit tests for reading body measurements from the paged v2 endpoint."""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from mfp_mcp import server  # noqa: E402


class _Resp:
    status_code = 200

    def __init__(self, body):
        self._body = body

    def json(self):
        return self._body


class _FakeClient:
    """Serves items newest first, two per page, ignoring date filters like MFP does."""

    access_token = "t"
    user_id = "u"

    def __init__(self, items):
        self.session = self
        self.offsets = []
        self._items = items

    def get(self, url, params=None, headers=None, timeout=None):
        offset = params["offset"]
        self.offsets.append(offset)
        page = self._items[offset:offset + 2]
        return _Resp({"items": page, "has_more": offset + 2 < len(self._items)})


def _item(day, value):
    return {"type": "Weight", "date": day, "value": value, "unit": "pounds"}


ITEMS = [
    _item("2026-03-05", 160),
    _item("2026-03-04", 161),
    _item("2026-03-04", 199),
    _item("2026-03-03", 162),
    _item("2026-03-01", 163),
    _item("2026-02-01", 170),
    _item("2026-01-01", 175),
]


def test_reads_past_the_first_page_and_returns_oldest_first():
    client = _FakeClient(ITEMS)
    data = server.get_measurements_v2(client, "Weight", date(2026, 1, 1), date(2026, 3, 4))
    assert list(data["values"]) == ["2026-01-01", "2026-02-01", "2026-03-01", "2026-03-03", "2026-03-04"]
    assert data["values"]["2026-03-04"] == 161  # newest entry for the date wins
    assert data["unit"] == "pounds"
    assert data["summary"]["change"] == -14
    assert client.offsets == [0, 2, 4, 6]


def test_stops_paging_once_older_than_start():
    client = _FakeClient(ITEMS)
    data = server.get_measurements_v2(client, "Weight", date(2026, 3, 3), date(2026, 3, 5))
    assert data["count"] == 3
    assert client.offsets == [0, 2, 4]


def test_empty_range_has_no_summary():
    data = server.get_measurements_v2(_FakeClient([]), "Weight", date(2026, 1, 1), date(2026, 1, 2))
    assert data["count"] == 0 and "summary" not in data
