# Data Quality Summary Report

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
- **listings_weight_missing**: 161
- **listings_datetime_missing**: 0
- **tx_amount_missing**: 0
- **tx_datetime_missing**: 0

## Image Download Status
- **skipped_offline**: 1,005
- **invalid_url**: 334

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

## Assumptions & Tradeoffs

1. **Currency Conversion**: All currencies converted to USD at 1:1 for simplicity
2. **Deduplication**: Used listing_id/transaction_id as primary dedupe keys, keeping first occurrence
3. **Missing Values**: Preserved as NULL rather than imputing to maintain data integrity
4. **Image Caching**: Downloaded images cached locally to avoid redundant network calls
5. **Offline Mode**: When enabled, skips downloads but still parses and validates URLs
