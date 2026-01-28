# Usage Examples

## Quick Start

### 1. Offline Mode (No Image Downloads)
This is the fastest way to process the data without making network calls:

```bash
python3 -m src.pipeline --input_dir data/raw --output_dir data/processed --offline
```

**What it does:**
- Cleans and normalizes all tabular data
- Parses and validates image URLs
- Generates quality reports
- Does NOT download images

**Output:**
- `data/processed/listings_clean.parquet`
- `data/processed/transactions_clean.parquet`
- `data/processed/listings_transactions.parquet`
- `data/processed/listing_images.parquet` (with `download_status: skipped_offline`)
- `data/reports/data_quality_report.json`
- `data/reports/summary.md`

---

### 2. With Image Downloads
This downloads and processes images (requires internet):

```bash
python3 -m src.pipeline --input_dir data/raw --output_dir data/processed --download-images
```

**What it does:**
- Everything from offline mode, PLUS:
- Downloads images from valid URLs
- Extracts image dimensions (width, height)
- Computes SHA256 hashes
- Caches downloads to avoid redundant network calls
- Handles errors gracefully (timeouts, 404s, etc.)

**Output:**
- Same as offline mode, but `listing_images.parquet` includes:
  - `download_status: ok` for successful downloads
  - `width`, `height`, `bytes`, `sha256` for downloaded images
  - Error details for failed downloads
- `image_cache/` directory with cached images

---

## Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test modules
pytest tests/test_parsers.py -v
pytest tests/test_images.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html
```

---

## Inspecting Outputs

### View Summary Report
```bash
cat data/reports/summary.md
```

### View JSON Report
```bash
python3 -c "import json; print(json.dumps(json.load(open('data/reports/data_quality_report.json')), indent=2))"
```

### Inspect Parquet Files
```python
import pandas as pd

# Load cleaned listings
listings = pd.read_parquet('data/processed/listings_clean.parquet')
print(listings.head())
print(listings.info())

# Load image metadata
images = pd.read_parquet('data/processed/listing_images.parquet')
print(images['download_status'].value_counts())

# Load analytics table
analytics = pd.read_parquet('data/processed/listings_transactions.parquet')
print(f"Total GMV: ${analytics['gmv_usd'].sum():,.2f}")
```

---

## Example Queries

### Find listings with missing prices
```python
import pandas as pd
listings = pd.read_parquet('data/processed/listings_clean.parquet')
missing_prices = listings[listings['price_amount_usd'].isna()]
print(f"Listings with missing prices: {len(missing_prices)}")
```

### Analyze GMV by brand tier
```python
import pandas as pd
analytics = pd.read_parquet('data/processed/listings_transactions.parquet')
gmv_by_tier = analytics.groupby('brand_tier')['gmv_usd'].sum().sort_values(ascending=False)
print(gmv_by_tier)
```

### Check image download success rate
```python
import pandas as pd
images = pd.read_parquet('data/processed/listing_images.parquet')
success_rate = (images['download_status'] == 'ok').mean() * 100
print(f"Image download success rate: {success_rate:.1f}%")
```

---

## Incremental Runs

The pipeline supports incremental runs through image caching:

1. **First run** (with `--download-images`):
   - Downloads all images
   - Caches them in `image_cache/`

2. **Subsequent runs**:
   - Reuses cached images
   - Only downloads new/changed URLs
   - Much faster!

To force re-download:
```bash
rm -rf image_cache/
python3 -m src.pipeline --download-images
```

---

## Troubleshooting

### Issue: Tests fail with import errors
**Solution:** Make sure you're in the project root directory and dependencies are installed:
```bash
pip install -r requirements.txt
pytest tests/
```

### Issue: Pipeline fails with "file not found"
**Solution:** Ensure you're running from the project root and data files exist:
```bash
ls data/raw/
# Should show: listings.csv, transactions.csv, brand_reference.csv, city_reference.csv
```

### Issue: Image downloads are slow
**Solution:** Use offline mode for faster processing:
```bash
python3 -m src.pipeline --offline
```

### Issue: Out of memory
**Solution:** The pipeline uses pandas with explicit dtypes and parquet compression, but for very large datasets, consider:
- Processing in chunks
- Using polars instead of pandas
- Increasing available RAM
