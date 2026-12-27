"""pvlib physics model: kWh per kWp per day for a south-facing array at best tilt."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pvlib

SYSTEM_LOSSES = 0.14  # wiring, soiling, mismatch, inverter (PVGIS default)
GAMMA_PDC = -0.0037  # power change per degree C for mono-Si


def daily_yield(
    lat: float, lon: float, day: pd.Timestamp, ghi_kwh: float, t_air: float, t_max: float, wind: float
) -> float:
    """Simulate one day hour by hour from its daily totals."""
    if ghi_kwh <= 0:
        return 0.0
    times = pd.date_range(day.normalize(), periods=24, freq="1h", tz="Asia/Karachi") + pd.Timedelta(minutes=30)
    solpos = pvlib.solarposition.get_solarposition(times, lat, lon)
    clear = pvlib.clearsky.haurwitz(solpos["apparent_zenith"])["ghi"].clip(lower=0)
    if clear.sum() <= 0:
        return 0.0
    ghi = clear * (ghi_kwh * 1000 / clear.sum())  # scale the clear-sky shape to the measured day
    dni_extra = pvlib.irradiance.get_extra_radiation(times)
    parts = pvlib.irradiance.erbs(ghi, solpos["zenith"], times.dayofyear)
    tilt = abs(lat) * 0.9
    poa = (
        pvlib.irradiance.get_total_irradiance(
            tilt,
            180,
            solpos["apparent_zenith"],
            solpos["azimuth"],
            parts["dni"],
            ghi,
            parts["dhi"],
            dni_extra=dni_extra,
            model="isotropic",
        )["poa_global"]
        .fillna(0)
        .clip(lower=0)
    )
    # Air temperature through the day: coolest near dawn, warmest mid-afternoon.
    hour = np.arange(24) + 0.5
    t_hourly = t_air + (t_max - t_air) * np.clip(np.sin(np.pi * (hour - 6) / 18), -0.6, 1)
    params = pvlib.temperature.TEMPERATURE_MODEL_PARAMETERS["sapm"]["open_rack_glass_polymer"]
    cell = pvlib.temperature.sapm_cell(poa, t_hourly, wind, **params)
    dc = pvlib.pvsystem.pvwatts_dc(poa, cell, pdc0=1.0, gamma_pdc=GAMMA_PDC)  # kW per kWp
    return float(dc.clip(lower=0).sum() * (1 - SYSTEM_LOSSES))  # kWh per kWp
