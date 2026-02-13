"""Configuration helpers for the weather app."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


CACHE_FILENAME = "weather_cache.json"


def default_cache_path() -> Path:
    """Return a writable path for the cache file."""
    # Use OS-appropriate cache dir; fall back to home dir.
    base = os.getenv("APPDATA") or os.getenv("XDG_CACHE_HOME")
    if base:
        return Path(base) / "weather_app" / CACHE_FILENAME
    return Path.home() / ".cache" / "weather_app" / CACHE_FILENAME


@dataclass
class AppConfig:
    api_key: str
    units: str = "metric"  # "metric", "imperial", or "standard"
    language: str = "en"
    cache_ttl_seconds: int = 600
    cache_file: Optional[Path] = None

    @classmethod
    def from_env(cls) -> "AppConfig":
        api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
        if not api_key:
            raise ValueError("OPENWEATHER_API_KEY is not set")
        cache_file = default_cache_path()
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        units = os.getenv("WEATHER_APP_UNITS", "metric").strip() or "metric"
        language = os.getenv("WEATHER_APP_LANG", "en").strip() or "en"
        ttl_raw = os.getenv("WEATHER_APP_CACHE_TTL", "600")
        try:
            ttl = int(ttl_raw)
        except ValueError:
            ttl = 600
        return cls(api_key=api_key, units=units, language=language, cache_ttl_seconds=ttl, cache_file=cache_file)
