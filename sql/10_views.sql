SET search_path = heuro, public;

-- Distance from every parcel with a geometry to every infrastructure asset (metres, spheroidal).
CREATE OR REPLACE VIEW v_parcel_infrastructure AS
SELECT p.parcel_id,
       i.asset_id,
       i.asset_type,
       i.canonical_name,
       i.ref,
       (SELECT string_agg(a.alias || ' [' || a.confidence || ']', '; ' ORDER BY a.alias)
          FROM infrastructure_alias a WHERE a.asset_id = i.asset_id)          AS aliases,
       round(ST_Distance(p.geom, i.geom)::numeric, 0)                         AS distance_m,
       rank() OVER (PARTITION BY p.parcel_id, i.asset_type ORDER BY ST_Distance(p.geom, i.geom)) AS rank_in_type,
       p.geom_quality,
       p.geom_uncertainty_m                                                    AS uncertainty_m,
       i.name_confidence
FROM parcel p
JOIN infrastructure i ON true
WHERE p.geom IS NOT NULL;

-- Parcel -> village -> tehsil -> district -> state, with codes.
CREATE OR REPLACE VIEW v_parcel_admin AS
SELECT p.parcel_id, p.khasra_no, p.khata_no,
       v.code AS village_code, v.name AS village, v.name_hi AS village_hi,
       t.code AS tehsil_code,  t.name AS tehsil,  t.name_hi AS tehsil_hi,
       d.code AS district_code, d.name AS district, d.name_hi AS district_hi,
       s.code AS state_code,  s.name AS state
FROM parcel p
JOIN village v  ON v.code = p.village_code
JOIN tehsil t   ON t.code = v.tehsil_code
JOIN district d ON d.code = t.district_code
JOIN state s    ON s.code = d.state_code;
