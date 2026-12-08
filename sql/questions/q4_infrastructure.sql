-- Q4. What mapped infrastructure (roads, rail, canals) is nearby, and at what approximate distance?
-- Distances are spheroidal (geography) from the parcel geometry: the BhuNaksha plot bounding box (see geom_quality, uncertainty_m).
SELECT asset_type, canonical_name, ref, aliases, distance_m, rank_in_type, uncertainty_m, geom_quality, name_confidence
FROM heuro.v_parcel_infrastructure
WHERE parcel_id = 'P_118661_798'
ORDER BY distance_m;
