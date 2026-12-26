"""Rebuild ONLY aggregate, public-safe dashboard data from the local project.

The private CSVs are read locally and are never copied to the output folder.
Run from anywhere: python Streamlit/build_aggregates.py
Optional --archive supports the original local project backup ZIP.
"""
from pathlib import Path
import argparse
import json
import zipfile
import pandas as pd

HERE = Path(__file__).resolve().parent
LAUNCH = pd.Timestamp("2026-09-28")
BANDS = ["Day", "Night"]


def build(read_csv, read_json):
    orders = read_csv("data/cleaned/orders_cleaned.csv")
    stores = read_csv("data/cleaned/stores_cleaned.csv")
    costs = read_csv("data/raw/cost_rider_by_hour.csv")
    sheet = read_json("data/raw/cost_sheet.json")
    audit = read_csv("data/cleaned/data_quality_audit.csv").set_index("check")["value"]
    utc = read_csv("outputs/q11_utc_timestamp_audit.csv").set_index("metric")["value"]
    orders["order_date"] = pd.to_datetime(orders["order_date"]).dt.normalize()
    start = LAUNCH
    end = orders.loc[orders.order_date.ge(start), "order_date"].max()
    if pd.isna(end):
        raise ValueError("No records since launch.")
    nights = (end - start).days + 1
    post = orders.loc[orders.order_date.ge(start)].copy()
    post["band"] = post.order_hour.between(0, 3).map({True: "Night", False: "Day"})
    delivered = post.loc[post.status.eq("DELIVERED")].copy()
    refunds = post.loc[post.status.eq("REFUNDED")]
    delivered = delivered.merge(costs, left_on="order_hour", right_on="hour", validate="many_to_one")
    assert len(delivered) == int(post.status.eq("DELIVERED").sum()), "Missing hourly rider cost"
    delivered["eligible"] = delivered.delivered_minutes.notna() & delivered.promised_minutes.notna()
    delivered["ontime"] = delivered.eligible & delivered.delivered_minutes.le(delivered.promised_minutes)
    delivered["revenue"] = sheet["gross_margin_on_goods"] * (delivered.gmv - delivered.discount) + delivered.delivery_fee
    delivered["packaging"] = sheet["packaging_cost_per_order"]
    delivered["week_start"] = delivered.order_date - pd.to_timedelta(delivered.order_date.dt.weekday, unit="d")
    store_enabled = stores.night_enabled.astype(str).str.lower().isin(["true", "1"])
    enabled_by_city = stores.loc[store_enabled].groupby("city").size()
    city_bands = []
    for (city, band), g in delivered.groupby(["city", "band"], sort=True):
        refunded = refunds.loc[refunds.city.eq(city) & refunds.band.eq(band), "gmv"].sum()
        fixed = nights * int(enabled_by_city.get(city, 0)) * sheet["night_store_cost_per_store_per_night_inr"] if band == "Night" else 0
        net_revenue = float(g.revenue.sum())
        rider = float(g.rider_cost_per_order.sum())
        packaging = float(g.packaging.sum())
        city_bands.append({
            "city": city, "band": band, "delivered_orders": len(g),
            "delivered_gmv": round(float(g.gmv.sum()), 2), "refunded_gmv": round(abs(float(refunded)), 2),
            "sla_eligible": int(g.eligible.sum()), "on_time_orders": int(g.ontime.sum()),
            "modeled_revenue": round(net_revenue, 4), "rider_cost": round(rider, 2),
            "packaging_cost": round(packaging, 2), "fixed_store_cost": round(fixed, 2),
            "contribution": round(net_revenue-rider-packaging-fixed, 4)
        })
    # A week is complete only if the final calendar date is at least its Sunday.
    completed = delivered.loc[delivered.week_start.add(pd.Timedelta(days=6)).le(end)]
    weekly = completed.groupby(["week_start","city","band"]).size().rename("delivered_orders").reset_index()
    weekly["week_start"] = weekly.week_start.dt.strftime("%Y-%m-%d")
    n = delivered.loc[delivered.band.eq("Night")].groupby("customer_id").size()
    experiment = read_csv("outputs/experiment_customer_level.csv")
    exp_groups = experiment.groupby("experiment_group").night_orders.agg(["size","sum"]).reset_index()
    exp_groups = exp_groups.rename(columns={"size":"assigned_users","sum":"night_orders"})
    exp_groups["orders_per_user"] = exp_groups.night_orders / exp_groups.assigned_users
    exp_weekly = read_csv("outputs/weekly_experiment_results.csv")
    exp_weekly["week_start"] = pd.to_datetime(exp_weekly.week_start)
    exp_weekly = exp_weekly.loc[exp_weekly.week_start.add(pd.Timedelta(days=6)).le(end)].copy()
    exp_weekly["week_start"] = exp_weekly.week_start.dt.strftime("%Y-%m-%d")
    exp_weekly["orders_per_user"] = exp_weekly.total_night_orders / exp_weekly.assigned_users
    exp_weekly = exp_weekly[["week_start","experiment_group","assigned_users","total_night_orders","orders_per_user"]]
    # Statistics are calculated locally on assigned-user counts, including zeros.
    from scipy.stats import ttest_ind
    free = experiment.loc[experiment.experiment_group.eq("free_delivery"),"night_orders"]
    control = experiment.loc[experiment.experiment_group.eq("control"),"night_orders"]
    test = ttest_ind(free, control, equal_var=False)
    ci = test.confidence_interval()
    forecast = read_csv("outputs/night_order_forecast.csv")
    return {
        "meta": {"launch":start.strftime("%Y-%m-%d"),"last_record_date":end.strftime("%Y-%m-%d"),
                 "fixed_cost_nights":nights,"night_enabled_stores":int(store_enabled.sum()),
                 "cost_sheet":sheet,"scope":"Aggregate-only data; post-launch unless marked otherwise."},
        "audit":{"raw_rows":int(audit["Raw order rows"]),"test_rows_excluded":int(audit["Test order rows excluded"]),
                 "duplicates_removed":int(audit["Duplicate rows removed"]),"cleaned_rows":len(orders),
                 "delivered_full_period":int(orders.status.eq("DELIVERED").sum()),"final_duplicate_ids":int(orders.order_id.duplicated().sum()),
                 "utc_z_rows":int(utc["UTC-stamped rows"])},
        "repeat":{"night_customers":len(n),"repeat_night_customers":int(n.ge(2).sum()),"repeat_rate":float(n.ge(2).mean())},
        "segments":city_bands, "weekly_orders":weekly.to_dict("records"),
        "experiment":exp_groups.to_dict("records"),"experiment_weekly":exp_weekly.to_dict("records"),
        "experiment_stats":{"p_value":float(test.pvalue),"ci_low":float(ci.low),"ci_high":float(ci.high)},
        "forecast":forecast.to_dict("records")
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, default=HERE.parent)
    parser.add_argument("--archive",type=Path)
    args = parser.parse_args()
    if args.archive:
        with zipfile.ZipFile(args.archive) as z:
            prefix = "Zippto Project/"
            data = build(lambda n: pd.read_csv(z.open(prefix+n)), lambda n: json.loads(z.read(prefix+n)))
    else:
        data = build(lambda n: pd.read_csv(args.project / n), lambda n: json.loads((args.project / n).read_text(encoding="utf-8")))
    path = HERE/"aggregates.json"
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding="utf-8")
    print(f"Saved aggregate-only output: {path}")
