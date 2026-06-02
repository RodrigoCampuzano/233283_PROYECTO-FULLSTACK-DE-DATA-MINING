-- =====================================================================
-- Esquema estrella para el warehouse de Olist (DuckDB)
-- Grano de la tabla de hechos: UNA LINEA DE PEDIDO (order_item)
-- =====================================================================

DROP TABLE IF EXISTS fact_order_items;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_seller;

-- ---------- DIMENSIONES ----------

-- Jerarquia temporal: dia -> mes -> trimestre -> anio
CREATE TABLE dim_date (
    date_key     INTEGER PRIMARY KEY,   -- YYYYMMDD
    date         DATE NOT NULL,
    day          INTEGER,
    month        INTEGER,
    month_name   VARCHAR,
    quarter      INTEGER,
    year         INTEGER,
    day_of_week  VARCHAR
);

-- Jerarquia de producto: producto -> categoria
CREATE TABLE dim_product (
    product_key  INTEGER PRIMARY KEY,
    product_id   VARCHAR NOT NULL,
    category     VARCHAR,        -- categoria en ingles (traducida)
    weight_g     DOUBLE,
    volume_cm3   DOUBLE,
    photos_qty   INTEGER
);

-- Jerarquia geografica del cliente: ciudad -> estado -> region
CREATE TABLE dim_customer (
    customer_key INTEGER PRIMARY KEY,
    customer_id  VARCHAR NOT NULL,
    city         VARCHAR,
    state        VARCHAR,
    region       VARCHAR         -- macro-region de Brasil (Sudeste, Nordeste, ...)
);

-- Jerarquia geografica del vendedor: ciudad -> estado -> region
CREATE TABLE dim_seller (
    seller_key   INTEGER PRIMARY KEY,
    seller_id    VARCHAR NOT NULL,
    city         VARCHAR,
    state        VARCHAR,
    region       VARCHAR
);

-- ---------- TABLA DE HECHOS ----------
CREATE TABLE fact_order_items (
    order_item_sk        BIGINT PRIMARY KEY,
    order_id             VARCHAR,
    order_item_id        INTEGER,
    date_key             INTEGER REFERENCES dim_date(date_key),
    product_key          INTEGER REFERENCES dim_product(product_key),
    customer_key         INTEGER REFERENCES dim_customer(customer_key),
    seller_key           INTEGER REFERENCES dim_seller(seller_key),
    -- Medidas monetarias
    price                DOUBLE,
    freight_value        DOUBLE,
    -- Medidas logisticas (en dias)
    delivery_days        DOUBLE,   -- entrega real - compra (NULL si no entregado)
    estimated_days       DOUBLE,   -- estimado - compra
    delivery_delay_days  DOUBLE,   -- entrega real - estimado (>0 = tarde)
    is_late              INTEGER,  -- 1 si se entrego despues del estimado
    -- Medida de satisfaccion
    review_score         INTEGER,  -- 1..5 (a nivel pedido, puede ser NULL)
    same_state           INTEGER,  -- 1 si cliente y vendedor en el mismo estado
    payment_installments INTEGER,
    order_status         VARCHAR
);
