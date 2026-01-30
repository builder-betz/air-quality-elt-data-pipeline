from elt_project.assets.air_quality import extract_sensors
import pandas as pd


sensors = pd.read_csv("./data/air_quality/sensors.csv")

def test_sensors_not_empty():
    expected_min_row_count = 1
    actual_row_count = len(sensors)
    assert actual_row_count >= expected_min_row_count

def test_sensors_col_count():
    expected_col_count = 8
    actual_col_count = len(sensors.columns)
    assert  actual_col_count == expected_col_count