from src.images import _split_urls, _normalize_url

def test_split_urls():
    assert _split_urls("a|b | c") == ["a","b","c"]
    assert _split_urls("") == []

def test_normalize_url():
    assert _normalize_url("  https://x  ") == "https://x"
