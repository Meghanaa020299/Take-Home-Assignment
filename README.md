# Take-home assignment: Data Cleaning, Normalization, and Image-URL Processing (Senior Data Scientist / 10+ yrs)

## Context
You are given messy marketplace data from multiple sources. Your job is to build a **reproducible Python pipeline** that:
1) cleans and normalizes tabular data,
2) validates data quality with explicit rules,
3) processes **image URLs** robustly (download/inspect, handle errors, produce metadata),
4) produces clean, analytics-ready outputs and a brief quality report.

This assignment is intentionally *engineering-heavy*.

---

## Data
You are provided:
- `data/raw/listings.csv` (product listings with messy price/weight, text, and `image_urls`)
- `data/raw/transactions.csv` (purchases and statuses)
- `data/raw/brand_reference.csv` (brand enrichment)
- `data/raw/city_reference.csv` (canonical city mapping)

`image_urls` may contain:
- a single URL
- multiple URLs separated by `|` (pipe)
- blank / null
- malformed schemes (`htp://...`)
- URLs that may 404 or time out

> Note: Image downloading requires internet access. Your solution must also support an **offline mode** (skip downloading; still parse URLs and emit null metadata).

---

## Requirements
### Part A — Tabular cleaning & normalization
Build a pipeline that produces:
- `data/processed/listings_clean.parquet`
- `data/processed/transactions_clean.parquet`
- `data/processed/listings_transactions.parquet` (joined / analytics table)
- `reports/data_quality_report.json` + a short `reports/summary.md`

You must implement and document **deterministic** cleaning rules including (at minimum):
1. **Schema typing** with explicit dtypes (no silent coercion)
2. **Price normalization** to:
   - `price_amount_usd` (float)
   - `price_currency` (3-letter code if available)
   - Implement currency parsing for values like `$12.34`, `12.34 usd`, `EUR 9.99`, etc.
   - You may assume 1:1 conversion to USD for this exercise, but preserve original currency in a column.
3. **Weight normalization** to `weight_kg` (float) supporting values like:
   - `"1.2 kg"`, `"1200g"`, `"2lb"`, `"2 lbs"`, `"KG"` casing, etc.
4. **Datetime normalization**: parse multiple formats into UTC `datetime64[ns, UTC]`
5. **Text normalization**:
   - trim whitespace
   - canonicalize `brand`, `category`, `condition`, `status`
   - remove simple HTML tags from `description`
6. **Deduplication** strategy:
   - duplicates exist in both tables; define and justify dedupe keys
7. **Enrichment**:
   - map `city` using `city_reference.csv`
   - join `brand_tier`
8. **Metrics**:
   - compute data-quality metrics (missingness, duplicates removed, invalid values, parsing error counts)
   - compute business metrics (e.g., GMV by day/status, top brands, conversion: transactions/views)

### Part B — Image URL processing
For each listing, parse `image_urls` into a **child table** like:
- `data/processed/listing_images.parquet`

Required fields:
- `listing_id`
- `image_index` (0..n-1)
- `image_url_raw`
- `image_url_normalized` (trim, validate scheme, etc.)
- `download_status` (ok / skipped_offline / invalid_url / http_error / timeout / other_error)
- `http_status` (nullable)
- `content_type` (nullable)
- `bytes` (nullable)
- `width`, `height` (nullable)
- `sha256` (nullable; hash of bytes when downloaded)
- `phash` (optional but encouraged)

Rules:
- Implement retry + timeout logic.
- Use caching on disk so reruns don’t re-download the same URL.
- Be respectful (limit concurrency, e.g., max 8 in flight).
- If an image cannot be downloaded, still produce a row with error details.

### Part C — Software quality
- Provide a **CLI entry point**:
  - `python -m src.pipeline --input_dir data/raw --output_dir data/processed --offline`
  - `python -m src.pipeline --input_dir data/raw --output_dir data/processed --download-images`
- Provide unit tests for:
  - price parsing
  - weight parsing
  - datetime parsing
  - URL parsing/validation
- Code must be formatted and readable; include type hints for core functions.

---

## Constraints
- Use Python 3.10+.
- You may use: pandas (or polars), numpy, pydantic, requests/aiohttp, Pillow, pyarrow, pytest, rich/loguru.
- Do **not** use paid APIs or external databases.
- Timebox: ~6–10 hours (aim for completeness over perfection).

---

## Deliverables
Submit a zip or repo containing:
- source code
- instructions to run (`README` updates OK)
- generated outputs (at least reports; processed datasets optional if large)
- brief notes in `reports/summary.md` explaining tradeoffs and assumptions

---

## Evaluation rubric (100)
1. Correctness of parsing/normalization (30)
2. Robust image handling (25)
3. Data validation + quality reporting (20)
4. Code quality, tests, reproducibility (15)
5. Performance considerations (10)

---

## Bonus (optional)
- Incremental runs (only process new/changed files)
- Parallelism that is safe + configurable
- Great error taxonomy and observability (structured logs)
- Dedupe images by hash / perceptual hash
