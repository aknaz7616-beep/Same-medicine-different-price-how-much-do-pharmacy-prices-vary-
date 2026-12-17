# Data dictionary


## raw

| column | description | type | units | source |
|---|---|---|---|---|
| run_id | Scraping run identifier, date + AM/PM | str |  | scraper |
| scraped_at | Time when the page was scraped (ISO string) | str |  | scraper |
| pharmacy | Pharmacy: aptekaplus / aurma / europharma | str |  | scraper |
| brand_key | Search key of the medicine (~297 values, not unique per product) | str |  | scraper |
| url | Product page URL | str |  | aptekaplus/aurma/europharma |
| http_status | HTTP status of the page | float64 |  | scraper |
| name | Product name as on the site | str |  | aptekaplus/aurma/europharma |
| price | Price of one package | float64 | KZT | aptekaplus/aurma/europharma |
| currency | Currency of the price | str |  | aptekaplus/aurma/europharma |
| availability | Raw availability (schema.org code or scraper note) | str |  | aptekaplus/aurma |
| active_substance | Active substance (INN) as on the site, sometimes with 'Производитель: ...' | str |  | aptekaplus/europharma |
| form_dosage | Form and dosage text (rare) | str |  | europharma |
| brand | Brand (aurma) / manufacturer (aptekaplus!) | str |  | aptekaplus/aurma |
| manufacturer | Manufacturer | str |  | aurma |
| country | Country of the manufacturer | str |  | aurma |
| category | Site category | str |  | aurma |
| sku | Site product id | float64 |  | aptekaplus |
| gtin | Barcode (GTIN) | str |  | aurma |
| city | City of the pharmacy | str |  | scraper |
| error | Scraper error text (empty if OK) | str |  | scraper |

## prices_clean

| column | description | type | units | source |
|---|---|---|---|---|
| run_id | Scraping run identifier, date + AM/PM | str |  | scraper |
| run_date | Date of the run (from run_id) | object |  | computed |
| slot | AM / PM (from run_id) | str |  | computed |
| scraped_at | Time when the page was scraped (ISO string) | datetime64[us] |  | scraper |
| pharmacy | Pharmacy: aptekaplus / aurma / europharma | category |  | scraper |
| brand_key | Search key of the medicine (~297 values, not unique per product) | str |  | scraper |
| url | Product page URL | str |  | aptekaplus/aurma/europharma |
| name | Product name as on the site | str |  | aptekaplus/aurma/europharma |
| name_clean | Normalised name: lowercase, ё→е, №, spaces; aptekaplus tail removed | str |  | computed |
| brand_name_clean | First two words of name_clean before the dose (fallback for product_key) | str |  | computed |
| inn | Active substance used for matching (lowercase, combinations sorted, joined with +) | str |  | computed |
| inn_source | Where inn comes from: active_substance / name_tail / brand_key_lookup | str |  | computed |
| active_substance_clean | Cleaned active_substance ('Нет', 'Производитель: ...' removed) | str |  | computed |
| manufacturer_clean | Normalised manufacturer (aurma: manufacturer, aptekaplus: brand column) | str |  | computed |
| country_clean | Country (English name) with unified spelling, filled via URL / brand_key when unambiguous | str |  | computed |
| is_domestic | domestic (Kazakhstan) / imported / unknown | str |  | computed |
| category_clean | Category (English name), filled via URL / brand_key when unambiguous, else 'unknown' | str |  | computed |
| dose_value | First dose number from the name | float64 | dose_unit | computed |
| dose_unit | Unit of dose_value: mcg, mg, g, IU, U, % | str |  | computed |
| dose_key | Normalised full dose (g → mg, with /5ml, /125mg etc.) | str |  | computed |
| pack_qty | Quantity in the pack (№10, 10 шт) | float64 | pieces | computed |
| pack_size | Package volume / weight | float64 | pack_unit | computed |
| pack_unit | ml or g | str |  | computed |
| dosage_form | Normalised dosage form (tablets, capsules, syrup, ...) | str |  | computed |
| dosage_form_source | name / lookup (copied from same brand_key + dose) | str |  | computed |
| product_key | Generic key: inn (or brand) | dose | qty | size | form | str |  | computed |
| product_key_brand | Brand-level key: brand_key | dose | qty | size | form | str |  | computed |
| price | Price of one package | float64 | KZT | aptekaplus/aurma/europharma |
| currency | Currency of the price | category |  | aptekaplus/aurma/europharma |
| availability_clean | in_stock / out_of_stock / unknown | category |  | computed |
| unit_type | tablet (one piece) / ml / g | str |  | computed |
| price_per_unit | Price per one piece, 1 ml or 1 g | float64 | KZT per unit_type | computed |
| pk_median | Median price of the product_key (≥ 3 observations) | float64 | KZT | computed |
| price_vs_median | price / pk_median | float64 | ratio | computed |
| is_outlier | 1 if outside Q1−1.5·IQR … Q3+1.5·IQR of its product_key | int64 | 0/1 | computed |
| suspect_matching_error | 1 if price < 1/3 or > 3 × product median | int64 | 0/1 | computed |
| weak_name_match | 1 if names of the same product_key_brand differ in variant words or dose numbers across pharmacies (flag only, row kept) | int64 | 0/1 | computed |
| max_allowed_price | Maximum retail price from the MoH list (second source) | float64 | KZT | MoH RK |
| price_vs_max_allowed | price / max_allowed_price | float64 | ratio | computed |
| is_generated | Always 0: no generated data | int64 | 0/1 | computed |

## availability_clean

| column | description | type | units | source |
|---|---|---|---|---|
| run_id | Scraping run identifier, date + AM/PM | str |  | scraper |
| run_date | Date of the run (from run_id) | object |  | computed |
| slot | AM / PM (from run_id) | str |  | computed |
| scraped_at | Time when the page was scraped (ISO string) | datetime64[us] |  | scraper |
| pharmacy | Pharmacy: aptekaplus / aurma / europharma | category |  | scraper |
| brand_key | Search key of the medicine (~297 values, not unique per product) | str |  | scraper |
| url | Product page URL | str |  | aptekaplus/aurma/europharma |
| name | Product name as on the site | str |  | aptekaplus/aurma/europharma |
| name_clean | Normalised name: lowercase, ё→е, №, spaces; aptekaplus tail removed | str |  | computed |
| product_key | Generic key: inn (or brand) | dose | qty | size | form | str |  | computed |
| price | Price of one package | float64 | KZT | aptekaplus/aurma/europharma |
| availability | Raw availability (schema.org code or scraper note) | str |  | aptekaplus/aurma |
| availability_clean | in_stock / out_of_stock / unknown | category |  | computed |

## prices_wide

| column | description | type | units | source |
|---|---|---|---|---|
| product_key | Generic key: inn (or brand) | dose | qty | size | form | str |  | computed |
| aptekaplus | Median price at aptekaplus over all runs | float64 | KZT | computed |
| aurma | Median price at aurma over all runs | float64 | KZT | computed |
| europharma | Median price at europharma over all runs | float64 | KZT | computed |
| n_pharmacies | Number of pharmacies with a price | int64 |  | computed |
| min_price | Lowest pharmacy median | float64 | KZT | computed |
| max_price | Highest pharmacy median | float64 | KZT | computed |
| price_spread_pct | (max − min) / min × 100, only if ≥ 2 pharmacies | float64 | % | computed |
| cheapest_pharmacy | Pharmacy with the lowest median price | str |  | computed |
| weak_name_match | 1 if names of the same product_key_brand differ in variant words or dose numbers across pharmacies (flag only, row kept) | int64 | 0/1 | computed |
