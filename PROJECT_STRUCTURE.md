# Project Structure

```
data_scientist_take_home/
├── README.md                          # Main documentation with setup and usage
├── USAGE_EXAMPLES.md                  # Detailed usage examples and queries
├── SOLUTION_NOTES.md                  # Design decisions and implementation notes
├── PROJECT_STRUCTURE.md               # This file
│
├── requirements.txt                   # Python dependencies
├── pyproject.toml                     # Project metadata
│
├── src/                               # Source code
│   ├── __init__.py
│   ├── pipeline.py                    # Main orchestration and CLI
│   ├── parsers.py                     # Price, weight, datetime, text parsing
│   ├── images.py                      # Image URL processing and downloading
│   └── reporting.py                   # Quality metrics and report generation
│
├── tests/                             # Unit tests
│   ├── test_parsers.py                # Parser tests (price, weight, datetime)
│   └── test_images.py                 # Image processing tests (URL parsing)
│
├── data/
│   ├── raw/                           # Input data (provided)
│   │   ├── listings.csv               # Product listings (1,200 rows)
│   │   ├── transactions.csv           # Purchase transactions (2,228 rows)
│   │   ├── brand_reference.csv        # Brand tier mapping
│   │   └── city_reference.csv         # City name canonicalization
│   │
│   ├── processed/                     # Output data (generated)
│   │   ├── listings_clean.parquet     # Cleaned listings (1,190 rows)
│   │   ├── transactions_clean.parquet # Cleaned transactions (2,200 rows)
│   │   ├── listings_transactions.parquet  # Joined analytics table
│   │   └── listing_images.parquet     # Image metadata (1,339 rows)
│   │
│   └── reports/                       # Quality reports (generated)
│       ├── data_quality_report.json   # Comprehensive metrics (JSON)
│       └── summary.md                 # Human-readable summary
│
└── image_cache/                       # Image download cache (created when --download-images used)
    ├── <hash>.bin                     # Cached image bytes
    └── <hash>.json                    # Cached image metadata
```

---

## File Descriptions

### Documentation
- **README.md**: Main entry point with setup instructions, usage, and implementation details
- **USAGE_EXAMPLES.md**: Practical examples for running the pipeline and querying data
- **SOLUTION_NOTES.md**: Design decisions, implementation highlights, and production readiness
- **PROJECT_STRUCTURE.md**: This file - project organization overview

### Source Code
- **src/pipeline.py**: Main orchestration logic, CLI interface, data loading, and workflow
- **src/parsers.py**: Pure functions for parsing messy data (prices, weights, dates, text)
- **src/images.py**: Image URL processing with download, caching, and error handling
- **src/reporting.py**: Quality metrics computation and report generation

### Tests
- **tests/test_parsers.py**: Unit tests for price, weight, and datetime parsing
- **tests/test_images.py**: Unit tests for URL splitting, normalization, and validation

### Data Files

#### Input (data/raw/)
- **listings.csv**: Product listings with messy price/weight/text and image URLs
- **transactions.csv**: Purchase transactions with status and amounts
- **brand_reference.csv**: Brand to tier mapping (premium/mid/budget)
- **city_reference.csv**: City name canonicalization (e.g., "nyc" → "New York")

#### Output (data/processed/)
- **listings_clean.parquet**: Cleaned listings with normalized fields
  - Columns: listing_id, seller_id, brand, brand_tier, category, condition, price_amount_usd, price_currency, weight_kg, created_at_utc, city_canonical, etc.
- **transactions_clean.parquet**: Cleaned transactions
  - Columns: transaction_id, listing_id, buyer_id, quantity_int, total_amount_usd, total_currency, purchased_at_utc, status, promo_code
- **listings_transactions.parquet**: Joined analytics table
  - All columns from both tables plus computed metrics (e.g., gmv_usd)
- **listing_images.parquet**: Image metadata with download status
  - Columns: listing_id, image_index, image_url_raw, image_url_normalized, download_status, http_status, content_type, bytes, width, height, sha256

#### Reports (data/reports/)
- **data_quality_report.json**: Comprehensive quality metrics in JSON format
  - Row counts, missingness, parsing errors, image statistics, business metrics
- **summary.md**: Human-readable summary report
  - Key metrics, deduplication stats, assumptions, and tradeoffs

---

## Key Features

### Modular Design
- Separation of concerns (parsing, images, reporting, orchestration)
- Pure functions for testability
- Clear interfaces between modules

### Robust Parsing
- Multiple currency formats (USD, EUR, GBP, INR)
- Multiple weight units (kg, g, lb, lbs)
- Flexible datetime parsing
- HTML tag removal from text

### Image Processing
- URL validation and normalization
- Download with retry logic
- Disk caching to avoid redundant downloads
- Error taxonomy (invalid_url, http_error, timeout, etc.)
- Offline mode support

### Quality Reporting
- Data quality metrics (missingness, duplicates, parsing errors)
- Business metrics (GMV by status, top brands, tier distribution)
- Image statistics (download success rate, dimensions, file sizes)

### Production Ready
- CLI interface with configurable options
- Unit tests for core functionality
- Type hints for clarity
- Comprehensive documentation
- Reproducible results

---

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run pipeline (offline mode)
python3 -m src.pipeline --offline

# Run tests
pytest tests/ -v

# View results
cat data/reports/summary.md
```

---

## Data Flow

```
Raw CSV Files
    ↓
[Load & Parse]
    ↓
Clean DataFrames
    ↓
[Normalize & Enrich]
    ↓
Deduplicated Data
    ↓
[Join & Compute Metrics]
    ↓
Analytics Tables + Reports
    ↓
Parquet Files + JSON/MD Reports
```

---

## Testing Strategy

1. **Unit Tests**: Core parsing functions (price, weight, datetime, URL)
2. **Integration Test**: Full pipeline run with offline mode
3. **Data Validation**: Check output schemas and row counts
4. **Quality Checks**: Verify metrics in reports

---

## Extension Points

The architecture supports easy extension:

1. **New Parsers**: Add to `parsers.py` (e.g., phone numbers, addresses)
2. **New Metrics**: Add to `reporting.py` (e.g., conversion rates, cohort analysis)
3. **New Data Sources**: Add to `pipeline.py` (e.g., reviews, ratings)
4. **Parallel Processing**: Enhance `images.py` with asyncio or concurrent.futures
5. **Real-time Processing**: Add streaming support with Kafka/Kinesis
6. **Data Validation**: Add pydantic models for schema enforcement

---

## Performance Characteristics

- **Memory**: ~100-200 MB for this dataset (scales linearly)
- **Disk**: ~5-10 MB for parquet files (10x compression vs CSV)
- **Runtime**: ~1-2 seconds offline, ~30-60 seconds with image downloads
- **Scalability**: Single-threaded, can process millions of rows with proper chunking

---

## Dependencies

Core:
- pandas >= 2.0 (data manipulation)
- pyarrow >= 14.0 (parquet I/O)
- numpy >= 1.24 (numerical operations)

Parsing:
- python-dateutil >= 2.8 (flexible datetime parsing)

Images:
- requests >= 2.31 (HTTP downloads)
- Pillow >= 10.0 (image processing)

UI/Testing:
- tqdm >= 4.66 (progress bars)
- pytest >= 7.4 (testing)
- rich >= 13.7 (optional, for better CLI output)

---

## License

This is a take-home assignment solution. All code is provided as-is for evaluation purposes.
