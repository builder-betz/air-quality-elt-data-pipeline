SELECT
	aqs.sensor_id,
	aqs.coverage_datetime_from_utc,
	CAST(aqs.coverage_datetime_from_utc as date) as date,
	CAST(aqs.coverage_datetime_from_utc as time) as time,
	aqs.value,
	s.name AS city,
	cp.population,
	aqs.value * cp.population AS pm25_exposure_index
	
FROM
	air_quality_staging aqs
LEFT JOIN sensors s on aqs.sensor_id = s.sensor_id
LEFT JOIN city_population cp on s.name = cp.name
WHERE value IS NOT NULL
ORDER BY aqs.coverage_datetime_from_utc ASC