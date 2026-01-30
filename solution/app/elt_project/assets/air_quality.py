import pandas as pd
from pathlib import Path
from sqlalchemy import Table, MetaData
from elt_project.connectors.postgresql import PostgreSqlClient
from datetime import datetime, timezone, timedelta
from elt_project.connectors.air_quality import AirQualityApiClient


def extract_sensors(sensors_path: Path) -> pd.DataFrame:
    """
    Extract sensor data from a CSV file.

    Args:
        sensors_path: Path to the CSV file.

    Returns:
        DataFrame with sensor data.
    """
    df = pd.read_csv(sensors_path)
    return df

def extract_openaq_measurements(
    air_quality_client: AirQualityApiClient,
    sensors: list[dict],
    postgresql_client: PostgreSqlClient,
    table_name: str
) -> tuple[pd.DataFrame, dict]:
    """
    Extract OpenAQ measurements for multiple sensors using the AirQualityApiClient.

    Args:
        air_quality_client: Instance of AirQualityApiClient.
        sensors: List of sensor dicts with 'sensor_id' keys.

    Returns:
        Tuple of:
            - DataFrame of normalized measurement records
            - Dict mapping sensor_id to count of measurements retrieved
    """
    now = datetime.now(timezone.utc)
    yesterday = now - timedelta(days=1)

    # Extract measurements dynamically, based on the most recent successful load date/time
    try:
        if postgresql_client.table_exists(table_name):
            sql = f'SELECT MAX("coverage.datetimeTo.utc") AS max_datetime FROM {table_name}'
            result = postgresql_client.run_sql(sql)
            max_datetime_str = result[0]["max_datetime"] if result and result[0]["max_datetime"] else None
            if max_datetime_str:
                max_datetime = pd.to_datetime(max_datetime_str, utc=True)
                start_time_dt = max_datetime + timedelta(seconds=1)
            else:
                start_time_dt = yesterday  # fallback if no data in DB yet
        else: 
            start_time_dt = yesterday  # fallback if table not in DB yet
    except Exception as e:
        print(f"Failed to get max datetime from DB: {e}")
        start_time_dt = yesterday  # fallback if query fails

    start_time = start_time_dt.isoformat().replace("+00:00", "Z")
    end_time = now.isoformat().replace("+00:00", "Z")

    measurements = []
    measurement_counts = {}

    for sensor in sensors:
        sensor_id = sensor.get("sensor_id")
        try:
            records = air_quality_client.get_measurements(
                sensor_id=sensor_id,
                start_time=start_time,
                end_time=end_time,
            )
        except Exception as e:
            print(f"Error fetching data for sensor {sensor_id}: {e}")
            measurement_counts[sensor_id] = 0
            continue

        measurement_counts[sensor_id] = len(records)

        for record in records:
            record["sensor.id"] = sensor_id
            measurements.append(record)

    if not measurements:
        return pd.DataFrame(), measurement_counts

    df_measurements = pd.json_normalize(measurements)

    selected_cols = [
        "value",
        "coordinates",
        "sensor.id",
        "parameter.id",
        "parameter.name",
        "parameter.units",
        "period.interval",
        "coverage.datetimeFrom.utc",
        "coverage.datetimeFrom.local",
        "coverage.datetimeTo.utc",
        "coverage.datetimeTo.local"
    ]

    existing_cols = [col for col in selected_cols if col in df_measurements.columns]
    if not existing_cols:
        return pd.DataFrame(), measurement_counts

    df_measurements = df_measurements[existing_cols].astype(str)

    return df_measurements, measurement_counts


def load(
    df: pd.DataFrame,
    postgresql_client: PostgreSqlClient,
    table: Table,
    metadata: MetaData,
    load_method: str = "overwrite",
) -> None:
    """
    Load DataFrame into PostgreSQL table.

    Args:
        df: DataFrame to load.
        postgresql_client: PostgreSQL client instance.
        table: SQLAlchemy Table object.
        metadata: SQLAlchemy MetaData object.
        load_method: One of 'insert', 'upsert', 'overwrite'.
    """
    if load_method == "insert":
        postgresql_client.insert(
            data=df.to_dict(orient="records"), table=table, metadata=metadata
        )
    elif load_method == "upsert":
        postgresql_client.upsert(
            data=df.to_dict(orient="records"), table=table, metadata=metadata
        )
    elif load_method == "overwrite":
        postgresql_client.overwrite(
            data=df.to_dict(orient="records"), table=table, metadata=metadata
        )
    else:
        raise Exception(
            "Invalid load_method. Must be one of: ['insert', 'upsert', 'overwrite']"
        )
