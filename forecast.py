"""Forecast future daily totals only when there is a usable time series."""
from analysis import time_trends


def forecast_demand(df):
    ts = time_trends(df).rename(columns={"date": "ds", "total": "y"})
    if len(ts) < 2:
        return ts.iloc[:0].rename(columns={"y": "yhat"})

    from prophet import Prophet

    model = Prophet(uncertainty_samples=0)
    model.fit(ts)
    future = model.make_future_dataframe(periods=60, include_history=False)
    forecast = model.predict(future)[["ds", "yhat"]].copy()
    forecast["yhat"] = forecast["yhat"].clip(lower=0)
    return forecast
