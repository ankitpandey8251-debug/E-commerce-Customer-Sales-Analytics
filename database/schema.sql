-- =============================================================================
-- E-Commerce Customer & Sales Analytics
-- schema.sql
--
-- Relational schema for the synthetic e-commerce dataset.
-- Written for SQLite (used to build database/ecommerce.db for this project)
-- and kept PostgreSQL-compatible -- swap AUTOINCREMENT / TEXT date columns
-- for SERIAL / DATE types if porting to PostgreSQL (noted inline).
-- =============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS returns;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;

-- -----------------------------------------------------------------------------
-- CUSTOMERS
-- -----------------------------------------------------------------------------
CREATE TABLE customers (
    customer_id         TEXT PRIMARY KEY,
    first_name          TEXT NOT NULL,
    last_name           TEXT NOT NULL,
    gender              TEXT CHECK (gender IN ('Male', 'Female', 'Other')),
    age                 INTEGER CHECK (age BETWEEN 15 AND 100),
    city                TEXT NOT NULL,
    state               TEXT NOT NULL,
    region              TEXT NOT NULL,
    signup_date         TEXT NOT NULL,           -- PostgreSQL: DATE
    customer_segment    TEXT CHECK (customer_segment IN ('New', 'Regular', 'Premium', 'VIP'))
);

-- -----------------------------------------------------------------------------
-- PRODUCTS
-- -----------------------------------------------------------------------------
CREATE TABLE products (
    product_id      TEXT PRIMARY KEY,
    product_name    TEXT NOT NULL,
    category        TEXT NOT NULL,
    subcategory     TEXT NOT NULL,
    brand           TEXT NOT NULL,
    cost_price      REAL NOT NULL CHECK (cost_price >= 0),
    selling_price   REAL NOT NULL CHECK (selling_price >= 0),
    supplier        TEXT NOT NULL,
    launch_date     TEXT NOT NULL                -- PostgreSQL: DATE
);

-- -----------------------------------------------------------------------------
-- ORDERS
-- -----------------------------------------------------------------------------
CREATE TABLE orders (
    order_id                    TEXT PRIMARY KEY,
    customer_id                 TEXT NOT NULL REFERENCES customers(customer_id),
    order_date                  TEXT NOT NULL,   -- PostgreSQL: DATE
    order_status                TEXT NOT NULL CHECK (
                                     order_status IN
                                     ('Delivered', 'Shipped', 'Processing',
                                      'Pending', 'Cancelled', 'Returned')
                                 ),
    payment_method               TEXT NOT NULL,
    shipping_city                TEXT NOT NULL,
    shipping_state                TEXT NOT NULL,
    shipping_region               TEXT NOT NULL,
    shipping_date                TEXT,            -- NULL if not yet shipped
    delivery_date                 TEXT,            -- NULL if not yet delivered
    estimated_delivery_date       TEXT NOT NULL
);

CREATE INDEX idx_orders_customer_id ON orders(customer_id);
CREATE INDEX idx_orders_order_date ON orders(order_date);
CREATE INDEX idx_orders_status ON orders(order_status);

-- -----------------------------------------------------------------------------
-- ORDER ITEMS  (grain: one row per product per order)
-- -----------------------------------------------------------------------------
CREATE TABLE order_items (
    order_item_id     TEXT PRIMARY KEY,
    order_id          TEXT NOT NULL REFERENCES orders(order_id),
    product_id        TEXT NOT NULL REFERENCES products(product_id),
    quantity          INTEGER NOT NULL CHECK (quantity > 0),
    unit_price        REAL NOT NULL CHECK (unit_price >= 0),
    discount_percent  REAL NOT NULL CHECK (discount_percent BETWEEN 0 AND 100),
    discount_amount   REAL NOT NULL CHECK (discount_amount >= 0),
    revenue           REAL NOT NULL CHECK (revenue >= 0),
    cost              REAL NOT NULL CHECK (cost >= 0),
    profit            REAL NOT NULL,
    profit_margin     REAL NOT NULL
);

CREATE INDEX idx_order_items_order_id ON order_items(order_id);
CREATE INDEX idx_order_items_product_id ON order_items(product_id);

-- -----------------------------------------------------------------------------
-- RETURNS
-- -----------------------------------------------------------------------------
CREATE TABLE returns (
    return_id         TEXT PRIMARY KEY,
    order_id          TEXT NOT NULL REFERENCES orders(order_id),
    product_id        TEXT NOT NULL REFERENCES products(product_id),
    customer_id       TEXT NOT NULL REFERENCES customers(customer_id),
    return_date       TEXT NOT NULL,             -- PostgreSQL: DATE
    return_reason     TEXT NOT NULL,
    return_quantity   INTEGER NOT NULL CHECK (return_quantity > 0),
    refund_amount     REAL NOT NULL CHECK (refund_amount >= 0)
);

CREATE INDEX idx_returns_order_id ON returns(order_id);
CREATE INDEX idx_returns_product_id ON returns(product_id);
CREATE INDEX idx_returns_customer_id ON returns(customer_id);
