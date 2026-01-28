from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Dict, List, Tuple

import pandas as pd
import requests
from PIL import Image
from io import BytesIO
from tqdm import tqdm


_URL_RE = re.compile(r"^https?://", re.IGNORECASE)


@dataclass
class ImageDownloadConfig:
    offline: bool
    cache_dir: Path
    max_concurrency: int = 8  # placeholder for async version
    timeout_seconds: int = 10
    max_retries: int = 2


def _split_urls(image_urls: Any) -> List[str]:
    if image_urls is None:
        return []
    s = str(image_urls).strip()
    if not s:
        return []
    parts = [p.strip() for p in s.split("|")]
    return [p for p in parts if p]


def _normalize_url(u: str) -> str:
    return u.strip()


def _url_cache_key(url: str) -> str:
    return hashlib.sha256(url.encode("utf-8")).hexdigest()


def _download_one(url: str, cfg: ImageDownloadConfig) -> Tuple[str, Optional[int], Optional[str], Optional[bytes], str]:
    """Returns (status, http_status, content_type, bytes, error_message)."""
    if not _URL_RE.match(url):
        return "invalid_url", None, None, None, "URL must start with http/https"

    cfg.cache_dir.mkdir(parents=True, exist_ok=True)
    key = _url_cache_key(url)
    cache_path = cfg.cache_dir / f"{key}.bin"
    meta_path = cfg.cache_dir / f"{key}.json"

    if cache_path.exists() and meta_path.exists():
        # load cached bytes
        b = cache_path.read_bytes()
        meta = pd.read_json(meta_path, typ="series").to_dict()
        return "ok", int(meta.get("http_status", 200)), meta.get("content_type"), b, ""

    if cfg.offline:
        return "skipped_offline", None, None, None, "offline mode"

    last_err = ""
    for attempt in range(cfg.max_retries + 1):
        try:
            r = requests.get(url, timeout=cfg.timeout_seconds, stream=True, headers={"User-Agent": "take-home-assignment/1.0"})
            http_status = r.status_code
            content_type = r.headers.get("Content-Type")
            if http_status >= 400:
                return "http_error", http_status, content_type, None, f"HTTP {http_status}"
            b = r.content
            cache_path.write_bytes(b)
            meta = {"http_status": http_status, "content_type": content_type, "bytes": len(b)}
            pd.Series(meta).to_json(meta_path)
            return "ok", http_status, content_type, b, ""
        except requests.exceptions.Timeout:
            last_err = "timeout"
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
    return "other_error", None, None, None, last_err


def build_listing_images_table(listings_subset: pd.DataFrame, cfg: ImageDownloadConfig) -> pd.DataFrame:
    rows: List[Dict[str, Any]] = []
    for _, r in tqdm(listings_subset.iterrows(), total=len(listings_subset), desc="images"):
        listing_id = r["listing_id"]
        urls = _split_urls(r.get("image_urls"))
        if not urls:
            rows.append({
                "listing_id": listing_id,
                "image_index": 0,
                "image_url_raw": None,
                "image_url_normalized": None,
                "download_status": "no_url",
                "http_status": None,
                "content_type": None,
                "bytes": None,
                "width": None,
                "height": None,
                "sha256": None,
                "error": "no image_urls"
            })
            continue

        for idx, u in enumerate(urls):
            un = _normalize_url(u)
            status, http_status, content_type, b, err = _download_one(un, cfg)
            width = height = None
            sha256 = None
            nbytes = None
            if b:
                nbytes = len(b)
                sha256 = hashlib.sha256(b).hexdigest()
                try:
                    im = Image.open(BytesIO(b))
                    width, height = im.size
                except Exception as e:
                    status = "other_error" if status == "ok" else status
                    err = err or f"PIL_error: {e}"

            rows.append({
                "listing_id": listing_id,
                "image_index": idx,
                "image_url_raw": u,
                "image_url_normalized": un,
                "download_status": status,
                "http_status": http_status,
                "content_type": content_type,
                "bytes": nbytes,
                "width": width,
                "height": height,
                "sha256": sha256,
                "error": err if err else None
            })
    return pd.DataFrame(rows)
