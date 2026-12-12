from energy_lakehouse import energy_charts


def test_public_power_passes_params(requests_mock):
    requests_mock.get(f"{energy_charts.BASE_URL}/public_power", json={"data": []})
    energy_charts.public_power("2026-12-01", "2026-12-01")
    assert requests_mock.last_request.qs == {
        "country": ["de"],
        "start": ["2026-12-01"],
        "end": ["2026-12-01"],
    }


def test_retries_after_429(requests_mock, monkeypatch):
    monkeypatch.setattr(energy_charts.time, "sleep", lambda s: None)
    requests_mock.get(
        f"{energy_charts.BASE_URL}/price",
        [
            {"status_code": 429, "headers": {"Retry-After": "1"}},
            {"json": {"data": [1]}},
        ],
    )
    assert energy_charts.day_ahead_price("2026-12-01", "2026-12-01") == {"data": [1]}
