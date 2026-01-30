# Project 1: Air Quality ELT Solution


## Table of Contents<br>
- [Objective](#objective)
- [Consumers](#consumers)
- [Questions](#questions)
- [Source datasets](#source-datasets)<br>
- [Solution architecture](#solution-architecture)<br>
- [Setting up source database](#setting-up-source-database)<br>
- [Running pipeline locally with Docker](#running-pipeline-locally-with-docker)<br>
- [Running pipeline locally without Docker](#running-pipeline-locally-without-docker)<br>
- [Running Unit Tests](#running-unit-tests)<br>
- [Lessons Learnt](#lessons-learnt)<br>
- [Technical Debt and Improvement Opportunities](#technical-debt-and-improvement-opportunities)<br>


## Objective

The objective of our project is to build a dataset about the air quality in Australian capital cities. To achieve this, we have built an end-to-end data pipeline. The pipeline pulls data from 3 sources (Air Quality API, Sensors CSV, and Population Database) and transforms them into a single serving layer which can be used for analytics.

[🔝 Return to TOC](#table-of-contents)


## Consumers

The users of our datasets are Data Analysts, Data Scientists and any other stakeholders looking for insights about the air quality of Australian capital cities.

[🔝 Return to TOC](#table-of-contents)


## Questions

- Which city has the highest pollution?
- How does air quality compare historically across cities?
- What times of year show the worst pollution?
- How often do cities go above safe limits?
- What is the population-weighted exposure index per city?

[🔝 Return to TOC](#table-of-contents)


## Source datasets

| Source name | Source type | Source documentation |
| - | - | - |
| OpenAQ Air Quality API | REST API (Live Dataset) | https://api.openaq.org/docs |
| Sensors | CSV (Static Dataset) | https://api.openaq.org/docs |
| Population database | PostgreSQL database (Static Dataset) | https://www.postgresql.org/ftp/projects/pgFoundry/dbsamples/world/world-1.0/ |

[🔝 Return to TOC](#table-of-contents)


## Solution architecture

The pipeline script was written in Python using various third-party libraries. This was an ELT pipeline, with the transforms resulting in 3 data layers: raw, staging and serving. The application was then containerised in Docker and deployed as a scheduled task (hourly) in AWS ECS. Various other AWS services were used in the project, including ECR, S3, RDS, IAM and Cloudwatch.

- Extraction patterns used:
    - Incremental extract
    - Full extract
- Loading patterns used:
    - Incremental load (Insert)
    - Full load (Overwrite)
    - Upsert load
- Data transformations applied:
    - Joins
    - Calculations
    - Type casting
    - Renaming
    - Aggregations

![images/presentation-arch-diagram_v1.0.drawio.png](images/presentation-arch-diagram_v1.0.drawio.png)

[🔝 Return to TOC](#table-of-contents)


## Setting up source database
Follow the steps below to install the city_population table in your Postgresql instance.

1. Select an existing server or create a new server
2. Create a new database within your server, give it any name you wish e.g. postgres_src
3. Select the database
4. Select Tools > Restore
5. Configure Restore:
   - Change Format to "Directory"
   - Change Filename to the database/city_population folder
6. Select Restore. You should see a success message.

[🔝 Return to TOC](#table-of-contents)


## Running pipeline locally with Docker

1. Ensure `.env` file is configured correctly and placed in the `/solution` directory
2. `cd` into to the `/solution` directory and build Docker image: e.g. `docker image build -t air_quality:latest .`
3. Spin up a container from the image: e.g. `docker container run --env-file .env air_quality:latest`
4. You should now see the pipeline running with logs printed to `stdout` 

```command
(project-01) bettina@BETTINAs-MacBook-Pro app % python -m elt_project.pipelines.air_quality
2025-10-14 02:36:45,981 - air_quality - INFO - Starting pipeline run
2025-10-14 02:36:45,982 - air_quality - INFO - Getting pipeline environment variables
2025-10-14 02:36:45,982 - air_quality - INFO - Creating source client
2025-10-14 02:36:45,983 - air_quality - INFO - Creating target client
2025-10-14 02:36:45,984 - air_quality - INFO - Extracting data from CSV file/s
2025-10-14 02:36:45,990 - air_quality - INFO - Extracting data from OpenAQ API
2025-10-14 02:36:48,854 - air_quality - INFO - Sensor 1562167: 0 measurements
2025-10-14 02:36:48,854 - air_quality - INFO - Sensor 9458479: 1 measurements
2025-10-14 02:36:48,854 - air_quality - INFO - Sensor 7200405: 1 measurements
2025-10-14 02:36:48,854 - air_quality - INFO - Sensor 7671928: 1 measurements
2025-10-14 02:36:48,854 - air_quality - INFO - Total measurements collected: 3
2025-10-14 02:36:48,854 - air_quality - INFO - Extracting data from Database
2025-10-14 02:36:48,854 - air_quality - INFO - Perform extract and load from database
2025-10-14 02:36:51,667 - air_quality - INFO - Loading data to postgres
2025-10-14 02:36:52,264 - air_quality - INFO - Transforming data to postgres
2025-10-14 02:36:52,364 - air_quality - INFO - air_quality_staging is loaded successfully
2025-10-14 02:36:52,456 - air_quality - INFO - pm25_exposure_serving is loaded successfully
2025-10-14 02:36:52,456 - air_quality - INFO - Pipeline run successful
```

[🔝 Return to TOC](#table-of-contents)

## Running pipeline locally without Docker

1. Create and activate a virtual environment using `conda` (or similar tools)
2. `cd` into the `/solution` folder and install packages in your virtual environment: `pip install -r requirements.txt`
2. Ensure `.env` file is configured correctly and placed in the `/solution/app` directory
3. `cd` into to the `/solution/app` directory and run the pipeline script: `python -m elt_project.pipelines.air_quality`
4. You should now see the pipeline running with logs printed to `stdout` 

## Running Unit Tests

1. Create and activate a virtual environment using `conda` (or similar tools)
2. `cd` into the `/solution` folder and install packages in your virtual environment: `pip install -r requirements.txt`
2. Ensure `.env` file is configured correctly and placed in the `/solution/app` directory
3. `cd` into to the `/solution/app/elt_project_tests` directory and run the Pytest tests: `pytest`
4. You should now see the test results printed to `stdout`

```command
(project-01) bettina@BETTINAs-MacBook-Pro elt_project_tests % pytest
===================================================== test session starts =====================================================
platform darwin -- Python 3.9.23, pytest-7.1.2, pluggy-1.6.0
rootdir: /Users/bettina/Documents/git/decamp-project-01/solution/app/elt_project_tests
plugins: anyio-4.11.0
collected 5 items

assets/test_air_quality.py ..                                                                                           [ 40%]
connectors/test_postgresql.py ...                                                                                       [100%]

====================================================== 5 passed in 0.54s ======================================================
```
[🔝 Return to TOC](#table-of-contents)


## Lessons Learnt

- Deploy early = avoid last-minute surprises
- Clear team roles = saved us a lot of time
- Build modular code = easier to test everything
- Pagination = understand any page limits when fetching data from API to ensure completeness
- Primary Key check = ensure it exist in source tables for upsert to work
- Enable Debug mode = helpful to step into the code and inspect variables/objects

[🔝 Return to TOC](#table-of-contents)


## Technical Debt and Improvement Opportunities

- Add configurable page limit in YAML (default 100, adjustable up to 1000 as per reference guide).
- For Air Quality API, load all columns into the raw target table, then apply casting and column selection in the staging layer.
- For transformations, switch to incremental load instead of full loads to optimize performance and efficiency.
- A small amount of null values seem to be loading into the raw air quality table

[🔝 Return to TOC](#table-of-contents)


## Sample queries to answer business questions
```sql
-- 1. Which city has the highest pollution?
SELECT 
    city,
    AVG(value) as avg_pm25,
    MAX(value) as max_pm25,
    COUNT(*) as reading_count
FROM pm25_exposure_serving
GROUP BY city
ORDER BY avg_pm25 DESC
LIMIT 10;

-- 2. How does air quality compare historically across cities?
SELECT 
    city,
    DATE_TRUNC('month', date) as month,
    AVG(value) as avg_pm25,
    MIN(value) as min_pm25,
    MAX(value) as max_pm25,
    STDDEV(value) as std_dev_pm25
FROM pm25_exposure_serving
GROUP BY city, DATE_TRUNC('month', date)
ORDER BY city, month;

-- 3. What times of year show the worst pollution?
SELECT 
    EXTRACT(MONTH FROM date) as month,
    TO_CHAR(date, 'Month') as month_name,
    AVG(value) as avg_pm25,
    MAX(value) as max_pm25,
    COUNT(DISTINCT city) as cities_measured
FROM pm25_exposure_serving
GROUP BY EXTRACT(MONTH FROM date), TO_CHAR(date, 'Month')
ORDER BY avg_pm25 DESC;

-- 4. How often do cities go above safe limits?
-- (WHO guideline: 24-hour mean should not exceed 15 μg/m³)
SELECT 
    city,
    COUNT(*) as total_readings,
    SUM(CASE WHEN value > 15 THEN 1 ELSE 0 END) as readings_above_limit,
    ROUND(100.0 * SUM(CASE WHEN value > 15 THEN 1 ELSE 0 END) / COUNT(*), 2) as pct_above_limit,
    AVG(CASE WHEN value > 15 THEN value ELSE NULL END) as avg_when_above_limit
FROM pm25_exposure_serving
GROUP BY city
ORDER BY pct_above_limit DESC;

-- 5. What is the population-weighted exposure index per city?
SELECT 
    city,
    population,
    AVG(value) as avg_pm25,
    AVG(pm25_exposure_index) as avg_exposure_index,
    SUM(pm25_exposure_index) / COUNT(*) as weighted_exposure_per_reading,
    MAX(pm25_exposure_index) as max_exposure_index,
    MIN(pm25_exposure_index) as min_exposure_index
FROM pm25_exposure_serving
GROUP BY city, population
ORDER BY avg_exposure_index DESC;