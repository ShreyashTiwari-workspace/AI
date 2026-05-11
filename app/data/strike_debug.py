"""Low-noise debug logging for NIFTY option strikes."""
from __future__ import annotations

import re
import threading
import time
from typing import Optional

from app.utils.logging import get_logger

log = get_logger(__name__)

_EXCLUDED_NIFTY_PREFIXES = ("BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYIT")
_MAX_LINES_PER_WINDOW = 8
_WINDOW_SECONDS = 15.0

_state_lock = threading.Lock()
_window_started_at = 0.0
_window_count = 0
_window_keys: set[tuple[float, str]] = set()


def log_nifty_strike_debug(
    instrument: str,
    *,
    strike: Optional[float] = None,
    option_type: Optional[str] = None,
    ltp: Optional[float] = None,
) -> None:
    """Log NIFTY option strike details without spamming the terminal."""
    parsed = _resolve_nifty_option(instrument, strike=strike, option_type=option_type)
    if parsed is None:
        return

    parsed_strike, parsed_option_type = parsed
    if not _allow_debug_line(parsed_strike, parsed_option_type):
        return

    line = (
        "[STRIKE DEBUG] NIFTY | "
        f"Strike: {format_debug_number(parsed_strike)} | "
        f"Option Type: {parsed_option_type} | "
        f"LTP: {format_debug_number(ltp)}"
    )
    if log:
        log.debug(line)
    else:
        print(line)


def _resolve_nifty_option(
    instrument: str,
    *,
    strike: Optional[float],
    option_type: Optional[str],
) -> Optional[tuple[float, str]]:
    if not _is_nifty_symbol(instrument):
        return None

    if strike is not None and option_type:
        side = option_type.upper()
        if side in ("CE", "PE"):
            return float(strike), side
        return None

    return _parse_option_symbol(instrument)


def extract_option_details(instrument: str) -> Optional[tuple[float, str]]:
    """Return (strike, CE/PE) for any option-like symbol, else None."""
    return _parse_option_symbol(instrument)


def _is_nifty_symbol(instrument: str) -> bool:
    compact = re.sub(r"[^A-Z0-9]", "", (instrument or "").upper())
    if not compact.startswith("NIFTY"):
        return False
    return not compact.startswith(_EXCLUDED_NIFTY_PREFIXES)


def _parse_option_symbol(instrument: str) -> Optional[tuple[float, str]]:
    text = (instrument or "").upper()
    compact = re.sub(r"[^A-Z0-9]", "", text)
    patterns = (
        r"(?P<strike>\d{4,6})(?P<option_type>CE|PE)$",
        r"(?P<option_type>CE|PE)(?P<strike>\d{4,6})$",
        r"(?:^|[^0-9])(?P<strike>\d{4,6})[^A-Z0-9]*(?P<option_type>CE|PE)(?:$|[^A-Z0-9])",
        r"(?:^|[^A-Z0-9])(?P<option_type>CE|PE)[^0-9]*(?P<strike>\d{4,6})(?:$|[^0-9])",
    )
    for source in (compact, text):
        for pattern in patterns:
            match = re.search(pattern, source)
            if match:
                return float(match.group("strike")), match.group("option_type")
    return None


def _allow_debug_line(strike: float, option_type: str) -> bool:
    global _window_count, _window_started_at, _window_keys

    now = time.monotonic()
    key = (float(strike), option_type)
    with _state_lock:
        if now - _window_started_at > _WINDOW_SECONDS:
            _window_started_at = now
            _window_count = 0
            _window_keys = set()

        if key in _window_keys:
            return False
        if _window_count >= _MAX_LINES_PER_WINDOW:
            return False

        _window_keys.add(key)
        _window_count += 1
        return True


def format_debug_number(value) -> str:
    if value is None:
        return "None"
    number = float(value)
    return str(int(number)) if number.is_integer() else f"{number:.2f}"
