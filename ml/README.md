# EnergyIQ solar model

Predicts monthly solar output (kWh per installed kWp per day) for any point in Pakistan.
The backend loads `ml/models/solar_xgb.joblib` automatically; without it, it uses the
city sun-hour baseline.

## How it works

1. **Data** — 20 cities, daily NASA POWER weather 2005–2025 (irradiance, clear-sky
   irradiance, clearness, temperature, wind, cloud) and PVGIS long-term monthly PV output.
2. **Physics target** (`features/physics.py`) — pvlib simulates each day hour by hour:
   clear-sky shape scaled to the measured daily irradiance, Erbs split into direct and
   diffuse, transposed to a south-facing panel at 0.9 × latitude, SAPM cell temperature,
   PVWatts DC with −0.37 %/°C and 14 % system losses. Each city is calibrated so its
   long-term monthly mean matches PVGIS.
3. **Model** (`train/train_solar.py`) — XGBoost on monthly features (location, month,
   irradiance, clearness, temperature, wind, cloud). Scored with leave-one-city-out
   cross-validation, then trained on all cities. The bundle also holds per-city monthly
   climatology (what the backend feeds the model) and a P10/P90 range from year-to-year
   variation.
4. **Evaluation** (`evaluate/evaluate_solar.py`) — MAPE against PVGIS for the model and
   for the baseline formula, per city. Ship the model only when it beats the baseline
   everywhere.

## Run it

```bash
pip install -r backend/requirements-ml.txt
python ml/data/fetch_nasa_power.py     # needs power.larc.nasa.gov
python ml/data/fetch_pvgis.py          # needs re.jrc.ec.europa.eu
python ml/features/build_features.py
python ml/train/train_solar.py
python ml/evaluate/evaluate_solar.py
```

Training refuses to run unless at least 10 cities have a PVGIS reference
(`--min-calibrated-cities`): without PVGIS the model would only copy the uncalibrated physics
and the evaluation would have nothing to compare against. PVGIS sometimes redirects to a
"temporary unavailability" page; wait and rerun `fetch_pvgis.py`; it skips cities it already saved.

Then commit `ml/reports/` and either commit the model file (remove its line from
`.gitignore`) or copy it into `ml/models/` on the server. Restart the backend; `/api/v1/health`
shows the model version.

## Offline smoke test

```bash
python ml/train/train_solar.py --synthetic
```

This invents weather data, trains on it and writes the model to a temporary folder, never
to `ml/models/`. A synthetic model is marked as such and the backend refuses it in production.
