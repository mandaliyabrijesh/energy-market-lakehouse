import time

from . import energy_charts, open_meteo, storage


def ingest_energy(start: str, end: str) -> list[str]:
    keys = [
        storage.write_json(
            "energy_charts", "public_power", start, end, energy_charts.public_power(start, end)
        )
    ]
    time.sleep(31)  # stay under ~2 requests/minute
    keys.append(
        storage.write_json(
            "energy_charts", "day_ahead_price", start, end, energy_charts.day_ahead_price(start, end)
        )
    )
    return keys


def ingest_weather(start: str, end: str) -> list[str]:
    keys = []
    for city, (lat, lon) in open_meteo.CITIES.items():
        payload = open_meteo.hourly_weather(lat, lon, start, end)
        payload["city"] = city
        keys.append(storage.write_json("open_meteo", "hourly_weather", start, end, payload, tag=city))
    return keys
