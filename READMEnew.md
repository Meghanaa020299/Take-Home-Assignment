# Take-home assignment: Data Cleaning, Normalization, and Image-URL Processing

## Setup

### Requirements
- Python 3.10+
- Dependencies listed in `requirements.txt`

### Installation
```bash
# Install dependencies
pip install -r requirements.txt
```

---

## Running the Pipeline

### Basic Usage

**Offline mode** (no image downloads, just URL parsing):
```bash
python -m src.pipeline --input_dir data/raw --output_dir data/processed --offline
```

**With image downloads**:
```bash
python -m src.pipeline --input_dir data/raw --output_dir data/processed --download-images
```

### Command-Line Options
- `--input_dir`: Directory containing raw CSV files (default: `data/raw`)
- `--output_dir`: Directory for processed outputs (default: `data/processed`)
- `--offline`: Skip image downloads (still parses URLs)
- `--download-images`: Enable image downloading with caching

---

## Running Tests

```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_parsers.py
pytest tests/test_images.py

# Run with verbose output
pytest -v tests/
```

---

## Output Files

The pipeline generates:

### Processed Data
- `data/processed/listings_clean.parquet` - Cleaned listings with normalized fields
- `data/processed/transactions_clean.parquet` - Cleaned transactions
- `data/processed/listings_transactions.parquet` - Joined analytics table
- `data/processed/listing_images.parquet` - Image metadata with download status

### Reports
- `reports/data_quality_report.json` - Comprehensive quality metrics
- `reports/summary.md` - Human-readable summary

### Cache
- `image_cache/` - Downloaded images and metadata (created when `--download-images` is used)

---

## Implementation Details

### Part A — Tabular Cleaning & Normalization

**Schema Typing**: Explicit dtypes with no silent coercion

**Price Normalization**:
- Parses formats: `$12.34`, `12.34 USD`, `EUR 9.99`, `9.99 EUR`, `US$25.99`, etc.
- Outputs: `price_amount_usd` (float), `price_currency` (3-letter code)
- Assumes 1:1 conversion for simplicity

**Weight Normalization**:
- Parses: `1.2 kg`, `1200g`, `2lb`, `2 lbs`, case-insensitive
- Outputs: `weight_kg` (float)
- Conversions: 1 lb = 0.453592 kg, 1000g = 1 kg

**Datetime Normalization**:
- Parses multiple formats using `dateutil.parser`
- Outputs: `datetime64[ns, UTC]`
- Treats naive datetimes as UTC

**Text Normalization**:
- Trims whitespace
- Removes HTML tags from descriptions
- Canonicalizes brand (Title Case), category (Title Case), condition (lowercase), status (lowercase)

**Deduplication**:
- **Listings**: Uses `listing_id` as primary key, keeps first occurrence
- **Transactions**: Uses `transaction_id` as primary key, keeps first occurrence
- Justification: IDs should be unique; duplicates likely from data sync/collection errors

**Enrichment**:
- Maps cities using `city_reference.csv`
- Joins brand tier from `brand_reference.csv`

### Part B — Image URL Processing

**Features**:
- Splits pipe-separated URLs
- Validates URL schemes (http/https)
- Downloads with retry logic (configurable retries + timeout)
- Disk caching to avoid redundant downloads
- Extracts image dimensions using PIL
- Computes SHA256 hash of image bytes
- Respects concurrency limits (max 8 concurrent, sequential implementation)

**Output Fields**:
- `listing_id`, `image_index`, `image_url_raw`, `image_url_normalized`
- `download_status`: ok / skipped_offline / invalid_url / http_error / timeout / other_error
- `http_status`, `content_type`, `bytes`, `width`, `height`, `sha256`

**Error Handling**:
- Invalid URLs produce rows with error details
- HTTP errors (4xx, 5xx) logged with status code
- Timeouts and network errors captured

### Part C — Software Quality

**CLI Entry Point**: `python -m src.pipeline` with configurable options

**Unit Tests**:
- Price parsing (multiple currencies and formats)
- Weight parsing (kg, g, lb, lbs)
- Datetime parsing (multiple formats)
- URL parsing and validation

**Code Quality**:
- Type hints on core functions
- Modular design (parsers, images, reporting, pipeline)
- Readable with clear separation of concerns

---

## Architecture

```
src/
├── __init__.py
├── pipeline.py      # Main orchestration
├── parsers.py       # Price, weight, datetime, text parsing
├── images.py        # Image URL processing and downloading
└── reporting.py     # Quality metrics and report generation

tests/
├── test_parsers.py  # Parser unit tests
└── test_images.py   # Image processing tests

data/
├── raw/             # Input CSV files
└── processed/       # Output parquet files

reports/             # Quality reports
```

---

## Assumptions & Tradeoffs

1. **Currency Conversion**: All currencies converted to USD at 1:1 for simplicity (real implementation would use exchange rates)
2. **Deduplication**: Primary key-based deduplication (listing_id, transaction_id) keeping first occurrence
3. **Missing Values**: Preserved as NULL rather than imputing to maintain data integrity
4. **Image Caching**: Downloaded images cached locally by URL hash to avoid redundant network calls
5. **Offline Mode**: When enabled, skips downloads but still parses and validates URLs
6. **Concurrency**: Sequential implementation with configurable limit (could be enhanced with asyncio)
7. **Error Taxonomy**: Structured error types for observability (invalid_url, http_error, timeout, other_error)

---

## Performance Considerations

- **Caching**: Image downloads cached on disk, keyed by URL hash
- **Incremental Processing**: Cache enables incremental runs (only new URLs downloaded)
- **Memory Efficiency**: Uses pandas with explicit dtypes; parquet for compressed storage
- **Parallelism**: Sequential image processing (could be enhanced with concurrent.futures or asyncio)
