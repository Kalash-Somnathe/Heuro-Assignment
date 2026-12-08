-- Canonical model for the Heuro Mataur study area (PostgreSQL 17 + PostGIS 3.7).
-- Re-runnable: drops and recreates schema "heuro". Geometries are geography(…, 4326) so distances are in metres.
CREATE EXTENSION IF NOT EXISTS postgis;
DROP SCHEMA IF EXISTS heuro CASCADE;
CREATE SCHEMA heuro;
SET search_path = heuro, public;

-- ---------------------------------------------------------------- sources & provenance
CREATE TABLE source (
    source_id   text PRIMARY KEY,
    name        text NOT NULL,
    url         text,
    access_utc  timestamptz,
    raw_path    text,                -- untouched file under data/raw
    sha256      text,
    method      text,
    note        text
);

CREATE TYPE confidence AS ENUM ('verified', 'estimated', 'unknown', 'asserted_by_brief');

CREATE TABLE provenance (
    prov_id          bigserial PRIMARY KEY,
    entity_table     text NOT NULL,
    entity_id        text NOT NULL,
    field            text NOT NULL,
    source_id        text NOT NULL REFERENCES source,
    original_value   text,
    normalized_value text,
    rule_id          text NOT NULL,   -- see README "Normalization rules"
    confidence       confidence NOT NULL
);
CREATE INDEX ON provenance (entity_table, entity_id);

-- ---------------------------------------------------------------- administrative hierarchy
CREATE TABLE state (
    code       text PRIMARY KEY,           -- '09'
    name       text NOT NULL,
    name_hi    text,
    source_id  text REFERENCES source
);
CREATE TABLE district (
    code        text PRIMARY KEY,          -- '138'
    name        text NOT NULL,
    name_hi     text,
    state_code  text NOT NULL REFERENCES state,
    source_id   text REFERENCES source
);
CREATE TABLE tehsil (
    code           text PRIMARY KEY,       -- '00732'
    name           text NOT NULL,
    name_hi        text,
    district_code  text NOT NULL REFERENCES district,
    source_id      text REFERENCES source
);
CREATE TABLE village (
    code            text PRIMARY KEY,      -- '118661' (Bhulekh / LGD / Census)
    name            text NOT NULL,
    name_hi         text,
    tehsil_code     text NOT NULL REFERENCES tehsil,
    census_area_ha  numeric,
    centroid        geography(Point, 4326),
    gram_panchayat  text,
    block           text,
    note            text,
    source_id       text REFERENCES source
);

-- ---------------------------------------------------------------- land records
CREATE TABLE khata (                       -- holding / account grouping parcels and co-owners
    village_code   text NOT NULL REFERENCES village,
    khata_no       text NOT NULL,          -- normalized ('155')
    khata_original text,                   -- as printed ('00155')
    khata_old      text,                   -- previous number ('158')
    PRIMARY KEY (village_code, khata_no)
);

CREATE TABLE parcel (
    parcel_id           text PRIMARY KEY,  -- 'P_118661_798'
    khasra_no           text NOT NULL,
    khasra_original     text,
    is_part             boolean NOT NULL DEFAULT false,   -- 'मि' part-plot
    gata_code           text UNIQUE,        -- Bhulekh unique gata code
    village_code        text NOT NULL REFERENCES village,
    khata_no            text,
    area_ha             numeric,            -- canonical unit: hectare (NULL = unknown)
    area_unit_original  text,
    land_category_code  text,
    land_category_desc  text,
    fasli_year          text,
    land_revenue_rs     numeric,
    agri_year           text,
    is_primary          boolean NOT NULL DEFAULT false,
    geom                geography(Geometry, 4326),
    geom_quality        text NOT NULL CHECK (geom_quality IN ('verified_polygon', 'verified_bbox', 'estimated_village_centroid', 'unknown')),
    geom_uncertainty_m  numeric,
    source_id           text REFERENCES source,
    FOREIGN KEY (village_code, khata_no) REFERENCES khata
);

CREATE TABLE owner (
    owner_id           text PRIMARY KEY,   -- 'O_' + sha1(dedup_key)[:8]
    name_core          text NOT NULL,      -- Devanagari, as recorded (honorific/minor markers split out)
    name_latin         text,               -- R-SCRIPT transliteration (estimated)
    name_script        text,
    honorific          text,
    relation_name      text,               -- father / husband
    relation_latin     text,
    relation_kind      text,
    relation_deceased  boolean,
    guardian           text,
    is_minor           boolean,
    age                int,
    owner_type         text,               -- individual | individual_minor
    address_original   text,
    address_norm       text,
    dedup_key          text,
    name_variants      text                -- every original string merged into this owner
);

CREATE TABLE parcel_owner (
    parcel_id      text REFERENCES parcel,
    owner_id       text REFERENCES owner,
    share_num      int,
    share_den      int,
    share          numeric,                -- share_num / share_den
    share_area_ha  numeric,
    source_id      text REFERENCES source,
    PRIMARY KEY (parcel_id, owner_id)
);

CREATE TABLE owner_match (                 -- R-DUP: flagged, never auto-merged
    owner_a     text REFERENCES owner,
    owner_b     text REFERENCES owner,
    match_type  text,
    reason      text,
    PRIMARY KEY (owner_a, owner_b)
);

CREATE TABLE mutation (
    mutation_id  serial PRIMARY KEY,
    parcel_id    text REFERENCES parcel,
    order_text   text,
    basis_type   text,
    order_ref    text,
    order_date   text,
    basis        text,
    removed      text,
    added        text,
    source_id    text REFERENCES source
);

-- ---------------------------------------------------------------- infrastructure
CREATE TABLE infrastructure (
    asset_id         text PRIMARY KEY,     -- 'Road_NH_334'
    asset_type       text NOT NULL CHECK (asset_type IN
                       ('Road', 'RailwayLine', 'RailwayStation', 'Canal', 'Drain', 'River', 'Settlement')),
    canonical_name   text NOT NULL,
    ref              text,
    name_confidence  confidence,
    osm_ids          text[],
    segment_count    int,
    geom             geography(Geometry, 4326) NOT NULL,
    source_id        text REFERENCES source
);
CREATE INDEX ON infrastructure USING gist (geom);

CREATE TABLE infrastructure_alias (
    asset_id    text REFERENCES infrastructure,
    alias       text,
    alias_kind  text,                       -- ref_spelling | name | former_designation
    confidence  confidence,
    PRIMARY KEY (asset_id, alias)
);

-- ---------------------------------------------------------------- observations
CREATE TABLE climate_observation (
    obs_id                text PRIMARY KEY,    -- 'POWER_20261015'
    source_id             text REFERENCES source,
    location              geography(Point, 4326),
    obs_date              date NOT NULL,
    temp_c                numeric,             -- T2M, °C (NULL if NASA fill)
    precip_mm             numeric,             -- PRECTOTCORR, mm/day
    solar_kwh_m2          numeric,             -- ALLSKY_SFC_SW_DWN converted from MJ/m²/day
    solar_mj_m2_original  numeric,
    temp_is_fill          boolean,
    precip_is_fill        boolean,
    solar_is_fill         boolean
);

CREATE TABLE satellite_observation (
    obs_id         text PRIMARY KEY,
    source_id      text REFERENCES source,
    product        text,
    obs_date       date,
    ndvi           numeric,                    -- scaled (×0.0001); NULL if fill
    ndvi_original  int,
    is_fill        boolean,
    image_url      text,
    layer          text,
    location       geography(Point, 4326)
);
