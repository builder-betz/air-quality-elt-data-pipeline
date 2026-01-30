from dotenv import load_dotenv
import os
from elt_project.connectors.postgresql import PostgreSqlClient
from sqlalchemy import Table, MetaData, Column, Integer, String
from elt_project.assets.air_quality import (
    extract_sensors,
    extract_openaq_measurements,
    load
)
from elt_project.assets.metadata_logging import MetaDataLogging, MetaDataLoggingStatus
import yaml
from pathlib import Path
from elt_project.assets.pipeline_logging import PipelineLogging
from jinja2 import Environment, FileSystemLoader
from elt_project.assets.extract_load_transform import (
    extract_load,
    transform,
)
from elt_project.connectors.air_quality import AirQualityApiClient

def pipeline(config: dict, pipeline_logging: PipelineLogging):
    pipeline_logging.logger.info("Starting pipeline run")
    pipeline_logging.logger.info("Getting pipeline environment variables")
    API_KEY_OPENAQ = os.environ.get("API_KEY_OPENAQ")
    SRC_SERVER_NAME = os.environ.get("SRC_SERVER_NAME")
    SRC_DATABASE_NAME = os.environ.get("SRC_DATABASE_NAME")
    SRC_DB_USERNAME = os.environ.get("SRC_DB_USERNAME")
    SRC_DB_PASSWORD = os.environ.get("SRC_DB_PASSWORD")
    SRC_PORT = os.environ.get("SRC_PORT")
    TGT_SERVER_NAME = os.environ.get("TGT_SERVER_NAME")
    TGT_DATABASE_NAME = os.environ.get("TGT_DATABASE_NAME")
    TGT_DB_USERNAME = os.environ.get("TGT_DB_USERNAME")
    TGT_DB_PASSWORD = os.environ.get("TGT_DB_PASSWORD")
    TGT_PORT = os.environ.get("TGT_PORT")

    try:
        pipeline_logging.logger.info("Creating source client")
        source_postgresql_client = PostgreSqlClient(
            server_name=SRC_SERVER_NAME,
            database_name=SRC_DATABASE_NAME,
            username=SRC_DB_USERNAME,
            password=SRC_DB_PASSWORD,
            port=SRC_PORT,
        )
        pipeline_logging.logger.info("Creating target client")
        target_postgresql_client = PostgreSqlClient(
            server_name=TGT_SERVER_NAME,
            database_name=TGT_DATABASE_NAME,
            username=TGT_DB_USERNAME,
            password=TGT_DB_PASSWORD,
            port=TGT_PORT,
        )

#####################################################################################
#                                    EXTRACT
#####################################################################################

        # Extract CSV
        pipeline_logging.logger.info("Extracting data from CSV file/s")
        df_sensors = extract_sensors(
            sensors_path=config.get("sensors_path")
        )

        # Extract OpenAQ API
        pipeline_logging.logger.info("Extracting data from OpenAQ API")
        api_aq_raw_table_name=config.get("api_aq_raw_table_name")
        air_quality_api_client = AirQualityApiClient(api_key=API_KEY_OPENAQ)
        sensors_dict = df_sensors.to_dict(orient='records')
        df_measurements, measurement_counts = extract_openaq_measurements(
            air_quality_client=air_quality_api_client,
            sensors=sensors_dict,
            postgresql_client=target_postgresql_client,
            table_name=api_aq_raw_table_name
        )
        for sensor_id, count in measurement_counts.items():
            pipeline_logging.logger.info(f"Sensor {sensor_id}: {count} measurements")
        pipeline_logging.logger.info(f"Total measurements collected: {len(df_measurements)}")

        # Extract and load from DB to DB
        pipeline_logging.logger.info("Extracting data from Database")
        extract_template_environment = Environment(
            loader=FileSystemLoader(
                pipeline_config.get("config").get("extract_template_path")
            )
        )
        pipeline_logging.logger.info("Perform extract and load from database")
        extract_load(
            template_environment=extract_template_environment,
            source_postgresql_client=source_postgresql_client,
            target_postgresql_client=target_postgresql_client,
        )


#####################################################################################
#                                     LOAD
#####################################################################################
        pipeline_logging.logger.info("Loading data to postgres")
        metadata = MetaData()

        # Load CSV
        sensors_table = Table(
            "sensors",
            metadata,
            Column("location_id", Integer),
            Column("name", String),
            Column("locality", String),
            Column("timezone", String),
            Column("country_id", Integer),
            Column("country_code", String),
            Column("country_name", String),
            Column("sensor_id", Integer, primary_key=True),
        )
        load(
            df=df_sensors,
            postgresql_client=target_postgresql_client,
            table=sensors_table,
            metadata=metadata,
            load_method="overwrite",
        )

        # Load OpenAQ API
        air_quality_table = Table(
            api_aq_raw_table_name,
            metadata,
            Column("value", String),
            Column("coordinates", String),
            Column("sensor.id", String),
            Column("parameter.id", String),
            Column("parameter.name", String),
            Column("parameter.units", String),
            Column("period.interval", String),
            Column("coverage.datetimeFrom.utc", String),
            Column("coverage.datetimeFrom.local", String),
            Column("coverage.datetimeTo.utc", String),
            Column("coverage.datetimeTo.local", String),
        )
        load(
            df=df_measurements,
            postgresql_client=target_postgresql_client,
            table=air_quality_table,
            metadata=metadata,
            load_method="insert",
        )


#####################################################################################
#                                  TRANSFORM
#####################################################################################
        pipeline_logging.logger.info("Transforming data to postgres")

        transform_template_environment = Environment(
            loader=FileSystemLoader(
                pipeline_config.get("config").get("transform_template_path")
            )
        )

        # Staging air_quality table
        table_name = config.get("api_aq_stg_table_name")
        staging_transform_sql_template = transform_template_environment.get_template(
            f"{table_name}.sql"
        )
        transform(
            table_name=table_name,
            postgresql_client=target_postgresql_client,
            sql_template=staging_transform_sql_template
        )
        pipeline_logging.logger.info(f"{table_name} is loaded successfully")

        # Serving pm25_exposure_serving table
        table_name = config.get("serving_table_name")
        serving_transform_sql_template = transform_template_environment.get_template(
            f"{table_name}.sql"
        )
        transform(
            table_name=table_name,
            postgresql_client=target_postgresql_client,
            sql_template=serving_transform_sql_template
        )
        pipeline_logging.logger.info(f"{table_name} is loaded successfully")
        pipeline_logging.logger.info("Pipeline run successful")
    except BaseException as e:
        pipeline_logging.logger.error(f"Pipeline failed with exception {e}")
        metadata_logging.log(
            status=MetaDataLoggingStatus.RUN_FAILURE, logs=pipeline_logging.get_logs()
        )
        pipeline_logging.logger.handlers.clear()

def run_pipeline_schedule(
    pipeline_name: str,
    postgresql_logging_client: PostgreSqlClient,
    pipeline_config: dict,
):
    pipeline_logging = PipelineLogging(
        pipeline_name=pipeline_name,
        log_folder_path=pipeline_config.get("config").get("log_folder_path"),
    )
    metadata_logger = MetaDataLogging(
        pipeline_name=pipeline_name,
        postgresql_client=postgresql_logging_client,
        config=pipeline_config.get("config"),
    )
    try:
        metadata_logger.log()  # log start
        pipeline(
            config=pipeline_config.get("config"), pipeline_logging=pipeline_logging
        )
        metadata_logger.log(
            status=MetaDataLoggingStatus.RUN_SUCCESS, logs=pipeline_logging.get_logs()
        )  # log end
        pipeline_logging.logger.handlers.clear()
    except BaseException as e:
        pipeline_logging.logger.error(f"Pipeline run failed. See detailed logs: {e}")
        metadata_logger.log(
            status=MetaDataLoggingStatus.RUN_FAILURE, logs=pipeline_logging.get_logs()
        )  # log error
        pipeline_logging.logger.handlers.clear()


if __name__ == "__main__":
    
    load_dotenv()
    LOGGING_SERVER_NAME = os.environ.get("LOGGING_SERVER_NAME")
    LOGGING_DATABASE_NAME = os.environ.get("LOGGING_DATABASE_NAME")
    LOGGING_USERNAME = os.environ.get("LOGGING_USERNAME")
    LOGGING_PASSWORD = os.environ.get("LOGGING_PASSWORD")
    LOGGING_PORT = os.environ.get("LOGGING_PORT")
 
    postgresql_logging_client = PostgreSqlClient(
        server_name=LOGGING_SERVER_NAME,
        database_name=LOGGING_DATABASE_NAME,
        username=LOGGING_USERNAME,
        password=LOGGING_PASSWORD,
        port=LOGGING_PORT,
    )

    # get config variables
    yaml_file_path = __file__.replace(".py", ".yaml")
    if Path(yaml_file_path).exists():
        with open(yaml_file_path) as yaml_file:
            pipeline_config = yaml.safe_load(yaml_file)
            PIPELINE_NAME = pipeline_config.get("name")
    else:
        raise Exception(
            f"Missing {yaml_file_path} file! Please create the yaml file with at least a `name` key for the pipeline name."
        )

    run_pipeline_schedule(
        pipeline_name=PIPELINE_NAME,
        postgresql_logging_client=postgresql_logging_client,
        pipeline_config=pipeline_config,
    )

