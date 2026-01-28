from __future__ import annotations

import re
from typing import Any, Optional, Tuple
from dateutil import parser as dtparser
import pandas as pd


_CURRENCY_PATTERNS = [
    (re.compile(r"^\s*\$\s*(\d+(?:\.\d+)?)\s*$"), "USD"),
    (re.compile(r"^\s*US\$\s*(\d+(?:\.\d+)?)\s*$", re.IGNORECASE), "USD"),
    (re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(USD)\s*$", re.IGNORECASE), "USD"),
    (re.compile(r"^\s*(EUR)\s*(\d+(?:\.\d+)?)\s*$", re.IGNORECASE), "EUR"),
    (re.compile(r"^\s*(GBP)\s*(\d+(?:\.\d+)?)\s*$", re.IGNORECASE), "GBP"),
    (re.compile(r"^\s*(INR)\s*(\d+(?:\.\d+)?)\s*$", re.IGNORECASE), "INR"),
    (re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(EUR)\s*$", re.IGNORECASE), "EUR"),
    (re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(GBP)\s*$", re.IGNORECASE), "GBP"),
    (re.compile(r"^\s*(\d+(?:\.\d+)?)\s*(INR)\s*$", re.IGNORECASE), "INR"),
]

_HTML_TAG_RE = re.compile(r"<[^>]+>")


def clean_text(x: Any) -> str:
    if x is None:
        return ""
    s = str(x)
    s = _HTML_TAG_RE.sub("", s)
    s = s.replace("\u00a0", " ")
    return s


def parse_price_to_usd(x: Any) -> Tuple[Optional[float], Optional[str]]:
    """Parse messy price strings into (amount_usd, currency_code).

    For this exercise, you may assume 1:1 conversion to USD, but preserve detected currency code.
    """
    if x is None:
        return None, None
    s = str(x).strip()
    if s == "" or s.upper() == "N/A":
        return None, None

    for pat, currency in _CURRENCY_PATTERNS:
        m = pat.match(s)
        if m:
            # patterns differ in capture groups
            nums = [g for g in m.groups() if g and re.match(r"^\d", g)]
            if not nums:
                continue
            return float(nums[0]), currency

    # fallback: extract first number
    m = re.search(r"(\d+(?:\.\d+)?)", s)
    if m:
        return float(m.group(1)), None
    return None, None


def parse_weight_to_kg(x: Any) -> Optional[float]:
    if x is None:
        return None
    s = str(x).strip()
    if s == "" or s.upper() == "N/A":
        return None

    # normalize
    s = s.replace(" ", "")
    m = re.match(r"^(\d+(?:\.\d+)?)(kg|KG)$", s)
    if m:
        return float(m.group(1))
    m = re.match(r"^(\d+(?:\.\d+)?)(g)$", s, re.IGNORECASE)
    if m:
        return float(m.group(1)) / 1000.0
    m = re.match(r"^(\d+(?:\.\d+)?)(lb|lbs)$", s, re.IGNORECASE)
    if m:
        return float(m.group(1)) * 0.453592

    # numeric without unit -> treat as kg? (decide and document)
    try:
        return float(s)
    except ValueError:
        return None


def parse_datetime_utc(x: Any) -> pd.Timestamp:
    if x is None or str(x).strip() in ("", "N/A"):
        return pd.NaT
    try:
        dt = dtparser.parse(str(x))
        if dt.tzinfo is None:
            # treat naive as UTC
            return pd.Timestamp(dt, tz="UTC")
        return pd.Timestamp(dt).tz_convert("UTC")
    except Exception:
        return pd.NaT


def normalize_city(x: Any, city_ref_df: pd.DataFrame) -> Optional[str]:
    if x is None:
        return None
    s = str(x).strip()
    if s == "" or s.upper() == "N/A":
        return None
    # build mapping each call is fine for starter; optimize later
    mapping = dict(zip(city_ref_df["city_raw"].astype(str), city_ref_df["city_canonical"].astype(str)))
    return mapping.get(s, s.title())
