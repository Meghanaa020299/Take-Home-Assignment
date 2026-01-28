from src.images import _split_urls, _normalize_url
import re

def test_split_urls():
    assert _split_urls("a|b | c") == ["a","b","c"]
    assert _split_urls("") == []
    assert _split_urls(None) == []
    assert _split_urls("single") == ["single"]
    assert _split_urls("  ") == []

def test_normalize_url():
    assert _normalize_url("  https://x  ") == "https://x"
    assert _normalize_url("https://example.com") == "https://example.com"

def test_url_validation():
    # Test URL regex pattern
    url_re = re.compile(r"^https?://", re.IGNORECASE)
    assert url_re.match("http://example.com")
    assert url_re.match("https://example.com")
    assert url_re.match("HTTP://example.com")
    assert not url_re.match("htp://example.com")
    assert not url_re.match("ftp://example.com")
