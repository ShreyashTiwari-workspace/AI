from app.data.strike_debug import (
    _resolve_nifty_option,
    extract_option_details,
    format_debug_number,
)


def test_resolves_nifty_option_symbol() -> None:
    assert _resolve_nifty_option("NIFTY24APR24500CE", strike=None, option_type=None) == (24500.0, "CE")
    assert _resolve_nifty_option("NIFTY 24550 PE", strike=None, option_type=None) == (24550.0, "PE")


def test_ignores_other_nifty_indices_and_index_price() -> None:
    assert _resolve_nifty_option("BANKNIFTY24APR50000CE", strike=None, option_type=None) is None
    assert _resolve_nifty_option("FINNIFTY24APR22000PE", strike=None, option_type=None) is None
    assert _resolve_nifty_option("NIFTY-I", strike=None, option_type=None) is None


def test_extracts_any_option_details_for_data_verification() -> None:
    assert extract_option_details("BANKNIFTY24APR50000CE") == (50000.0, "CE")
    assert extract_option_details("NIFTY-I") is None
    assert format_debug_number(24500.0) == "24500"
    assert format_debug_number(120.25) == "120.25"
