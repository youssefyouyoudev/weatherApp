"""Utilities to format weather data for console display."""
from __future__ import annotations

from datetime import datetime
from typing import Dict, Iterable, List, Optional


def _format_table(headers: List[str], rows: List[List[str]]) -> str:
    widths = [len(h) for h in headers]
    for row in rows:
        for idx, cell in enumerate(row):
            widths[idx] = max(widths[idx], len(cell))

    def fmt_row(row: Iterable[str]) -> str:
        return " | ".join(cell.ljust(widths[idx]) for idx, cell in enumerate(row))

    sep = "-+-".join("-" * w for w in widths)
    lines = [fmt_row(headers), sep]
    lines.extend(fmt_row(row) for row in rows)
    return "\n".join(lines)


def units_label(units: str) -> str:
    if units == "imperial":
        return "F"
    if units == "standard":
        return "K"
    return "C"


def format_current(summary: Dict[str, Optional[object]], units: str) -> str:
    label = units_label(units)
    ts = summary.get("timestamp")
    timestamp = datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d %H:%M UTC") if ts else ""
        
    lines = [
        f"Location: {summary.get('location', 'Unknown')}",
        f"Condition: {summary.get('condition', '')}",
        f"Temp: {fmt_num(summary.get('temperature'))} {label} (feels {fmt_num(summary.get('feels_like'))} {label})",
        f"Humidity: {fmt_num(summary.get('humidity'))}%  Pressure: {fmt_num(summary.get('pressure'))} hPa",
        f"Wind: {fmt_num(summary.get('wind_speed'))} m/s" + (f" at {fmt_num(summary.get('wind_deg'))} deg" if summary.get('wind_deg') is not None else ""),
        f"Clouds: {fmt_num(summary.get('clouds'))}%",
    ]
    if timestamp:
        lines.append(f"Updated: {timestamp}")
    return "\n".join(lines)


def format_forecast(forecast: List[Dict[str, Optional[object]]], units: str) -> str:
    label = units_label(units)
    headers = ["Date", f"Min ({label})", f"Max ({label})", f"Feels ({label})", "Wind (m/s)", "Condition"]
    rows: List[List[str]] = []
    for day in forecast:
        rows.append(
            [
                str(day.get("date", "")),
                fmt_num(day.get("temp_min")),
                fmt_num(day.get("temp_max")),
                fmt_num(day.get("feels_like_avg")),
                fmt_num(day.get("wind_avg")),
                str(day.get("condition", "")),
            ]
        )
    return _format_table(headers, rows)


def fmt_num(value: Optional[object]) -> str:
    if value is None:
        return "-"
    try:
        num = float(value)
    except (TypeError, ValueError):
        return str(value)
    # Trim trailing zeros.
    text = f"{num:.1f}"
    return text.rstrip("0").rstrip(".") if "." in text else text
