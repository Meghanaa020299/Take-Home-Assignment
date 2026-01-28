import pandas as pd
from src.parsers import parse_price_to_usd, parse_weight_to_kg, parse_datetime_utc

def test_parse_price():
    assert parse_price_to_usd("$12.34")[0] == 12.34
    assert parse_price_to_usd("12.34 usd")[1] == "USD"
    assert parse_price_to_usd("EUR 9.99")[1] == "EUR"
    assert parse_price_to_usd(None) == (None, None)

def test_parse_weight():
    assert abs(parse_weight_to_kg("1000g") - 1.0) < 1e-6
    assert abs(parse_weight_to_kg("2lb") - 0.90718474) < 1e-6
    assert parse_weight_to_kg(None) is None

def test_parse_datetime():
    ts = parse_datetime_utc("2024-01-02")
    assert isinstance(ts, pd.Timestamp)
    assert str(ts.tz) == "UTC"
