"""Terminal-friendly market data verification logging."""
from __future__ import annotations

import threading
import time
from datetime import datetime
from typing import Optional

from app.data.strike_debug import extract_option_details, format_debug_number
from app.utils.logging import get_logger

log = get_logger(__name__)

_MAX_LINES_PER_WINDOW = 20
_WINDOW_SECONDS = 15.0

_state_lock = threading.Lock()
_window_started_at = 0.0
_window_count = 0


def log_candle_data_verify(row: dict) -> None:
    """Log symbol/timeframe/timestamp/strike/OHLCV for API data checks."""
    if not _allow_debug_line():
        return

    instrument = str(row.get("instrument") or "")
    option_details = extract_option_details(instrument)
    strike = option_details[0] if option_details else None

    line = (
        "[DATA VERIFY] "
        f"Symbol: {instrument} | "
        f"Timeframe: {row.get('timeframe')} | "
        f"Timestamp: {_fmt_ts(row.get('ts'))} | "
        f"Strike: {format_debug_number(strike)} | "
        f"O: {format_debug_number(row.get('open'))} | "
        f"H: {format_debug_number(row.get('high'))} | "
        f"L: {format_debug_number(row.get('low'))} | "
        f"C: {format_debug_number(row.get('close'))} | "
        f"V: {format_debug_number(row.get('volume'))}"
    )
    if log:
        log.debug(line)
    else:
        print(line)


def _allow_debug_line() -> bool:
    global _window_count, _window_started_at

    now = time.monotonic()
    with _state_lock:
        if now - _window_started_at > _WINDOW_SECONDS:
            _window_started_at = now
            _window_count = 0

        if _window_count >= _MAX_LINES_PER_WINDOW:
            return False

        _window_count += 1
        return True


def _fmt_ts(value) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    if value is None:
        return "None"
    return str(value)
