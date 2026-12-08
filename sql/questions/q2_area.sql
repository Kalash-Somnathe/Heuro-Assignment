-- Q2. What is its recorded area and normalized unit?
SELECT p.parcel_id, p.khasra_no, p.gata_code,
       pr.original_value                       AS recorded_value,
       p.area_ha                               AS area_normalized,
       'hectare'                               AS normalized_unit,
       round(p.area_ha * 10000, 2)             AS area_sq_m,
       round(p.area_ha * 10000 / 2529.29, 4)   AS area_bigha_estimated,
       pr.rule_id, pr.confidence, p.source_id
FROM heuro.parcel p
JOIN heuro.provenance pr ON pr.entity_table = 'parcel' AND pr.entity_id = p.parcel_id AND pr.field = 'area_ha'
WHERE p.parcel_id = 'P_118661_798';
