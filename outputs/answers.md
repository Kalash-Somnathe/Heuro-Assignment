# Answers to the six questions (generated)

Generated 2026-12-08T20:33:04Z by `scripts/40_answer.py` from PostGIS (`sql/questions/*.sql`) and the RDF knowledge graph (`sql/questions/q6_graph.rq`). Do not edit by hand - rerun `python run_all.py`.

Selected parcel: **P_118661_798** (khasra 798, village Mataur 118661).

## Q1. Who owns the selected parcel/khasra according to the source data?

```sql
-- Q1. Who owns the selected parcel/khasra according to the source data?
SELECT o.owner_id,
       coalesce(o.honorific || ' ', '') || o.name_core          AS owner_name_devanagari,
       o.name_latin                                              AS name_latin_estimated,
       o.relation_name                                           AS father_or_husband,
       o.owner_type,
       po.share_num || '/' || po.share_den                       AS recorded_share,
       po.share_area_ha,
       po.source_id
FROM heuro.parcel_owner po
JOIN heuro.owner o USING (owner_id)
WHERE po.parcel_id = 'P_118661_798'
ORDER BY po.share DESC, o.name_latin
```

| owner_id | owner_name_devanagari | name_latin_estimated | father_or_husband | owner_type | recorded_share | share_area_ha | source_id |
|---|---|---|---|---|---|---|---|
| O_91600b00 | विरेन्द्र कुमार चौहान | Virendra Kumar Chauhan | सुखवीरसिंह | individual | 62/250 | 0.0062 | SRC_BHULEKH_798 |
| O_09e2306a | चौहल सिंह | Chauhal Singh | चरन सिंह | individual | 42/250 | 0.0042 | SRC_BHULEKH_798 |
| O_ed297a7f | अजीत सिंह | Ajeet Singh | सरदार सिंह | individual | 21/250 | 0.0021 | SRC_BHULEKH_798 |
| O_47b8a089 | जबर सिहं | Jabar Singh | राजेन्द्रपाल | individual | 21/250 | 0.0021 | SRC_BHULEKH_798 |
| O_16acd4c7 | राजीव कुमार | Rajeev Kumar | सरदार सिंह | individual | 21/250 | 0.0021 | SRC_BHULEKH_798 |
| O_d00c915a | श्रीमति शान्ति देवी | Shanti Devi | सरदार सिंह | individual | 21/250 | 0.0021 | SRC_BHULEKH_798 |
| O_4cac8fdd | पुष्पेन्दर | Pushpendar | राजेन्द्रपाल | individual | 20/250 | 0.002 | SRC_BHULEKH_798 |
| O_e341255b | भूप सिहं | Bhoop Singh | सलेकचन्द | individual | 10/250 | 0.001 | SRC_BHULEKH_798 |
| O_606fd50c | रण सिहं | Ran Singh | सलेकचन्द | individual | 10/250 | 0.001 | SRC_BHULEKH_798 |
| O_f6d97654 | संजीव चौहान | Sanjeev Chauhan | धर्मपाल | individual | 5/250 | 0.0005 | SRC_BHULEKH_798 |
| O_9c2c3ce3 | अंकित चौहान | Ankit Chauhan | ब्रजभूषण | individual | 4/250 | 0.0004 | SRC_BHULEKH_798 |
| O_11b22766 | श्रीमति ब्रजबाला | Brajbala | ब्रजभूषण | individual | 4/250 | 0.0004 | SRC_BHULEKH_798 |
| O_5efaac29 | दीपाक्षी चौहान | Deepakshi Chauhan | ब्रजभूषण | individual | 3/250 | 0.0003 | SRC_BHULEKH_798 |
| O_6aa42057 | श्रीमति अनुराधा चौहान | Anuradha Chauhan | संदीप चौहान | individual | 2/250 | 0.0002 | SRC_BHULEKH_798 |
| O_291a60e3 | अवंतिका | Avantika | संदीप चौहान | individual_minor | 2/250 | 0.0002 | SRC_BHULEKH_798 |
| O_a78ec70b | वेदांत | Vedant | संदीप चौहान | individual_minor | 2/250 | 0.0002 | SRC_BHULEKH_798 |

*Notes:* Shares are the recorded fractions from khatauni column (7); share areas from column (8). Devanagari names are as recorded (verified); Latin names are rule-based transliterations (estimated). Owner records are de-duplicated across khasras 798 and 800 by normalized name + relation; see `heuro.owner_match` for flagged probable duplicates that were deliberately not merged.

## Q2. What is its recorded area and normalized unit?

```sql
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
WHERE p.parcel_id = 'P_118661_798'
```

| parcel_id | khasra_no | gata_code | recorded_value | area_normalized | normalized_unit | area_sq_m | area_bigha_estimated | rule_id | confidence | source_id |
|---|---|---|---|---|---|---|---|---|---|---|
| P_118661_798 | 798 | 1186610798000012 | 0.025000 हे० | 0.025 | hectare | 250.00 | 0.0988 | R-AREA | verified | SRC_BHULEKH_798 |

*Notes:* Bigha conversion uses the western-UP pucca bigha (2,529.29 m²) and is an estimate; hectare and m² are exact conversions of the recorded value.

## Q3. Which village, tehsil, and district does it belong to (with official codes)?

```sql
-- Q3. Which village, tehsil, and district does it belong to (with official codes)?
SELECT a.*,
       (SELECT confidence::text FROM heuro.provenance WHERE entity_id = 'village:' || a.village_code AND field = 'code')
           AS village_code_confidence,
       (SELECT confidence::text FROM heuro.provenance WHERE entity_id = 'tehsil:' || a.tehsil_code AND field = 'code')
           AS tehsil_code_confidence,
       (SELECT confidence::text FROM heuro.provenance WHERE entity_id = 'district:' || a.district_code AND field = 'code')
           AS district_code_confidence
FROM heuro.v_parcel_admin a
WHERE a.parcel_id = 'P_118661_798'
```

| parcel_id | khasra_no | khata_no | village_code | village | village_hi | tehsil_code | tehsil | tehsil_hi | district_code | district | district_hi | state_code | state | village_code_confidence | tehsil_code_confidence | district_code_confidence |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P_118661_798 | 798 | 155 | 118661 | Mataur | मटौर | 00732 | Sardhana | सरधना | 138 | Meerut | मेरठ | 09 | Uttar Pradesh | verified | verified | verified |

*Notes:* Village code 118661 appears on the Bhulekh record header; district 138, tehsil 00732 and village 118661 are also confirmed by the official UP Bhulekh GeoDashboard report (`SRC_GEODASHBOARD`). The state code 09 is as given in the brief (`asserted_by_brief`). Confidence columns above are read from `heuro.provenance`.

## Q4. What mapped infrastructure (roads, rail, canals) is nearby, and at what approximate distance?

```sql
-- Q4. What mapped infrastructure (roads, rail, canals) is nearby, and at what approximate distance?
-- Distances are spheroidal (geography) from the parcel geometry: the BhuNaksha plot bounding box (see geom_quality, uncertainty_m).
SELECT asset_type, canonical_name, ref, aliases, distance_m, rank_in_type, uncertainty_m, geom_quality, name_confidence
FROM heuro.v_parcel_infrastructure
WHERE parcel_id = 'P_118661_798'
ORDER BY distance_m
```

| asset_type | canonical_name | ref | aliases | distance_m | rank_in_type | uncertainty_m | geom_quality | name_confidence |
|---|---|---|---|---|---|---|---|---|
| RailwayLine | rail (unnamed in OSM) | NULL | NULL | 87 | 1 | 20.7 | verified_bbox | unknown |
| Road | NH-334 | NH-334 | Meerut Bypass [verified]; NH-58 [asserted_by_brief]; NH334 [verified] | 218 | 1 | 20.7 | verified_bbox | verified |
| Drain | drain/ditch (unnamed in OSM) | NULL | NULL | 321 | 1 | 20.7 | verified_bbox | unknown |
| RailwayLine | Eastern Dedicated Freight Corridor | EDFC | NULL | 364 | 2 | 20.7 | verified_bbox | verified |
| RailwayStation | Daurala Railway Station | DRLA | दौराला [verified] | 1751 | 1 | 20.7 | verified_bbox | verified |
| Road | MDR101W | MDR101W | NULL | 2044 | 2 | 20.7 | verified_bbox | verified |
| Settlement | Daurala | NULL | दौराला [verified] | 2772 | 1 | 20.7 | verified_bbox | verified |
| River | Kali Nadi | NULL | NULL | 3263 | 1 | 20.7 | verified_bbox | verified |
| Canal | canal (unnamed in OSM) | NULL | NULL | 3445 | 1 | 20.7 | verified_bbox | unknown |

*Notes:* Parcel geometry is the plot's bounding box from BhuNaksha (`geom_quality = verified_bbox`, EPSG:32644 transformed to WGS 84); distances are measured from the box edge, and `uncertainty_m` is half the box diagonal. A parcel without a BhuNaksha box would fall back to the village centroid (±1249 m). All mapped assets within 5 km are listed (rank_in_type 1 = nearest of its type). The NH-58 alias comes from the brief; OSM tags only NH334 (no old_ref). The canal is unnamed in OSM; it is not asserted to be the brief's 'Mataur Canal / Daurala Distributary'.

## Q5. What are the recorded NASA climate / Earth-observation metrics for the parcel's coordinates?

```sql
-- Q5. Recorded NASA climate / Earth-observation metrics for the parcel's coordinates.
-- 5a: NASA POWER monthly summary (fill values are NULL and excluded from aggregates; fill days counted per variable)
SELECT to_char(obs_date, 'YYYY-MM')                          AS month,
       min(obs_date) AS first_day, max(obs_date) AS last_day,
       count(*)                                              AS days_requested,
       count(temp_c)                                         AS days_with_data,
       count(*) FILTER (WHERE temp_is_fill)                  AS temp_fill_days,
       count(*) FILTER (WHERE precip_is_fill)                AS precip_fill_days,
       count(*) FILTER (WHERE solar_is_fill)                 AS solar_fill_days,
       round(avg(temp_c), 2)                                 AS mean_temp_c,
       round(min(temp_c), 2)                                 AS min_daily_temp_c,
       round(max(temp_c), 2)                                 AS max_daily_temp_c,
       round(sum(precip_mm), 2)                              AS total_precip_mm,
       round(avg(solar_kwh_m2), 3)                           AS mean_solar_kwh_m2_day,
       string_agg(DISTINCT source_id, ',')                   AS source_id
FROM heuro.climate_observation
GROUP BY 1 ORDER BY 1
```

| month | first_day | last_day | days_requested | days_with_data | temp_fill_days | precip_fill_days | solar_fill_days | mean_temp_c | min_daily_temp_c | max_daily_temp_c | total_precip_mm | mean_solar_kwh_m2_day | source_id |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10 | 2026-10-01 | 2026-10-31 | 31 | 31 | 0 | 0 | 0 | 23.58 | 20.91 | 25.79 | 58.76 | 4.388 | SRC_POWER_OCT |
| 2026-11 | 2026-11-01 | 2026-11-30 | 30 | 30 | 0 | 0 | 1 | 21.07 | 17.69 | 23.57 | 0.00 | 3.820 | SRC_POWER_NOV_DEC |
| 2026-12 | 2026-12-01 | 2026-12-06 | 6 | 1 | 5 | 5 | 6 | 18.61 | 18.61 | 18.61 | 0.00 | NULL | SRC_POWER_NOV_DEC |

```sql
-- 5b: satellite observations (MODIS NDVI values and GIBS image references)
SELECT obs_date, product, ndvi, ndvi_original, is_fill, image_url, source_id
FROM heuro.satellite_observation
ORDER BY image_url IS NOT NULL, obs_date
```

| obs_date | product | ndvi | ndvi_original | is_fill | image_url | source_id |
|---|---|---|---|---|---|---|
| 2026-09-14 | MOD13Q1 250m_16_days_NDVI | 0.7053 | 7053 | False | NULL | SRC_MODIS_ORNL |
| 2026-09-30 | MOD13Q1 250m_16_days_NDVI | 0.7171 | 7171 | False | NULL | SRC_MODIS_ORNL |
| 2026-10-16 | MOD13Q1 250m_16_days_NDVI | 0.643 | 6430 | False | NULL | SRC_MODIS_ORNL |
| 2026-11-01 | MOD13Q1 250m_16_days_NDVI | 0.5342 | 5342 | False | NULL | SRC_MODIS_ORNL |
| 2026-10-16 | MODIS_Terra_NDVI_8Day | NULL | NULL | False | https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS=MODIS_Terra_NDVI_8Day&STYLES=&CRS=EPSG:4326&BBOX=29.10,77.67,29.18,77.76&WIDTH=512&HEIGHT=512&FORMAT=image/png&TIME=2026-10-16 | SRC_GIBS_NDVI8DAY |
| 2026-10-18 | MODIS_Terra_CorrectedReflectance_TrueColor | NULL | NULL | False | https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS=MODIS_Terra_CorrectedReflectance_TrueColor&STYLES=&CRS=EPSG:4326&BBOX=29.10,77.67,29.18,77.76&WIDTH=512&HEIGHT=512&FORMAT=image/png&TIME=2026-10-18 | SRC_GIBS_TRUECOLOR |

*Notes:* NASA POWER point 29.1378 N, 77.7162 E (the brief's coordinates). -999 fill values are stored as NULL and counted per variable in `temp_fill_days` / `precip_fill_days` / `solar_fill_days` (days NASA had not yet published; solar lags temperature, so a month can have full temperature but missing solar days). Solar converted MJ/m²/day ÷ 3.6. NDVI = MOD13Q1 raw × 0.0001 at the 250 m pixel containing the point; GIBS rows are image references.

## Q6. Show the relationship graph for the selected parcel.

SPARQL over `ontology/kg.ttl` (1487 triples incl. ontology):

```sparql
# Q6. Relationship graph for the selected parcel (SPARQL over ontology/heuro.ttl + ontology/kg.ttl).
PREFIX ho:   <https://example.org/heuro/ontology#>
PREFIX hd:   <https://example.org/heuro/id/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?predicate ?object ?objectLabel ?detail
WHERE {
  hd:P_118661_798 ?p ?object .
  FILTER (?p IN (ho:ownedBy, ho:locatedIn, ho:hasKhasra, ho:recordedInKhata, ho:near,
                 ho:hasClimateObservation, ho:observedIn, ho:hasMutation, ho:areaHectares))
  BIND (REPLACE(STR(?p), "^.*#", "") AS ?predicate)
  OPTIONAL { ?object rdfs:label ?l . FILTER (lang(?l) IN ("hi-Latn", "en", "")) }
  OPTIONAL { ?object ho:toAsset ?a . ?a rdfs:label ?al . ?object ho:distanceMetres ?d }
  OPTIONAL { ?object ho:value ?v }
  OPTIONAL { ?object ho:ndvi ?ndvi }
  OPTIONAL { ?object ho:meanTempC ?t }
  BIND (COALESCE(?al, ?l) AS ?objectLabel)
  BIND (COALESCE(CONCAT(STR(?d), " m"), CONCAT(STR(?v), " ha"), CONCAT("NDVI ", STR(?ndvi)),
                 CONCAT("mean T ", STR(?t), " °C"), "") AS ?detail)
}
ORDER BY ?predicate ?objectLabel
```

| predicate | object | objectLabel | detail |
|---|---|---|---|
| areaHectares | https://example.org/heuro/id/P_118661_798_area |  | 0.025 ha |
| hasClimateObservation | https://example.org/heuro/id/NASA_POWER_2026_10 | NASA POWER 2026-10 (daily T2M, PRECTOTCORR, ALLSKY_SFC_SW_DWN) | mean T 23.58 °C |
| hasClimateObservation | https://example.org/heuro/id/NASA_POWER_2026_11 | NASA POWER 2026-11 (daily T2M, PRECTOTCORR, ALLSKY_SFC_SW_DWN) | mean T 21.07 °C |
| hasClimateObservation | https://example.org/heuro/id/NASA_POWER_2026_12 | NASA POWER 2026-12 (daily T2M, PRECTOTCORR, ALLSKY_SFC_SW_DWN) | mean T 18.61 °C |
| hasKhasra | https://example.org/heuro/id/K_118661_798 |  |  |
| hasMutation | https://example.org/heuro/id/MUT_P_118661_798_2 | अन्य RK-518 30-7-25 |  |
| hasMutation | https://example.org/heuro/id/MUT_P_118661_798_1 | ऑनलाइन उत्तराधिकार 20211113800732002852 18-11-2021 |  |
| hasMutation | https://example.org/heuro/id/MUT_P_118661_798_3 | पुनर्स्थापना (restoration/stay order) |  |
| locatedIn | https://example.org/heuro/id/V_118661 | Mataur |  |
| near | https://example.org/heuro/id/NEAR_P_118661_798_Settlement_Daurala | Daurala | 2772.0 m |
| near | https://example.org/heuro/id/NEAR_P_118661_798_RailwayStation_Daurala | Daurala Railway Station | 1751.0 m |
| near | https://example.org/heuro/id/NEAR_P_118661_798_RailwayLine_Eastern_Dedicated_Freight_Corridor | Eastern Dedicated Freight Corridor | 364.0 m |
| near | https://example.org/heuro/id/NEAR_P_118661_798_River_Kali_Nadi | Kali Nadi | 3263.0 m |
| near | https://example.org/heuro/id/NEAR_P_118661_798_Road_MDR101W | MDR101W | 2044.0 m |
| near | https://example.org/heuro/id/NEAR_P_118661_798_Road_NH_334 | NH-334 | 218.0 m |
| near | https://example.org/heuro/id/NEAR_P_118661_798_Canal_canal_unnamed_in_OSM | canal (unnamed in OSM) | 3445.0 m |
| near | https://example.org/heuro/id/NEAR_P_118661_798_Drain_drain_ditch_unnamed_in_OSM | drain/ditch (unnamed in OSM) | 321.0 m |
| near | https://example.org/heuro/id/NEAR_P_118661_798_RailwayLine_rail_unnamed_in_OSM | rail (unnamed in OSM) | 87.0 m |
| observedIn | https://example.org/heuro/id/GIBS_MODIS_Terra_CorrectedReflectance_TrueColor_2026-10-18 |  |  |
| observedIn | https://example.org/heuro/id/GIBS_MODIS_Terra_NDVI_8Day_2026-10-16 |  |  |
| observedIn | https://example.org/heuro/id/MODIS_NDVI_A2026257 |  | NDVI 0.7053 |
| observedIn | https://example.org/heuro/id/MODIS_NDVI_A2026273 |  | NDVI 0.7171 |
| observedIn | https://example.org/heuro/id/MODIS_NDVI_A2026289 |  | NDVI 0.643 |
| observedIn | https://example.org/heuro/id/MODIS_NDVI_A2026305 |  | NDVI 0.5342 |
| ownedBy | https://example.org/heuro/id/O_ed297a7f | Ajeet Singh |  |
| ownedBy | https://example.org/heuro/id/O_9c2c3ce3 | Ankit Chauhan |  |
| ownedBy | https://example.org/heuro/id/O_6aa42057 | Anuradha Chauhan |  |
| ownedBy | https://example.org/heuro/id/O_291a60e3 | Avantika |  |
| ownedBy | https://example.org/heuro/id/O_e341255b | Bhoop Singh |  |
| ownedBy | https://example.org/heuro/id/O_11b22766 | Brajbala |  |
| ownedBy | https://example.org/heuro/id/O_09e2306a | Chauhal Singh |  |
| ownedBy | https://example.org/heuro/id/O_5efaac29 | Deepakshi Chauhan |  |
| ownedBy | https://example.org/heuro/id/O_47b8a089 | Jabar Singh |  |
| ownedBy | https://example.org/heuro/id/O_4cac8fdd | Pushpendar |  |
| ownedBy | https://example.org/heuro/id/O_16acd4c7 | Rajeev Kumar |  |
| ownedBy | https://example.org/heuro/id/O_606fd50c | Ran Singh |  |
| ownedBy | https://example.org/heuro/id/O_f6d97654 | Sanjeev Chauhan |  |
| ownedBy | https://example.org/heuro/id/O_d00c915a | Shanti Devi |  |
| ownedBy | https://example.org/heuro/id/O_a78ec70b | Vedant |  |
| ownedBy | https://example.org/heuro/id/O_91600b00 | Virendra Kumar Chauhan |  |
| recordedInKhata | https://example.org/heuro/id/KH_118661_155 | Khata 155 (Mataur) |  |

![Knowledge graph around P_118661_798](../ontology/kg_parcel_798.png)

*Provenance coverage:* 346 provenance rows across 12 sources (`heuro.provenance`, `heuro.source`).
