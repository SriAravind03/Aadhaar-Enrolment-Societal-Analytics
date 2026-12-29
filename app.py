from pathlib import Path

import plotly.express as px
import streamlit as st

from analysis import district_pressure, migration_clusters, time_trends
from anomaly import detect_anomalies
from forecast import forecast_demand
from preprocess import load_and_clean

st.set_page_config(page_title="Enrolment trends", layout="wide")
st.title("Aadhaar enrolment trends")

folder = Path(__file__).resolve().parent / "data"
path = folder / "aadhaar.csv"
if not path.is_file():
    path = folder / "sample_aadhaar.csv"
    st.info("Showing synthetic sample data. These figures are for demonstration only.")

try:
    df = load_and_clean(path)
except (OSError, ValueError) as exc:
    st.error(f"Unable to load {path.name}. {exc}")
    st.stop()
if df.attrs["skipped_rows"]:
    st.warning(f"Skipped {df.attrs['skipped_rows']:,} rows with missing or invalid fields.")

left, right = st.columns(2)
state = left.selectbox("State", [None, *sorted(df["state"].unique())],
                       format_func=lambda value: value or "All states")
if state is not None:
    df = df[df["state"] == state]
options = sorted(df["district"].unique()) if state is not None else []
district = right.selectbox("District", [None, *options], disabled=state is None,
                           format_func=lambda value: value or "All districts",
                           help="Select a state first.", key=f"district-{state}")
if district is not None:
    df = df[df["district"] == district]

trend = time_trends(df)
a, b, c = st.columns(3)
a.metric("Enrolments", f"{trend['total'].sum():,}")
b.metric("Days with records", f"{len(trend):,}")
c.metric("PIN codes", f"{df['pincode'].nunique():,}")

st.subheader("Daily totals")
st.plotly_chart(px.line(trend, x="date", y="total", markers=len(trend) < 15))
st.download_button("Download daily totals", trend.to_csv(index=False),
                   "daily-enrolments.csv", mime="text/csv")

st.subheader("Average enrolments per record")
left, right = st.columns(2)
pressure = district_pressure(df)
left.plotly_chart(px.bar(pressure.head(10), x="district", y="total",
                         title="Top districts", labels={"total": "Average"}))
clusters = migration_clusters(df)
clusters["Tier"] = clusters["cluster"].map({0: "Low", 1: "Medium", 2: "High"})
right.plotly_chart(px.scatter(clusters, x="pincode", y="total", color="Tier",
                             title="PIN code volume", labels={"total": "Average"},
                             category_orders={"Tier": ["Low", "Medium", "High"]}))
st.caption("Volume groups reflect average counts. They cannot establish migration.")

st.subheader("Unusual records")
anoms = detect_anomalies(df)
if len(anoms):
    st.caption(f"{len(anoms):,} records flagged for review. Showing up to 50 by total.")
    st.dataframe(anoms.nlargest(50, "total")[["date", "state", "district", "pincode", "total"]],
                 hide_index=True)
elif len(df) < 3 or df["total"].nunique() < 2:
    st.info("Detection needs at least three records and two different totals.")
else:
    st.caption("No records were flagged in this selection.")

st.subheader("60-day forecast")
try:
    forecast = forecast_demand(df)
except (ImportError, RuntimeError, ValueError, OSError):
    st.warning("Forecast unavailable. Check the local Prophet installation and input data.")
else:
    if forecast.empty:
        st.info("Select at least two different dates to see a forecast.")
    else:
        st.plotly_chart(px.line(forecast, x="ds", y="yhat",
                               labels={"ds": "Date", "yhat": "Estimated enrolments"}))
        st.caption("These estimates depend on the selected history. Short series can be unreliable.")
