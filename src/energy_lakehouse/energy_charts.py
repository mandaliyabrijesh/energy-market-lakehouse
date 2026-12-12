import time

import requests
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_fixed

BASE_URL = "https://api.energy-charts.info/v2"


class RateLimited(Exception):
    pass


@retry(
    retry=retry_if_exception_type((RateLimited, requests.ConnectionError, requests.Timeout)),
    wait=wait_fixed(5),
    stop=stop_after_attempt(6),
    reraise=True,
)
def _get(path: str, params: dict) -> dict:
    resp = requests.get(f"{BASE_URL}/{path}", params=params, timeout=60)
    if resp.status_code == 429:
        time.sleep(int(resp.headers.get("Retry-After", 60)))
        raise RateLimited(path)
    resp.raise_for_status()
    return resp.json()


def public_power(start: str, end: str, country: str = "de") -> dict:
    return _get("public_power", {"country": country, "start": start, "end": end})


def day_ahead_price(start: str, end: str, bzn: str = "DE-LU") -> dict:
    return _get("price", {"bzn": bzn, "start": start, "end": end})
