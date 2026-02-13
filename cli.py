"""Command-line interface for the weather app."""
from __future__ import annotations

import argparse
import sys
from typing import Optional

from weather_app.api import WeatherClient, summarize_current, summarize_forecast
from weather_app.config import AppConfig
from weather_app.formatting import format_current, format_forecast


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch weather data from OpenWeatherMap")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--city", help="City name, e.g. 'London' or 'Paris,FR'")
    source.add_argument("--zip", help="ZIP or postal code")
    parser.add_argument("--country", default="US", help="Country code for ZIP lookups (default: US)")
    parser.add_argument("--forecast", action="store_true", help="Include 5-day forecast")
    parser.add_argument("--units", choices=["metric", "imperial", "standard"], help="Override units (default metric)")
    parser.add_argument("--lang", help="Language code (default en)")
    parser.add_argument("--clear-cache", action="store_true", help="Clear cached results and exit")
    return parser.parse_args(argv)


def build_client(args: argparse.Namespace) -> WeatherClient:
    config = AppConfig.from_env()
    if args.units:
        config.units = args.units
    if args.lang:
        config.language = args.lang
    client = WeatherClient(config)
    if args.clear_cache and client.cache:
        client.cache.clear()
        print("Cache cleared.")
        sys.exit(0)
    return client


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    try:
        client = build_client(args)
    except ValueError as exc:
        print(f"Configuration error: {exc}")
        return 1
    except Exception as exc:
        print(f"Failed to initialize: {exc}")
        return 1

    try:
        if args.zip:
            current = client.current_by_zip(args.zip, args.country)
        else:
            # Allow country code inside the city string ("Paris,FR") if provided.
            if "," in args.city:
                city, country_code = [part.strip() for part in args.city.split(",", 1)]
                current = client.current_by_city(city, country_code)
            else:
                current = client.current_by_city(args.city)
        summary = summarize_current(current)
        print(format_current(summary, client.config.units))

        if args.forecast:
            if args.zip:
                forecast_raw = client.forecast_by_zip(args.zip, args.country)
            else:
                if "," in args.city:
                    city, country_code = [part.strip() for part in args.city.split(",", 1)]
                    forecast_raw = client.forecast_by_city(city, country_code)
                else:
                    forecast_raw = client.forecast_by_city(args.city)
            forecast = summarize_forecast(forecast_raw)
            print("\n5-day forecast:")
            print(format_forecast(forecast, client.config.units))
    except Exception as exc:
        print(f"Error: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
