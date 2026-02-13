"""OpenWeatherMap client."""
from __future__ import annotations

import requests
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from .cache import WeatherCache
from .config import AppConfig

BASE_URL = "https://api.openweathermap.org/data/2.5"


class WeatherClient:
    def __init__(self, config: AppConfig, session: Optional[requests.Session] = None) -> None:
        self.config = config
        self.session = session or requests.Session()
        cache_file = config.cache_file
        self.cache = WeatherCache(cache_file, ttl_seconds=config.cache_ttl_seconds) if cache_file else None

    def _cache_key(self, endpoint: str, params: Dict[str, Any]) -> str:
        # Sort params to get a stable key.
        items = ",".join(f"{k}={v}" for k, v in sorted(params.items()))
        return f"{endpoint}?{items}"

    def _request(self, endpoint: str, params: Dict[str, Any]) -> Dict[str, Any]:
        params = {**params, "appid": self.config.api_key, "units": self.config.units, "lang": self.config.language}
        cache_key = self._cache_key(endpoint, params)
        if self.cache:
            cached = self.cache.get(cache_key)
            if cached:
                return cached

        url = f"{BASE_URL}/{endpoint}"
        resp = self.session.get(url, params=params, timeout=10)
        if resp.status_code != 200:
            try:
                detail = resp.json().get("message", "")
            except ValueError:
                detail = resp.text
            raise RuntimeError(f"OpenWeatherMap error {resp.status_code}: {detail}")
        data = resp.json()
        if self.cache:
            self.cache.set(cache_key, data)
        return data

    def current_by_city(self, city: str, country_code: Optional[str] = None) -> Dict[str, Any]:
        query = city if not country_code else f"{city},{country_code}"
        return self._request("weather", {"q": query})

    def current_by_zip(self, zip_code: str, country_code: str = "US") -> Dict[str, Any]:
        return self._request("weather", {"zip": f"{zip_code},{country_code}"})

    def forecast_by_city(self, city: str, country_code: Optional[str] = None) -> Dict[str, Any]:
        query = city if not country_code else f"{city},{country_code}"
        return self._request("forecast", {"q": query})

    def forecast_by_zip(self, zip_code: str, country_code: str = "US") -> Dict[str, Any]:
        return self._request("forecast", {"zip": f"{zip_code},{country_code}"})


def summarize_current(data: Dict[str, Any]) -> Dict[str, Any]:
    main = data.get("main", {})
    wind = data.get("wind", {})
    weather = data.get("weather", [{}])[0]
    sys = data.get("sys", {})
    return {
        "location": f"{data.get('name', 'Unknown')}{', ' + sys.get('country', '') if sys.get('country') else ''}",
        "temperature": main.get("temp"),
        "feels_like": main.get("feels_like"),
        "humidity": main.get("humidity"),
        "pressure": main.get("pressure"),
        "wind_speed": wind.get("speed"),
        "wind_deg": wind.get("deg"),
        "condition": weather.get("description", ""),
        "clouds": data.get("clouds", {}).get("all"),
        "timestamp": data.get("dt"),
    }


def summarize_forecast(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    # Group entries by date.
    daily: Dict[str, List[Dict[str, Any]]] = {}
    for entry in data.get("list", []):
        ts = entry.get("dt", 0)
        date = datetime.utcfromtimestamp(ts).date().isoformat()
        daily.setdefault(date, []).append(entry)

    summary: List[Dict[str, Any]] = []
    for date, entries in sorted(daily.items()):
        temps = [item.get("main", {}).get("temp") for item in entries if item.get("main", {}).get("temp") is not None]
        feels = [item.get("main", {}).get("feels_like") for item in entries if item.get("main", {}).get("feels_like") is not None]
        conditions = [item.get("weather", [{}])[0].get("description", "") for item in entries]
        wind_speeds = [item.get("wind", {}).get("speed") for item in entries if item.get("wind", {}).get("speed") is not None]
        # Pick the condition that appears most often that day.
        condition = most_common(conditions)
        summary.append(
            {
                "date": date,
                "temp_min": min(temps) if temps else None,
                "temp_max": max(temps) if temps else None,
                "feels_like_avg": average(feels),
                "wind_avg": average(wind_speeds),
                "condition": condition,
            }
        )
    return summary


def most_common(items: List[str]) -> str:
    counts: Dict[str, int] = {}
    for item in items:
        counts[item] = counts.get(item, 0) + 1
    if not counts:
        return ""
    return sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[0][0]


def average(values: List[Optional[float]]) -> Optional[float]:
    nums = [v for v in values if v is not None]
    if not nums:
        return None
    return sum(nums) / len(nums)
