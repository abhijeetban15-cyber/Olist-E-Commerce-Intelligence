-- Relational Star Schema for Olist Brazilian E-Commerce Analytics (SQLite)

PRAGMA foreign_keys = OFF;

DROP TABLE IF EXISTS fact_reviews;
DROP TABLE IF EXISTS fact_payments;
DROP TABLE IF EXISTS fact_order_items;
DROP TABLE IF EXISTS fact_orders;
DROP TABLE IF EXISTS dim_geolocation;
DROP TABLE IF EXISTS dim_sellers;
DROP TABLE IF EXISTS dim_products;
DROP TABLE IF EXISTS dim_customers;

PRAGMA foreign_keys = ON;

CREATE TABLE dim_customers (
    customer_id TEXT PRIMARY KEY,
    customer_unique_id TEXT NOT NULL,
    customer_zip_code_prefix TEXT,
    customer_city TEXT,
    customer_state TEXT,
    customer_state_name TEXT
);

CREATE TABLE dim_products (
    product_id TEXT PRIMARY KEY,
    product_category_name TEXT,
    product_name_length REAL,
    product_description_length REAL,
    product_photos_qty REAL,
    product_weight_g REAL,
    product_length_cm REAL,
    product_height_cm REAL,
    product_width_cm REAL,
    product_category_name_english TEXT,
    product_category_english_clean TEXT
);

CREATE TABLE dim_sellers (
    seller_id TEXT PRIMARY KEY,
    seller_zip_code_prefix TEXT,
    seller_city TEXT,
    seller_state TEXT,
    seller_state_name TEXT
);

CREATE TABLE dim_geolocation (
    geolocation_zip_code_prefix TEXT PRIMARY KEY,
    geolocation_lat REAL,
    geolocation_lng REAL,
    geolocation_city TEXT,
    geolocation_state TEXT,
    coordinate_samples INTEGER
);

CREATE TABLE fact_orders (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    order_status TEXT NOT NULL,
    order_purchase_timestamp TEXT NOT NULL,
    order_approved_at TEXT,
    order_delivered_carrier_date TEXT,
    order_delivered_customer_date TEXT,
    order_estimated_delivery_date TEXT,
    customer_unique_id TEXT,
    customer_zip_code_prefix TEXT,
    customer_city TEXT,
    customer_state TEXT,
    customer_state_name TEXT,
    item_count REAL,
    unique_products REAL,
    unique_sellers REAL,
    items_price_total REAL,
    freight_total REAL,
    order_items_total REAL,
    payment_total REAL,
    payment_installments_max REAL,
    payment_methods_count REAL,
    primary_payment_type TEXT,
    review_score REAL,
    review_count REAL,
    actual_delivery_days REAL,
    estimated_delivery_days REAL,
    delivery_delay_days REAL,
    is_late_delivery REAL,
    approval_hours REAL,
    order_purchase_date TEXT,
    order_purchase_month TEXT,
    order_purchase_year INTEGER,
    order_purchase_dow TEXT,
    order_purchase_hour INTEGER,
    FOREIGN KEY (customer_id) REFERENCES dim_customers(customer_id)
);

CREATE TABLE fact_order_items (
    order_id TEXT NOT NULL,
    order_item_id INTEGER NOT NULL,
    product_id TEXT NOT NULL,
    seller_id TEXT NOT NULL,
    shipping_limit_date TEXT,
    price REAL,
    freight_value REAL,
    item_total_value REAL,
    customer_id TEXT,
    customer_unique_id TEXT,
    order_status TEXT,
    order_purchase_timestamp TEXT,
    order_purchase_date TEXT,
    order_purchase_month TEXT,
    customer_city TEXT,
    customer_state TEXT,
    customer_state_name TEXT,
    delivery_delay_days REAL,
    is_late_delivery REAL,
    review_score REAL,
    product_category_name TEXT,
    product_category_name_english TEXT,
    product_category_english_clean TEXT,
    product_weight_g REAL,
    seller_city TEXT,
    seller_state TEXT,
    PRIMARY KEY (order_id, order_item_id),
    FOREIGN KEY (order_id) REFERENCES fact_orders(order_id),
    FOREIGN KEY (product_id) REFERENCES dim_products(product_id),
    FOREIGN KEY (seller_id) REFERENCES dim_sellers(seller_id)
);

CREATE TABLE fact_payments (
    order_id TEXT NOT NULL,
    payment_sequential INTEGER NOT NULL,
    payment_type TEXT,
    payment_installments INTEGER,
    payment_value REAL,
    PRIMARY KEY (order_id, payment_sequential),
    FOREIGN KEY (order_id) REFERENCES fact_orders(order_id)
);

CREATE TABLE fact_reviews (
    review_id TEXT NOT NULL,
    order_id TEXT NOT NULL,
    review_score INTEGER,
    review_comment_title TEXT,
    review_comment_message TEXT,
    review_creation_date TEXT,
    review_answer_timestamp TEXT,
    PRIMARY KEY (review_id, order_id),
    FOREIGN KEY (order_id) REFERENCES fact_orders(order_id)
);

-- Analytical Indexes
CREATE INDEX idx_customers_unique ON dim_customers(customer_unique_id);
CREATE INDEX idx_customers_state ON dim_customers(customer_state);
CREATE INDEX idx_products_cat_en ON dim_products(product_category_name_english);
CREATE INDEX idx_orders_month ON fact_orders(order_purchase_month);
CREATE INDEX idx_orders_status ON fact_orders(order_status);
CREATE INDEX idx_orders_unique_cust ON fact_orders(customer_unique_id);
CREATE INDEX idx_orders_state ON fact_orders(customer_state);
CREATE INDEX idx_items_product ON fact_order_items(product_id);
CREATE INDEX idx_items_seller ON fact_order_items(seller_id);
CREATE INDEX idx_items_cat ON fact_order_items(product_category_name_english);
CREATE INDEX idx_items_month ON fact_order_items(order_purchase_month);
CREATE INDEX idx_payments_type ON fact_payments(payment_type);
CREATE INDEX idx_reviews_order ON fact_reviews(order_id);
CREATE INDEX idx_reviews_score ON fact_reviews(review_score);
