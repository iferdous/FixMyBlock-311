-- Run each read-only statement separately through the public CARTO SQL API.

-- schema
SELECT * FROM public_cases_fc LIMIT 0;

-- summary
SELECT count(*) AS total, count(DISTINCT service_request_id) AS distinct_request_ids, count(*) FILTER (WHERE service_code='SR-IR01' AND service_name='Information Request' AND service_type='Information Request') AS information_requests, count(*) FILTER (WHERE (service_code IS NOT DISTINCT FROM 'SR-IR01' OR service_name IS NOT DISTINCT FROM 'Information Request' OR service_type IS NOT DISTINCT FROM 'Information Request') AND (service_code IS DISTINCT FROM 'SR-IR01' OR service_name IS DISTINCT FROM 'Information Request' OR service_type IS DISTINCT FROM 'Information Request')) AS information_conflicts, min(requested_datetime) AS earliest_created, max(requested_datetime) AS latest_created, max(updated_datetime) AS latest_updated, COUNT(*) FILTER (WHERE updated_datetime IS NULL) AS missing_update_time FROM public_cases_fc;

-- top
SELECT service_name,count(*) AS n FROM public_cases_fc GROUP BY service_name ORDER BY n DESC, service_name LIMIT 30;

-- statuses
SELECT status,count(*) AS n FROM public_cases_fc GROUP BY status ORDER BY n DESC,status;

-- coords
SELECT count(*) FILTER (WHERE lat IS NULL OR lon IS NULL) AS missing_either, count(*) FILTER (WHERE (lat IS NULL) <> (lon IS NULL)) AS partial_pairs, count(*) FILTER (WHERE zipcode IS NULL OR zipcode !~ '^[0-9]{5}$') AS missing_or_invalid_zip, min(lat) AS min_lat, max(lat) AS max_lat,min(lon) AS min_lon,max(lon) AS max_lon,count(*) FILTER (WHERE lat NOT BETWEEN 39.8 AND 40.2 OR lon NOT BETWEEN -75.35 AND -74.9) AS outside_guardrails,date_trunc('day',max(requested_datetime)) AS most_recent_day FROM public_cases_fc WHERE service_code IS DISTINCT FROM 'SR-IR01';

-- candidate_month
SELECT count(*) AS total, count(*) FILTER (WHERE service_code='SR-IR01') AS info, count(DISTINCT service_request_id) AS request_ids, count(*) FILTER (WHERE service_code IS DISTINCT FROM 'SR-IR01' AND (lat IS NULL OR lon IS NULL)) AS tickets_missing_location FROM public_cases_fc WHERE requested_datetime >= '2026-10-01 00:00:00 America/New_York'::timestamptz AND requested_datetime < '2026-11-01 00:00:00 America/New_York'::timestamptz;

-- updates
WITH max_time AS (SELECT max(updated_datetime) AS latest FROM public_cases_fc) SELECT count(*) FILTER (WHERE requested_datetime < max_time.latest - INTERVAL '30 days') AS older_requests_updated FROM public_cases_fc,max_time WHERE updated_datetime >= max_time.latest - INTERVAL '7 days';

-- ranges
SELECT CASE WHEN requested_datetime < '2014-12-08' THEN 'before documented coverage' ELSE 'documented coverage' END AS scope,count(*) AS total,count(*) FILTER (WHERE service_code='SR-IR01') AS info FROM public_cases_fc GROUP BY 1 ORDER BY 1;

-- filter
SELECT count(*) FILTER (WHERE service_code='SR-IR01' OR service_name IN ('Information Request','Directory Assistance') OR service_type IN ('Information Request','Directory Assistance - IR')) AS info_total, count(*) FILTER (WHERE service_name='Directory Assistance' OR service_type='Directory Assistance - IR') AS directory_total, count(*) FILTER (WHERE service_type='Information Request' AND service_name IS DISTINCT FROM 'Information Request' AND service_code IS DISTINCT FROM 'SR-IR01') AS type_only_info, count(*) FILTER (WHERE service_code IS DISTINCT FROM 'SR-IR01' AND service_name NOT IN ('Information Request','Directory Assistance') AND (service_type IS NULL OR service_type NOT IN ('Information Request','Directory Assistance - IR'))) AS complementary_count FROM public_cases_fc;
