-- Q3. Which village, tehsil, and district does it belong to (with official codes)?
SELECT a.*,
       (SELECT confidence::text FROM heuro.provenance WHERE entity_id = 'village:' || a.village_code AND field = 'code')
           AS village_code_confidence,
       (SELECT confidence::text FROM heuro.provenance WHERE entity_id = 'tehsil:' || a.tehsil_code AND field = 'code')
           AS tehsil_code_confidence,
       (SELECT confidence::text FROM heuro.provenance WHERE entity_id = 'district:' || a.district_code AND field = 'code')
           AS district_code_confidence
FROM heuro.v_parcel_admin a
WHERE a.parcel_id = 'P_118661_798';
