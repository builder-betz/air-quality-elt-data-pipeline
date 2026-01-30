{% set config = {
    "extract_type": "full",
    "source_table_name": "city_population"
} %}

select
    id,
    name,
    countrycode,
    district,
    population
from
    {{ config["source_table_name"] }}