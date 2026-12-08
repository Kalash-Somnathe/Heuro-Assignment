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
ORDER BY po.share DESC, o.name_latin;
