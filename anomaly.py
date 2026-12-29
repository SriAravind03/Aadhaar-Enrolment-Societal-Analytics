from sklearn.ensemble import IsolationForest


def detect_anomalies(df):
    """Return flagged records without adding model predictions to the input."""
    if len(df) < 3 or df["total"].nunique() < 2:
        return df.iloc[:0].copy().assign(anomaly=-1)
    model = IsolationForest(contamination=0.03, random_state=42)
    flags = model.fit_predict(df[["total"]])
    return df.loc[flags == -1].copy().assign(anomaly=-1)
