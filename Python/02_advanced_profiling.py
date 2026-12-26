from pathlib import Path
import pandas as pd
import json
import re
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw"
orders = pd.read_csv(DATA / "orders.csv", low_memory=False)
customers = pd.read_csv(DATA / "customers.csv")
stores = pd.read_csv(DATA / "stores.csv")
riders = pd.read_csv(DATA / "riders.csv")
experiment = pd.read_csv(DATA / "experiment_assignment.csv")
print("\n========== 1. ORDER STATUS ==========")
print(orders["status"].value_counts(dropna=False))
print("\n========== 2. SOURCE SYSTEM ==========")
print(orders["source_system"].value_counts(dropna=False))
print("\n========== 3. STATUS BY SOURCE ==========")
print(pd.crosstab(
    orders["source_system"],
    orders["status"],
    margins=True
))
print("\n========== 4. ORDER ID DUPLICATES ==========")
print("Duplicate full rows:", orders.duplicated().sum())
print("Duplicate order IDs:",
      orders["order_id"].duplicated().sum())
print("Unique order IDs:", orders["order_id"].nunique())
print("\n========== 5. DUPLICATE ORDER ID DETAILS ==========")
duplicate_ids = orders[
    orders["order_id"].duplicated(keep=False)
].sort_values("order_id")
print(duplicate_ids.head(20).to_string(index=False))
print("\n========== 6. TEST ORDERS ==========")
print(orders["is_test"].value_counts(dropna=False))
print("\n========== 7. GMV ANALYSIS ==========")
print(orders["gmv"].describe())
print("Negative GMV rows:", (orders["gmv"] < 0).sum())
print("Zero GMV rows:", (orders["gmv"] == 0).sum())
print("\n========== 8. CITY SPELLINGS ==========")
print("Orders:")
print(orders["city"].value_counts(dropna=False))
print("\nCustomers:")
print(customers["city"].value_counts(dropna=False))
print("\nStores:")
print(stores["city"].value_counts(dropna=False))
print("\n========== 9. TIMESTAMP FORMATS ==========")
ts = orders["created_at"].astype("string")
print("Timestamp examples:")
print(ts.head(15).to_string(index=False))
has_z = ts.str.contains(r"Z$", case=False, na=False)
has_offset = ts.str.contains(
    r"[+-]\d{2}:?\d{2}$", na=False
)
has_timezone = has_z | has_offset
print("Z-suffixed rows:", has_z.sum())
print("Explicit offset rows:", has_offset.sum())
print("Timezone-marked rows:", has_timezone.sum())
print("Naive timestamp rows:", (~has_timezone).sum())
print("\n========== 10. REFUND STRUCTURE ==========")
print(orders.groupby("status").agg(
    row_count=("order_id", "size"),
    total_gmv=("gmv", "sum"),
    unique_order_ids=("order_id", "nunique")
))
print("\n========== 11. EXPERIMENT GROUPS ==========")
print(experiment["experiment_group"].value_counts())
print("Unique assigned customers:",
      experiment["customer_id"].nunique())
print("\n========== 12. RELATIONSHIP VALIDATION ==========")
print("Duplicate customer IDs:",
      customers["customer_id"].duplicated().sum())
print("Duplicate store IDs:",
      stores["store_id"].duplicated().sum())
print("Duplicate rider IDs:",
      riders["rider_id"].duplicated().sum())
print("Duplicate experiment customer IDs:",
      experiment["customer_id"].duplicated().sum())
print("Orders without matching customer:",
      (~orders["customer_id"].isin(
          customers["customer_id"]
      )).sum())
print("Orders without matching store:",
      (~orders["store_id"].isin(
          stores["store_id"]
      )).sum())
print("Orders without matching rider:",
      (~orders["rider_id"].isin(
          riders["rider_id"]
      )).sum())
print("Customers without experiment assignment:",
      (~customers["customer_id"].isin(
          experiment["customer_id"]
      )).sum())
print("\n========== 13. COST SHEET ==========")
with open(DATA / "cost_sheet.json", encoding="utf-8") as f:
    costs = json.load(f)
print(json.dumps(costs, indent=4))
print("\n========== 14. RIDER COSTS ==========")
rider_cost = pd.read_csv(DATA / "cost_rider_by_hour.csv")
print(rider_cost.to_string(index=False))
print("\n========== 15. STORE NIGHT CONFIGURATION ==========")
print(stores.groupby(
    ["city", "night_enabled"],
    dropna=False
).size().to_string())
print("\n========== PROFILING COMPLETE ==========")