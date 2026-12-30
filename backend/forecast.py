import io
import os
import tempfile
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error


def evaluate(csv, key, stock, expiries):
    df = pd.read_csv(
        io.StringIO(csv),
        usecols=["date", "demand", "inventory", "shortage", "expiring"],
    ).drop_duplicates()
    df.date = pd.to_datetime(df.date, format="%Y-%m-%d")
    df = df.sort_values("date")
    if (
        df.isna().any().any()
        or df.empty
        or df.date.iloc[-1] > pd.Timestamp.now("UTC").tz_localize(None)
        or not df.date.diff().iloc[1:].eq(pd.Timedelta("1d")).all()
    ):
        raise ValueError()
    nums = df.drop(columns="date").to_numpy(dtype=float)
    if (
        not np.isfinite(nums).all()
        or (nums < 0).any()
        or (nums > 1000000).any()
        or (nums % 1).any()
    ):
        raise ValueError()
    if len(df) < 42:
        return {"message": "Insufficient Historical Data."}

    def features(date, hist, aux):
        return [
            date.weekday(),
            date.month,
            hist[-1],
            np.mean(hist[-7:]),
            np.mean(hist[-14:]),
            *aux,
        ]

    y = list(nums[:, 0])
    X = [features(df.date.iloc[i], y[:i], nums[i - 1, 1:]) for i in range(14, len(y))]
    split = int(len(X) * 0.8)
    actual = y[14 + split :]
    models = {
        "Moving average": None,
        "Linear regression": LinearRegression(),
        "Random forest": RandomForestRegressor(n_estimators=60, random_state=19),
    }
    scores = {}
    predictions = {}
    for name, m in models.items():
        pred = (
            [r[3] for r in X[split:]]
            if m is None
            else m.fit(X[:split], y[14 : 14 + split]).predict(X[split:])
        )
        pred = np.maximum(0, pred)
        scores[name] = {
            "MAE": float(mean_absolute_error(actual, pred)),
            "RMSE": float(np.sqrt(mean_squared_error(actual, pred))),
        }
        predictions[name] = pred.tolist()
    best = min(scores, key=lambda n: scores[n]["MAE"])
    model = models[best]
    if model is not None:
        model.fit(X, y[14:])
    os.makedirs("models", exist_ok=True)
    with tempfile.NamedTemporaryFile(dir="models", delete=False) as f:
        joblib.dump((best, model), f)
    os.replace(f.name, "models/" + key + ".joblib")
    horizon = 30 if len(df) >= 120 else 7
    aux = nums[-1, 1:]
    future = []
    # Bridge missing recent days without treating imputed demand as observations.
    today = pd.Timestamp.now("UTC").tz_localize(None).normalize()
    gap = (today - df.date.iloc[-1]).days
    if gap > 30:
        raise ValueError()
    for i in range(1, gap + horizon + 1):
        x = features(df.date.iloc[-1] + pd.Timedelta(days=i), y, aux)
        value = max(0, float(model.predict([x])[0] if model is not None else x[3]))
        y.append(value)
        if i <= gap:
            continue
        day = i - gap
        available = stock - sum(t <= time.time() + day * 86400 for t in expiries)
        demand = round(sum(p["daily"] for p in future) + value, 2)
        future.append(
            {
                "day": day,
                "daily": round(value, 2),
                "demand": demand,
                "remaining": max(0, available - demand),
                "shortfall": max(0, round(demand - available, 2)),
            }
        )
        aux = [future[-1]["remaining"], future[-1]["shortfall"], 0]
    return {
        "scores": scores,
        "best": best,
        "future": future,
        "history": [
            {"date": str(d.date()), "actual": a, "predicted": p}
            for d, a, p in zip(df.date.iloc[14 + split :], actual, predictions[best])
        ],
    }
