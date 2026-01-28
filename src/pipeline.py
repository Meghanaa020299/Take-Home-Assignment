from __future__ import annotations

import argparse
import logging
from pathlib import Path
import json
from dataclasses import dataclass
from typing import Optional

import pandas as pd

from .parsers import parse_price_to_usd, parse_weight_to_kg, parse_datetime_utc, clean_text, normalize_city
from .images import build_listing_images_table, ImageDownloadConfig
from .reporting import build_quality_report, write_summary_md

logger = logging.getLogger(__name__)


@dataclass
class RunConfig:
    input_dir: Path
    output_dir: Path
    offline: bool = False
    download_images: bool = False


def load_raw(input_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    # Explicit schema typing - no silent coercion
    listings_dtypes = {
        "listing_id": "string",
        "seller_id": "string",
        "brand": "string",
        "category": "string",
        "condition": "string",
        "price": "string",
        "weight": "string",
        "created_at": "string",
        "city": "string",
        "state": "string",
        "description": "string",
        "image_urls": "string",
        "seller_rating": "Float64",
        "views": "string"
    }
    tx_dtypes = {
        "transaction_id": "string",
        "listing_id": "string",
        "buyer_id": "string",
        "quantity": "string",
        "total_amount": "string",
        "purchased_at": "string",
        "status": "string",
        "promo_code": "string"
    }
    listings = pd.read_csv(input_dir / "listings.csv", dtype=listings_dtypes)
    transactions = pd.read_csv(input_dir / "transactions.csv", dtype=tx_dtypes)
    brand_ref = pd.read_csv(input_dir / "brand_reference.csv")
    city_ref = pd.read_csv(input_dir / "city_reference.csv")
    return listings, transactions, brand_ref, city_ref


def clean_listings(listings: pd.DataFrame, brand_ref: pd.DataFrame, city_ref: pd.DataFrame) -> pd.DataFrame:
    df = listings.copy()
    
    # Track original count for deduplication metrics
    original_count = len(df)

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

    # ---- deduplication strategy ----
    # Use listing_id as primary key; keep first occurrence
    # Justification: listing_id should be unique; duplicates likely from data collection errors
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

    # ---- deduplication strategy ----
    # Use transaction_id as primary key; keep first occurrence
    # Justification: transaction_id should be unique; duplicates likely from data sync issues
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
    logger.info(f"Starting pipeline: input={cfg.input_dir}, output={cfg.output_dir}, offline={cfg.offline}")
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    reports_dir = Path("reports")
    reports_dir.mkdir(parents=True, exist_ok=True)

    logger.info("Loading raw data...")
    listings, transactions, brand_ref, city_ref = load_raw(cfg.input_dir)
    logger.info(f"Loaded: {len(listings)} listings, {len(transactions)} transactions")
    
    logger.info("Cleaning listings...")
    listings_clean = clean_listings(listings, brand_ref, city_ref)
    logger.info(f"Cleaned listings: {len(listings_clean)} ({len(listings)-len(listings_clean)} duplicates removed)")
    
    logger.info("Cleaning transactions...")
    tx_clean = clean_transactions(transactions)
    logger.info(f"Cleaned transactions: {len(tx_clean)} ({len(transactions)-len(tx_clean)} duplicates removed)")
    
    logger.info("Building analytics table...")
    analytics = build_analytics_table(listings_clean, tx_clean)

    logger.info("Writing parquet files...")
    listings_clean.to_parquet(cfg.output_dir / "listings_clean.parquet", index=False)
    tx_clean.to_parquet(cfg.output_dir / "transactions_clean.parquet", index=False)
    analytics.to_parquet(cfg.output_dir / "listings_transactions.parquet", index=False)

    # images child table
    logger.info("Processing images...")
    img_cfg = ImageDownloadConfig(
        offline=cfg.offline or (not cfg.download_images),
        cache_dir=Path("image_cache"),
        max_concurrency=8,
        timeout_seconds=10,
        max_retries=2,
    )
    listing_images = build_listing_images_table(listings_clean[["listing_id","image_urls"]], img_cfg)
    listing_images.to_parquet(cfg.output_dir / "listing_images.parquet", index=False)
    logger.info(f"Processed {len(listing_images)} image URLs")

    # reporting
    logger.info("Generating quality reports...")
    report = build_quality_report(listings, transactions, listings_clean, tx_clean, listing_images)
    (reports_dir / "data_quality_report.json").write_text(json.dumps(report, indent=2))
    write_summary_md(report, reports_dir / "summary.md")
    logger.info("Pipeline complete!")


def main(argv: Optional[list[str]] = None) -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--input_dir", type=Path, default=Path("data/raw"))
    p.add_argument("--output_dir", type=Path, default=Path("data/processed"))
    p.add_argument("--offline", action="store_true", help="Do not download images")
    p.add_argument("--download-images", action="store_true", help="Attempt image downloads")
    p.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    args = p.parse_args(argv)

    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    run(RunConfig(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        offline=args.offline,
        download_images=args.download_images
    ))


if __name__ == "__main__":
    main()
