"""Load aggregate enrolment counts without guessing dates or converting PINs to numbers."""
import pandas as pd

COUNTS = ["age_0_5", "age_5_17", "age_18_greater"]
FIELDS = ["date", "state", "district", "pincode", *COUNTS]


def load_and_clean(path):
    df = pd.read_csv(path, dtype="string", keep_default_na=False)
    df.columns = df.columns.str.strip()
    missing = [name for name in FIELDS if name not in df]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))
    df = df[FIELDS].apply(lambda column: column.str.strip())
    initial = len(df)

    dates = df["date"].str.replace("/", "-", regex=False)
    day_first = pd.to_datetime(dates, format="%d-%m-%Y", errors="coerce")
    iso = pd.to_datetime(dates, format="%Y-%m-%d", errors="coerce")
    df["date"] = day_first.fillna(iso)
    valid = df["date"].notna() & df["state"].ne("") & df["district"].ne("")
    valid &= df["pincode"].str.fullmatch(r"[0-9]{5,6}")
    for name in COUNTS:
        # Accept whole enrolments only. Blank cells are missing observations.
        valid &= df[name].str.fullmatch(r"[0-9]{1,10}")
    df = df.loc[valid].copy()
    if df.empty:
        raise ValueError("No usable rows. Check dates, states, districts, PINs and age counts.")

    df[COUNTS] = df[COUNTS].astype("int64")
    df["total"] = df[COUNTS].sum(axis=1)
    df["month"] = df["date"].dt.month
    df["year"] = df["date"].dt.year
    df.attrs["skipped_rows"] = initial - len(df)
    return df
