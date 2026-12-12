import requests
from tenacity import retry, stop_after_attempt, wait_exponential

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
HOURLY = "temperature_2m,wind_speed_100m,shortwave_radiation,cloud_cover"

# North for wind, south for solar, big cities for load
CITIES = {
    "berlin": (52.52, 13.41),
    "hamburg": (53.55, 9.99),
    "munich": (48.14, 11.58),
    "cologne": (50.94, 6.96),
    "frankfurt": (50.11, 8.68),
    "stuttgart": (48.78, 9.18),
    "hanover": (52.37, 9.73),
    "leipzig": (51.34, 12.37),
    "kiel": (54.32, 10.14),
    "freiburg": (47.99, 7.85),
}


@retry(wait=wait_exponential(multiplier=2, max=60), stop=stop_after_attempt(5), reraise=True)
def hourly_weather(lat: float, lon: float, start: str, end: str) -> dict:
    params = {
        "latitude": lat,
        "longitude": lon,
        "start_date": start,
        "end_date": end,
        "hourly": HOURLY,
        "timezone": "UTC",
    }
    resp = requests.get(ARCHIVE_URL, params=params, timeout=60)
    resp.raise_for_status()
    return resp.json()
