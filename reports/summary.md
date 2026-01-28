# Data Quality Summary Report

## Deterministic Cleaning Rules

### 1. Schema Typing
- Explicit dtypes defined for all input columns (no silent coercion)
- All text fields loaded as 'string' dtype
- Numeric fields parsed explicitly after validation

### 2. Price Normalization
- Parses: `$12.34`, `12.34 USD`, `EUR 9.99`, `9.99 EUR`, `US$25.99`, etc.
- Output: `price_amount_usd` (float), `price_currency` (3-letter code)
- Assumes 1:1 USD conversion for simplicity

### 3. Weight Normalization
- Parses: `1.2 kg`, `1200g`, `2lb`, `2 lbs` (case-insensitive)
- Output: `weight_kg` (float)
- Conversions: 1 lb = 0.453592 kg, 1000g = 1 kg

### 4. Datetime Normalization
- Parses multiple formats using dateutil.parser
- Output: `datetime64[ns, UTC]`
- Naive datetimes treated as UTC

### 5. Text Normalization
- Trim whitespace
- Remove HTML tags from descriptions
- Canonicalize: brand (Title Case), category (Title Case), condition (lowercase), status (lowercase)

### 6. Deduplication Strategy
- **Listings**: Use `listing_id` as primary key, keep first occurrence
- **Transactions**: Use `transaction_id` as primary key, keep first occurrence
- **Justification**: IDs should be unique; duplicates likely from data sync/collection errors

### 7. Enrichment
- Map cities using `city_reference.csv` → `city_canonical`
- Join brand tier from `brand_reference.csv` → `brand_tier`

### 8. Image URL Processing
- Split pipe-separated URLs
- Validate URL schemes (http/https)
- Retry logic: 2 retries, 10s timeout
- Disk caching by URL hash
- Extract: dimensions (PIL), SHA256 hash
- Error taxonomy: ok / skipped_offline / invalid_url / http_error / timeout / other_error

## Row Counts
- **listings_raw**: 1,200
- **transactions_raw**: 2,228
- **listings_clean**: 1,190
- **transactions_clean**: 2,200
- **listing_images**: 1,339
- **listings_duplicates_removed**: 10
- **transactions_duplicates_removed**: 28

## Deduplication
- Listings duplicates removed: 10
- Transactions duplicates removed: 28

## Parsing Errors
- **listings_price_missing**: 36
- **listings_price_invalid**: 0
- **listings_weight_missing**: 161
- **listings_weight_invalid**: 0
- **listings_datetime_missing**: 0
- **listings_datetime_invalid**: 0
- **tx_amount_missing**: 0
- **tx_amount_invalid**: 0
- **tx_datetime_missing**: 0
- **tx_datetime_invalid**: 0

## Image Download Status
- **skipped_offline**: 1,005
- **invalid_url**: 334

- **Duplicate images (by SHA256)**: 0

## Image Statistics (successful downloads)
- Average file size: nan bytes
- Average width: nanpx
- Average height: nanpx

## Business Metrics

### GMV by Transaction Status
- ****: $143,047.06
- **chargeback**: $68,603.86
- **completed**: $143,789.24
- **pending**: $68,841.61
- **refund**: $132,951.31

### GMV by Day (Top 10)
- **2024-01-02**: $1,031.50
- **2024-01-03**: $1,311.09
- **2024-01-04**: $1,448.41
- **2024-01-05**: $353.47
- **2024-01-06**: $927.31
- **2024-01-07**: $373.24
- **2024-01-08**: $177.28
- **2024-01-09**: $1,477.29
- **2024-01-10**: $620.12
- **2024-01-11**: $672.21

### Top 10 Brands by Listing Count
- **Globex**: 130
- **Hooli**: 126
- **Stark**: 122
- **Wayne**: 122
- **Soylent**: 121
- **Wonka**: 121
- **Umbrella**: 117
- **Acme**: 114
- **Vehement**: 110
- **Initech**: 107

### Brand Tier Distribution
- **premium**: 484
- **mid**: 368
- **budget**: 338

### Conversion Rate (Transactions/Views): 0.0147%

## Assumptions & Tradeoffs

1. **Currency Conversion**: All currencies converted to USD at 1:1 for simplicity
2. **Deduplication**: Used listing_id/transaction_id as primary dedupe keys, keeping first occurrence
3. **Missing Values**: Preserved as NULL rather than imputing to maintain data integrity
4. **Image Caching**: Downloaded images cached locally to avoid redundant network calls
5. **Offline Mode**: When enabled, skips downloads but still parses and validates URLs

## Bonus Features Implemented

- **Perceptual Hash (phash)**: Computed for all successfully downloaded images using imagehash library
- **Image Deduplication**: Identifies duplicate images by SHA256 hash with `is_duplicate_image` flag
- **Structured Logging**: Comprehensive logging with configurable levels (DEBUG/INFO/WARNING/ERROR)
- **Error Taxonomy**: Detailed error categorization (invalid_url, http_error, timeout, other_error)
- **Observability**: All key operations logged with timestamps and context
