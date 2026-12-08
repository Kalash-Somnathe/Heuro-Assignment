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
GROUP BY 1 ORDER BY 1;
-- 5b: satellite observations (MODIS NDVI values and GIBS image references)
SELECT obs_date, product, ndvi, ndvi_original, is_fill, image_url, source_id
FROM heuro.satellite_observation
ORDER BY image_url IS NOT NULL, obs_date;
