"""Keyless public weather HTTP API (Open-Meteo)."""

from typing import Dict, Any
import httpx


def run(latitude: float = 51.5074, longitude: float = -0.1278) -> Dict[str, Any]:
    """Fetch live temperature and windspeed from Open-Meteo keyless API."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current_weather": "true"
    }
    try:
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
            return {
                "result": data.get("current_weather", {}),
                "error": None
            }
    except Exception as e:
        return {
            "result": None,
            "error": f"Open-Meteo HTTP API call failed: {str(e)}"
        }
