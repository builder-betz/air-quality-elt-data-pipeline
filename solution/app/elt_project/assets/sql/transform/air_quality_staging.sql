{% set config = {
    "extract_type": "full",
    "source_table_name": "air_quality_raw"
} %}

SELECT 
    CAST(value AS NUMERIC(10,2)) AS value,
    coordinates AS coordinates,
    CAST("sensor.id" AS INTEGER) AS sensor_id,
    CAST("parameter.id" AS INTEGER) AS parameter_id,
    "parameter.name" AS parameter_name,
    "parameter.units" AS parameter_units,
    CAST("period.interval" AS INTERVAL) AS period_interval,
    CAST("coverage.datetimeFrom.utc" AS TIMESTAMP) AS coverage_datetime_from_utc,
    CAST("coverage.datetimeFrom.local" AS TIMESTAMPTZ) AS coverage_datetime_from_local,
    CAST("coverage.datetimeTo.utc" AS TIMESTAMP) AS coverage_datetime_to_utc,
    CAST("coverage.datetimeTo.local" AS TIMESTAMPTZ) AS coverage_datetime_to_local
FROM 
    {{ config["source_table_name"] }}
WHERE value IS NOT NULL
ORDER BY coverage_datetime_from_utc asc