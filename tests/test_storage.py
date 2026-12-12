from energy_lakehouse.storage import bronze_key


def test_bronze_key_layout():
    key = bronze_key("energy_charts", "public_power", "2026-12-01", "2026-12-01")
    assert key.startswith("energy_charts/public_power/start_date=2026-12-01/2026-12-01_2026-12-01_")
    assert key.endswith("Z.json")


def test_bronze_key_with_tag():
    key = bronze_key("open_meteo", "hourly_weather", "2026-11-01", "2026-11-07", tag="berlin")
    assert "_berlin_" in key
