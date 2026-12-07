CREATE EXTENSION IF NOT EXISTS postgis;

-- Raw scraped pages / fields, untouched
CREATE TABLE IF NOT EXISTS raw_listings (
    id           SERIAL PRIMARY KEY,
    source       VARCHAR(30)  NOT NULL,        -- 'ikman', 'landsale', ...
    url          TEXT UNIQUE  NOT NULL,
    listing_type VARCHAR(20),
    title        TEXT,
    price_text   TEXT,
    location_text TEXT,
    size_text    TEXT,
    house_size_text TEXT,
    land_size_text TEXT,
    type_text    TEXT,
    bedrooms_text TEXT,
    bathrooms_text TEXT,
    description  TEXT,
    posted_text  TEXT,
    scraped_at   TIMESTAMPTZ DEFAULT now(),
    locality_candidate TEXT,
    parsed       BOOLEAN DEFAULT FALSE
);

ALTER TABLE raw_listings ADD COLUMN IF NOT EXISTS listing_type VARCHAR(20);
ALTER TABLE raw_listings ADD COLUMN IF NOT EXISTS house_size_text TEXT;
ALTER TABLE raw_listings ADD COLUMN IF NOT EXISTS land_size_text TEXT;
ALTER TABLE raw_listings ADD COLUMN IF NOT EXISTS locality_candidate TEXT;

-- Clean structured records (filled in Step 4 and 5)
CREATE TABLE IF NOT EXISTS properties (
    id               SERIAL PRIMARY KEY,
    raw_id           INTEGER REFERENCES raw_listings(id),
    source           VARCHAR(30),
    url              TEXT,
    listing_language VARCHAR(10),              -- en / si / ta / mixed
    property_type    VARCHAR(20),
    price_lkr        NUMERIC(15,2),
    land_perches     NUMERIC(10,3),
    land_sqft        NUMERIC(12,2),
    house_size_sqft  NUMERIC(12,2),
    price_per_perch  NUMERIC(14,2),
    bedrooms         SMALLINT,
    bathrooms        SMALLINT,
    deed_type        VARCHAR(20),
    city             VARCHAR(100),          -- neighbourhood, e.g. Hendala
    district         VARCHAR(50),
    province         VARCHAR(50),
    geom             GEOMETRY(Point, 4326),
    listed_date      DATE,
    conf_price       REAL,
    conf_size        REAL,
    conf_location    REAL,
    conf_overall     REAL,
    needs_review     BOOLEAN DEFAULT FALSE,
    is_duplicate     BOOLEAN DEFAULT FALSE,
    -- enrichment (Step 5)
    dist_school_km   REAL,
    dist_hospital_km REAL,
    dist_bus_km      REAL,
    dist_coast_km    REAL,
    dist_cbd_km      REAL,
    elevation_m      REAL,
    flood_risk       REAL,
    landslide_risk   REAL,
    zoning           VARCHAR(40),
    created_at       TIMESTAMPTZ DEFAULT now()
);

ALTER TABLE properties ADD COLUMN IF NOT EXISTS house_size_sqft NUMERIC(12,2);

CREATE INDEX IF NOT EXISTS idx_prop_geom     ON properties USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_prop_district ON properties (district);
CREATE INDEX IF NOT EXISTS idx_prop_date     ON properties (listed_date);