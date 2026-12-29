from sklearn.cluster import KMeans


def time_trends(df):
    return df.groupby("date")["total"].sum().reset_index()


def district_pressure(df):
    agg = df.groupby(["state", "district"])["total"].mean().reset_index()
    duplicate = agg["district"].duplicated(keep=False)
    agg.loc[duplicate, "district"] = (
        agg.loc[duplicate, "district"] + " (" + agg.loc[duplicate, "state"] + ")"
    )
    return agg.sort_values("total", ascending=False)


def migration_clusters(df):
    """Order volume tiers by mean enrolments, also for one or two distinct means."""
    agg = df.groupby("pincode")["total"].mean().reset_index()
    count = min(3, agg["total"].nunique())
    if count < 2:
        agg["cluster"] = 1
        return agg
    model = KMeans(n_clusters=count, random_state=42, n_init=10)
    labels = model.fit_predict(agg[["total"]])
    levels = [0, 2] if count == 2 else [0, 1, 2]
    order = model.cluster_centers_[:, 0].argsort()
    tiers = dict(zip(order, levels))
    agg["cluster"] = [tiers[label] for label in labels]
    return agg
