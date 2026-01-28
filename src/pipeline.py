from __future__ import annotations

import argparse
from pathlib import Path
import json
from dataclasses import dataclass
from typing import Optional

import pandas as pd

from .parsers import parse_price_to_usd, parse_weight_to_kg, parse_datetime_utc, clean_text, normalize_city
from .images import build_listing_images_table, ImageDownloadConfig
from .reporting import build_quality_report, write_summary_md


@dataclass
class RunConfig:
    input_dir: Path
    output_dir: Path
    offline: bool = False
    download_images: bool = False


def load_raw(input_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    listings = pd.read_csv(input_dir / "listings.csv")
    transactions = pd.read_csv(input_dir / "transactions.csv")
    brand_ref = pd.read_csv(input_dir / "brand_reference.csv")
    city_ref = pd.read_csv(input_dir / "city_reference.csv")
    return listings, transactions, brand_ref, city_ref


def clean_listings(listings: pd.DataFrame, brand_ref: pd.DataFrame, city_ref: pd.DataFrame) -> pd.DataFrame:
    df = listings.copy()

    # ---- text normalization ----
    df["brand"] = df["brand"].astype("string").map(clean_text).str.strip().str.title()
    df["category"] = df["category"].astype("string").map(clean_text).str.strip().str.title()
    df["condition"] = df["condition"].astype("string").map(clean_text).str.strip().str.lower()
    df["description"] = df["description"].astype("string").map(clean_text)

    # ---- numeric normalization ----
    df[["price_amount_usd", "price_currency"]] = df["price"].apply(parse_price_to_usd).apply(pd.Series)
    df["weight_kg"] = df["weight"].apply(parse_weight_to_kg)

    # ---- datetime normalization ----
    df["created_at_utc"] = df["created_at"].apply(parse_datetime_utc)

    # ---- views normalization ----
    df["views_int"] = (
        df["views"]
        .astype("string")
        .str.replace(",", "", regex=False)
        .replace({"": None, "N/A": None})
        .astype("Float64")
        .astype("Int64")
    )

    # ---- enrichment ----
    df = df.merge(brand_ref, how="left", on="brand")
    df["city_canonical"] = df["city"].apply(lambda x: normalize_city(x, city_ref))

    # TODO: dedupe strategy
    df = df.drop_duplicates(subset=["listing_id"], keep="first")

    # keep a curated column set
    keep = [
        "listing_id","seller_id","brand","brand_tier","category","condition",
        "price","price_amount_usd","price_currency","weight","weight_kg",
        "created_at","created_at_utc","city","city_canonical","state",
        "description","image_urls","seller_rating","views","views_int"
    ]
    return df[keep]


def clean_transactions(transactions: pd.DataFrame) -> pd.DataFrame:
    df = transactions.copy()

    df["status"] = df["status"].astype("string").map(clean_text).str.strip().str.lower()
    df[["total_amount_usd","total_currency"]] = df["total_amount"].apply(parse_price_to_usd).apply(pd.Series)
    df["purchased_at_utc"] = df["purchased_at"].apply(parse_datetime_utc)

    # quantity normalization
    df["quantity_int"] = (
        df["quantity"]
        .astype("string")
        .str.strip()
        .replace({"": None, "N/A": None})
        .astype("Float64")
        .astype("Int64")
    )

    # TODO: dedupe strategy
    df = df.drop_duplicates(subset=["transaction_id"], keep="first")

    keep = [
        "transaction_id","listing_id","buyer_id","quantity","quantity_int",
        "total_amount","total_amount_usd","total_currency","purchased_at","purchased_at_utc",
        "status","promo_code"
    ]
    return df[keep]


def build_analytics_table(listings_clean: pd.DataFrame, tx_clean: pd.DataFrame) -> pd.DataFrame:
    joined = tx_clean.merge(listings_clean, how="left", on="listing_id", suffixes=("_txn","_listing"))
    # Example metric fields
    joined["gmv_usd"] = joined["total_amount_usd"].fillna(0) * joined["quantity_int"].fillna(1)
    return joined


def run(cfg: RunConfig) -> None:
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    (cfg.output_dir.parent / "reports").mkdir(parents=True, exist_ok=True)

    listings, transactions, brand_ref, city_ref = load_raw(cfg.input_dir)
    listings_clean = clean_listings(listings, brand_ref, city_ref)
    tx_clean = clean_transactions(transactions)
    analytics = build_analytics_table(listings_clean, tx_clean)

    listings_clean.to_parquet(cfg.output_dir / "listings_clean.parquet", index=False)
    tx_clean.to_parquet(cfg.output_dir / "transactions_clean.parquet", index=False)
    analytics.to_parquet(cfg.output_dir / "listings_transactions.parquet", index=False)

    # images child table
    img_cfg = ImageDownloadConfig(
        offline=cfg.offline or (not cfg.download_images),
        cache_dir=cfg.output_dir.parent / "image_cache",
        max_concurrency=8,
        timeout_seconds=10,
        max_retries=2,
    )
    listing_images = build_listing_images_table(listings_clean[["listing_id","image_urls"]], img_cfg)
    listing_images.to_parquet(cfg.output_dir / "listing_images.parquet", index=False)

    # reporting
    report = build_quality_report(listings, transactions, listings_clean, tx_clean, listing_images)
    (cfg.output_dir.parent / "reports" / "data_quality_report.json").write_text(json.dumps(report, indent=2))
    write_summary_md(report, cfg.output_dir.parent / "reports" / "summary.md")


def main(argv: Optional[list[str]] = None) -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--input_dir", type=Path, default=Path("data/raw"))
    p.add_argument("--output_dir", type=Path, default=Path("data/processed"))
    p.add_argument("--offline", action="store_true", help="Do not download images")
    p.add_argument("--download-images", action="store_true", help="Attempt image downloads")
    args = p.parse_args(argv)

    run(RunConfig(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        offline=args.offline,
        download_images=args.download_images
    ))


if __name__ == "__main__":
    main()
