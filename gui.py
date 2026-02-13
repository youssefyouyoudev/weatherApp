"""Tkinter GUI for the weather app."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk, messagebox
from typing import List

from weather_app.api import WeatherClient, summarize_current, summarize_forecast
from weather_app.config import AppConfig
from weather_app.formatting import format_current


class WeatherGUI(tk.Tk):
    def __init__(self) -> None:
        self.initialized = False  # Track whether init completed so callers can safely decide to mainloop.
        super().__init__()
        self.title("Weather App")
        self.geometry("720x520")
        self.resizable(True, True)

        try:
            self.config_obj = AppConfig.from_env()
        except Exception as exc:
            messagebox.showerror("Configuration error", f"{exc}\nSet OPENWEATHER_API_KEY in your environment.")
            self.destroy()
            return

        self.client = WeatherClient(self.config_obj)

        self.mode = tk.StringVar(value="city")
        self.city_var = tk.StringVar()
        self.zip_var = tk.StringVar()
        self.country_var = tk.StringVar(value="US")
        self.units_var = tk.StringVar(value=self.config_obj.units)

        self._build_form()
        self._build_output()

        self.initialized = True

    def _build_form(self) -> None:
        frame = ttk.Frame(self)
        frame.pack(fill=tk.X, padx=12, pady=12)

        mode_frame = ttk.LabelFrame(frame, text="Lookup by")
        mode_frame.pack(fill=tk.X, pady=4)
        ttk.Radiobutton(mode_frame, text="City", variable=self.mode, value="city").pack(side=tk.LEFT, padx=6, pady=6)
        ttk.Radiobutton(mode_frame, text="ZIP/Postal", variable=self.mode, value="zip").pack(side=tk.LEFT, padx=6, pady=6)

        entry_frame = ttk.Frame(frame)
        entry_frame.pack(fill=tk.X, pady=4)
        ttk.Label(entry_frame, text="City:").grid(row=0, column=0, sticky=tk.W, padx=4, pady=4)
        ttk.Entry(entry_frame, textvariable=self.city_var, width=30).grid(row=0, column=1, padx=4, pady=4)
        ttk.Label(entry_frame, text="ZIP:").grid(row=1, column=0, sticky=tk.W, padx=4, pady=4)
        ttk.Entry(entry_frame, textvariable=self.zip_var, width=15).grid(row=1, column=1, padx=4, pady=4)
        ttk.Label(entry_frame, text="Country:").grid(row=1, column=2, sticky=tk.W, padx=4, pady=4)
        ttk.Entry(entry_frame, textvariable=self.country_var, width=8).grid(row=1, column=3, padx=4, pady=4)

        controls = ttk.Frame(frame)
        controls.pack(fill=tk.X, pady=6)
        ttk.Label(controls, text="Units:").pack(side=tk.LEFT)
        units_box = ttk.Combobox(controls, textvariable=self.units_var, values=["metric", "imperial", "standard"], state="readonly", width=10)
        units_box.pack(side=tk.LEFT, padx=6)
        units_box.bind("<<ComboboxSelected>>", self._on_units_change)

        ttk.Button(controls, text="Fetch", command=self.fetch).pack(side=tk.LEFT, padx=6)
        ttk.Button(controls, text="Clear cache", command=self.clear_cache).pack(side=tk.LEFT, padx=6)

    def _build_output(self) -> None:
        output_frame = ttk.Frame(self)
        output_frame.pack(fill=tk.BOTH, expand=True, padx=12, pady=4)

        self.current_label = tk.Text(output_frame, height=8, wrap=tk.WORD)
        self.current_label.pack(fill=tk.X, padx=4, pady=4)
        self.current_label.configure(state=tk.DISABLED)

        ttk.Label(output_frame, text="5-day forecast:").pack(anchor=tk.W, padx=4)
        columns = ("date", "min", "max", "feels", "wind", "condition")
        self.tree = ttk.Treeview(output_frame, columns=columns, show="headings", height=8)
        headings = ["Date", "Min", "Max", "Feels", "Wind", "Condition"]
        for col, text in zip(columns, headings):
            self.tree.heading(col, text=text)
            self.tree.column(col, width=100, anchor=tk.W)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=4, pady=4)

        scrollbar = ttk.Scrollbar(output_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscroll=scrollbar.set)
        scrollbar.place(in_=self.tree, relx=1.0, rely=0, relheight=1.0, bordermode="outside")

    def _on_units_change(self, event: object) -> None:
        self.config_obj.units = self.units_var.get()
        self.client = WeatherClient(self.config_obj)

    def clear_cache(self) -> None:
        if self.client.cache:
            self.client.cache.clear()
            messagebox.showinfo("Cache", "Cache cleared")

    def fetch(self) -> None:
        try:
            if self.mode.get() == "zip":
                zip_code = self.zip_var.get().strip()
                if not zip_code:
                    messagebox.showwarning("Input", "Enter a ZIP or postal code.")
                    return
                country = self.country_var.get().strip() or "US"
                current = self.client.current_by_zip(zip_code, country)
                forecast_raw = self.client.forecast_by_zip(zip_code, country)
            else:
                city = self.city_var.get().strip()
                if not city:
                    messagebox.showwarning("Input", "Enter a city name.")
                    return
                # Support "City,CC" in one field
                if "," in city:
                    city_name, country_code = [part.strip() for part in city.split(",", 1)]
                    current = self.client.current_by_city(city_name, country_code)
                    forecast_raw = self.client.forecast_by_city(city_name, country_code)
                else:
                    current = self.client.current_by_city(city)
                    forecast_raw = self.client.forecast_by_city(city)

            summary = summarize_current(current)
            self._set_current_text(format_current(summary, self.config_obj.units))

            forecast = summarize_forecast(forecast_raw)[:5]
            self._populate_forecast(forecast)
        except Exception as exc:
            messagebox.showerror("Error", str(exc))

    def _set_current_text(self, text: str) -> None:
        self.current_label.configure(state=tk.NORMAL)
        self.current_label.delete("1.0", tk.END)
        self.current_label.insert(tk.END, text)
        self.current_label.configure(state=tk.DISABLED)

    def _populate_forecast(self, forecast: List[dict]) -> None:
        for row in self.tree.get_children():
            self.tree.delete(row)
        for day in forecast:
            self.tree.insert(
                "",
                tk.END,
                values=(
                    day.get("date", ""),
                    day.get("temp_min", ""),
                    day.get("temp_max", ""),
                    day.get("feels_like_avg", ""),
                    day.get("wind_avg", ""),
                    day.get("condition", ""),
                ),
            )


def main() -> None:
    app = WeatherGUI()
    if getattr(app, "initialized", False):
        app.mainloop()


if __name__ == "__main__":
    main()
