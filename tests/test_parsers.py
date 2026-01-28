import pandas as pd
from src.parsers import parse_price_to_usd, parse_weight_to_kg, parse_datetime_utc

def test_parse_price():
    assert parse_price_to_usd("$12.34")[0] == 12.34
    assert parse_price_to_usd("12.34 usd")[1] == "USD"
    assert parse_price_to_usd("EUR 9.99")[1] == "EUR"
    assert parse_price_to_usd("9.99 EUR")[1] == "EUR"
    assert parse_price_to_usd("GBP 50.00")[1] == "GBP"
    assert parse_price_to_usd("50.00 GBP")[1] == "GBP"
    assert parse_price_to_usd("INR 100.50")[1] == "INR"
    assert parse_price_to_usd("100.50 INR")[1] == "INR"
    assert parse_price_to_usd("US$25.99")[0] == 25.99
    assert parse_price_to_usd(None) == (None, None)
    assert parse_price_to_usd("") == (None, None)
    assert parse_price_to_usd("N/A") == (None, None)

def test_parse_weight():
    assert abs(parse_weight_to_kg("1000g") - 1.0) < 1e-6
    assert abs(parse_weight_to_kg("1.5 kg") - 1.5) < 1e-6
    assert abs(parse_weight_to_kg("2lb") - 0.907184) < 1e-6
    assert abs(parse_weight_to_kg("2 lbs") - 0.907184) < 1e-6
    assert abs(parse_weight_to_kg("2.5 KG") - 2.5) < 1e-6
    assert parse_weight_to_kg(None) is None
    assert parse_weight_to_kg("") is None
    assert parse_weight_to_kg("N/A") is None

def test_parse_datetime():
    ts = parse_datetime_utc("2024-01-02")
    assert isinstance(ts, pd.Timestamp)
    assert str(ts.tz) == "UTC"
    
    ts2 = parse_datetime_utc("2024-01-02T10:30:00Z")
    assert isinstance(ts2, pd.Timestamp)
    assert str(ts2.tz) == "UTC"
    
    ts3 = parse_datetime_utc("Jan 15, 2024")
    assert isinstance(ts3, pd.Timestamp)
    
    assert pd.isna(parse_datetime_utc(None))
    assert pd.isna(parse_datetime_utc(""))
    assert pd.isna(parse_datetime_utc("N/A"))
