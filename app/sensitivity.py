"""One-factor-at-a-time operational CO2 model and reproducible scenarios.

This model is distinct from date-only forecasts: inputs are observed operating
measurements, not automatically available for future dates. Results describe
fitted model response, NOT causal effects of intervention.
"""
from datetime import date
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FIELDS = ("gross_load", "heat_input", "operating_time")
META = {
    "gross_load": {"label": "Gross load", "unit": "MWh"},
    "heat_input": {"label": "Heat input", "unit": "mmBtu"},
    "operating_time": {"label": "Operating time", "unit": "hours/day (sum across units)"},
}
MIN_ROWS = 45


def make_sensitivity(rows):
    """rows: (date, sum gross_load, sum heat_input, sum operating_time, sum CO2).

    A date is only included when all required variables have complete, usable
    values for that facility-day. The route drops incomplete unit-days first.
    """
    clean = []
    for item in rows:
        try:
            d = date.fromisoformat(str(item[0]))
            nums = np.array([float(v) for v in item[1:]], dtype=float)
        except (ValueError, TypeError):
            continue
        if len(nums) == 4 and np.all(np.isfinite(nums)) and np.all(nums >= 0):
            clean.append((d, nums))
    # Keep one aggregate record per date, ordered chronologically.
    clean = sorted(dict(clean).items())
    if len(clean) < MIN_ROWS:
        raise ValueError(f"Operational sensitivity needs at least {MIN_ROWS} complete facility-days (found {len(clean)}).")
    dates = [d for d, _ in clean]
    X = np.array([row[:3] for _, row in clean], dtype=float)
    y = np.array([row[3] for _, row in clean], dtype=float)
    if any(np.ptp(X[:, i]) <= 1e-10 for i in range(3)):
        raise ValueError("Operating variables do not vary enough to fit the sensitivity model.")
    split = int(len(y) * .8)
    fit = lambda: make_pipeline(StandardScaler(), Ridge(alpha=10.0))
    heldout = fit().fit(X[:split], y[:split])
    pred_test = np.maximum(0, heldout.predict(X[split:]))
    mae = float(np.mean(np.abs(pred_test - y[split:])))
    rmse = float(np.sqrt(np.mean((pred_test - y[split:]) ** 2)))
    model = fit().fit(X, y)

    # The median historical operating day is less vulnerable to exceptional days.
    base = np.median(X, axis=0)
    base_prediction = max(0.0, float(model.predict(base.reshape(1, -1))[0]))
    ranges = {field: [float(np.min(X[:, i])), float(np.max(X[:, i]))]
              for i, field in enumerate(FIELDS)}
    def predict(values):
        return max(0.0, float(model.predict(np.array(values, dtype=float).reshape(1, -1))[0]))
    def response(input_field, percent):
        idx = FIELDS.index(input_field)
        values = base.copy()
        values[idx] *= 1 + percent / 100
        estimate = predict(values)
        difference = estimate - base_prediction
        return {
            "name": f"{META[input_field]['label']} {percent:+g}%" if percent else "Baseline",
            "field": input_field, "percent": float(percent),
            "input": round(float(values[idx]), 4),
            "prediction": round(estimate, 4),
            "difference": round(difference, 4),
            "difference_pct": round(difference / base_prediction * 100, 4) if base_prediction > 0 else None,
            "out_of_range": not (ranges[input_field][0] <= values[idx] <= ranges[input_field][1]),
        }

    scenario_values = list(range(-30, 31, 5))
    return {
        "model": "Operational Ridge regression", "alpha": 10,
        "fields": META, "ranges": ranges,
        "baseline_inputs": {field: round(float(base[i]), 4) for i, field in enumerate(FIELDS)},
        "baseline_prediction": round(base_prediction, 4),
        "curves": {field: [response(field, pct) for pct in scenario_values]
                   for field in FIELDS},
        "scenarios": {field: [response(field, pct) for pct in [-10, 0, 10]]
                      for field in FIELDS},
        "observations": len(y), "train_days": split, "test_days": len(y) - split,
        "mae": round(mae, 3), "rmse": round(rmse, 3),
        "training_start": dates[0].isoformat(), "training_end": dates[split-1].isoformat(),
        "test_start": dates[split].isoformat(), "test_end": dates[-1].isoformat(),
        "notes": [
            "This is a model-response experiment, not evidence that changing generation or heat input causes the predicted change.",
            "Operational inputs are not future-known; these scenarios are conditional estimates, not a time-series forecast.",
            "Gross load and heat input may be strongly related; changing only one can create unrealistic operating combinations.",
            "Input ranges are observed full-data ranges, not guarantees that every combination of inputs is physically realistic.",
        ],
    }
