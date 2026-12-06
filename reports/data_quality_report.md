# Olist E-Commerce Data Quality Report

Generated (UTC): `2026-12-06T17:55:30.328320+00:00`

## 1. Table Cleaning & Deduplication Summary

| Table | Raw Rows | Clean Rows | Exact Dups Removed | PK Dups Removed |
| --- | ---: | ---: | ---: | ---: |
| `orders` | 99,441 | 99,441 | 0 | 0 |
| `order_items` | 112,650 | 112,650 | 0 | 0 |
| `order_payments` | 103,886 | 103,886 | 0 | 0 |
| `customers` | 99,441 | 99,441 | 0 | 0 |
| `products` | 32,951 | 32,951 | 0 | 0 |
| `sellers` | 3,095 | 3,095 | 0 | 0 |
| `order_reviews` | 99,224 | 99,224 | 0 | 0 |
| `geolocation` | 1,000,163 | 19,015 | 261,831 | 719,317 |

## 2. Referential Integrity & Completeness Checks

- Orders without line items: **775** (e.g., canceled/unavailable orders)
- Orders without payment records: **1**
- Order items without matching product: **0**
- Order items without matching seller: **0**
- Delivered orders missing delivery timestamp: **8** / 96,478 (kept as NULL/NaT; never fabricated)

## 3. Missing Values by Table & Column (Post-Cleaning)

### `orders`
| Column | Missing Count | Missing % |
| --- | ---: | ---: |
| `order_approved_at` | 160 | 0.16% |
| `order_delivered_carrier_date` | 1,783 | 1.79% |
| `order_delivered_customer_date` | 2,965 | 2.98% |

### `order_items`
- No missing values remaining.

### `order_payments`
- No missing values remaining.

### `customers`
- No missing values remaining.

### `products`
| Column | Missing Count | Missing % |
| --- | ---: | ---: |
| `product_name_length` | 610 | 1.85% |
| `product_description_length` | 610 | 1.85% |
| `product_photos_qty` | 610 | 1.85% |
| `product_weight_g` | 2 | 0.01% |
| `product_length_cm` | 2 | 0.01% |
| `product_height_cm` | 2 | 0.01% |
| `product_width_cm` | 2 | 0.01% |

### `sellers`
- No missing values remaining.

### `order_reviews`
| Column | Missing Count | Missing % |
| --- | ---: | ---: |
| `review_comment_title` | 87,656 | 88.34% |
| `review_comment_message` | 58,247 | 58.70% |

### `geolocation`
- No missing values remaining.
