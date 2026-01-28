from __future__ import annotations

from typing import Any, Dict
import pandas as pd


def _missingness(df: pd.DataFrame) -> Dict[str, float]:
    return (df.isna().mean().sort_values(ascending=False).round(4)).to_dict()


def build_quality_report(
    listings_raw: pd.DataFrame,
    tx_raw: pd.DataFrame,
    listings_clean: pd.DataFrame,
    tx_clean: pd.DataFrame,
    listing_images: pd.DataFrame
) -> Dict[str, Any]:
    report: Dict[str, Any] = {}

    report["row_counts"] = {
        "listings_raw": int(len(listings_raw)),
        "transactions_raw": int(len(tx_raw)),
        "listings_clean": int(len(listings_clean)),
        "transactions_clean": int(len(tx_clean)),
        "listing_images": int(len(listing_images)),
    }

    report["missingness"] = {
        "listings_clean": _missingness(listings_clean),
        "transactions_clean": _missingness(tx_clean),
        "listing_images": _missingness(listing_images),
    }

    # basic parsing error signals
    report["parsing"] = {
        "listings_price_missing": int(listings_clean["price_amount_usd"].isna().sum()),
        "listings_weight_missing": int(listings_clean["weight_kg"].isna().sum()),
        "listings_datetime_missing": int(listings_clean["created_at_utc"].isna().sum()),
        "tx_amount_missing": int(tx_clean["total_amount_usd"].isna().sum()),
        "tx_datetime_missing": int(tx_clean["purchased_at_utc"].isna().sum()),
    }

    report["images"] = {
        "status_counts": listing_images["download_status"].value_counts(dropna=False).to_dict(),
        "avg_bytes_ok": float(listing_images.loc[listing_images["download_status"]=="ok", "bytes"].mean() or 0),
        "avg_width_ok": float(listing_images.loc[listing_images["download_status"]=="ok", "width"].mean() or 0),
        "avg_height_ok": float(listing_images.loc[listing_images["download_status"]=="ok", "height"].mean() or 0),
    }

    return report


def write_summary_md(report: Dict[str, Any], out_path) -> None:
    lines = []
    rc = report["row_counts"]
    lines.append("# Summary")
    lines.append("")
    lines.append("## Row counts")
    for k, v in rc.items():
        lines.append(f"- **{k}**: {v}")
    lines.append("")
    lines.append("## Image statuses")
    for k, v in report["images"]["status_counts"].items():
        lines.append(f"- **{k}**: {v}")
    lines.append("")
    out_path.write_text("\n".join(lines))
