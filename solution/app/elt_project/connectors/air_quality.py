import requests


class AirQualityApiClient:
    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError("API key must be provided.")
        self.api_key = api_key
        self.base_url = "https://api.openaq.org/v3"
        self.headers = {"X-API-Key": self.api_key}

    def get_measurements(
        self,
        sensor_id: str,
        start_time: str,
        end_time: str
    ) -> list[dict]:
        """
        Fetch hourly measurements from the OpenAQ API for a given sensor.

        Args:
            sensor_id: OpenAQ sensor ID.
            start_time: ISO format datetime string (UTC).
            end_time: ISO format datetime string (UTC).

        Returns:
            List of measurement dicts.

        Raises:
            Exception if request fails or returns no data.
        """
        url = f"{self.base_url}/sensors/{sensor_id}/measurements/hourly"
        params = {
            "datetime_from": start_time,
            "datetime_to": end_time,
        }

        response = requests.get(url, headers=self.headers, params=params)

        if response.status_code != 200:
            raise Exception(
                f"Failed to fetch measurements for sensor {sensor_id}. "
                f"Status code: {response.status_code}. Response: {response.text}"
            )

        return response.json().get("results", [])
