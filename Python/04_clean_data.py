from pathlib import Path
import pandas as pd
import json
# ============================================================
# 1. PATHS AND INPUT FILES
# ============================================================
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "cleaned"
CLEAN.mkdir(parents=True, exist_ok=True)
orders = pd.read_csv(RAW / "orders.csv", low_memory=False)
customers = pd.read_csv(RAW / "customers.csv")
stores = pd.read_csv(RAW / "stores.csv")
riders = pd.read_csv(RAW / "riders.csv")
experiment = pd.read_csv(RAW / "experiment_assignment.csv")
audit = []
def add_audit(check, value, details=""):
    audit.append({
        "check": check,
        "value": value,
        "details": details
    })
print("=" * 60)
print("ZIPTO NIGHT OWL - DATA CLEANING")
print("=" * 60)
# ============================================================
# 2. RAW DATA AUDIT
# ============================================================
raw_rows = len(orders)
add_audit("Raw order rows", raw_rows)
print("\nRaw order rows:", raw_rows)
# ============================================================
# 3. STANDARDIZE CITY NAMES
# ============================================================
city_map = {
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}
def standardize_city(series):
    return (
        series.astype("string")
        .str.strip()
        .str.lower()
        .map(city_map)
    )
orders["city"] = standardize_city(orders["city"])
customers["city"] = standardize_city(customers["city"])
stores["city"] = standardize_city(stores["city"])
riders["city"] = standardize_city(riders["city"])
unknown_cities = (
    orders["city"].isna().sum()
    + customers["city"].isna().sum()
    + stores["city"].isna().sum()
    + riders["city"].isna().sum()
)
add_audit(
    "Unknown city values after mapping",
    int(unknown_cities),
    "All city values must map to the four known cities."
)
if unknown_cities > 0:
    raise ValueError(
        "Unknown city values found. Inspect raw city values before proceeding."
    )
print("\nCity standardization completed.")
print(orders["city"].value_counts())
# ============================================================
# 4. NORMALIZE TIMESTAMPS TO IST
# ============================================================
legacy_mask = orders["source_system"].eq("legacy_pos")
app_mask = orders["source_system"].eq("app")
if not (legacy_mask | app_mask).all():
    raise ValueError("Unexpected or missing source_system value found.")
orders["created_at_utc"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, UTC]"
)
# Legacy POS timestamps are UTC
orders.loc[legacy_mask, "created_at_utc"] = pd.to_datetime(
    orders.loc[legacy_mask, "created_at"],
    utc=True,
    errors="coerce"
)
# App timestamps are already IST
app_ist = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    errors="coerce"
).dt.tz_localize("Asia/Kolkata")
orders.loc[app_mask, "created_at_utc"] = (
    app_ist.dt.tz_convert("UTC")
)
# Convert every order timestamp to IST
orders["created_at_ist"] = (
    orders["created_at_utc"].dt.tz_convert("Asia/Kolkata")
)
timestamp_failures = int(orders["created_at_ist"].isna().sum())
add_audit(
    "Timestamp parsing failures",
    timestamp_failures,
    "Expected zero after source-specific timezone conversion."
)
if timestamp_failures > 0:
    raise ValueError("Timestamp conversion failed for some records.")
# Remove timezone metadata while retaining IST wall-clock time.
# This makes the CSV easier to import into MySQL and Power BI.
orders["created_at_ist"] = (
    orders["created_at_ist"].dt.tz_localize(None)
)
orders["order_date"] = orders["created_at_ist"].dt.date
orders["order_hour"] = orders["created_at_ist"].dt.hour
print("\nTimestamp conversion completed.")
print("Timestamp failures:", timestamp_failures)
# ============================================================
# 5. EXCLUDE TEST ORDERS
# ============================================================
test_rows = int(orders["is_test"].sum())
add_audit(
    "Test order rows excluded",
    test_rows,
    "Excluded from analytical order dataset."
)
orders = orders.loc[~orders["is_test"]].copy()
print("\nTest orders excluded:", test_rows)
# ============================================================
# 6. DUPLICATE ORDER INVESTIGATION AND REMOVAL
# ============================================================
# Keep source-system provenance for each order ID
source_summary = (
    orders.groupby("order_id")["source_system"]
    .agg(lambda x: "|".join(sorted(set(x))))
    .rename("source_systems")
)
row_counts = orders.groupby("order_id").size()
duplicate_ids = int((row_counts > 1).sum())
duplicate_rows_removed = int(orders["order_id"].duplicated().sum())
add_audit(
    "Repeated order IDs before deduplication",
    duplicate_ids,
    "Counted after excluding test orders."
)
add_audit(
    "Duplicate rows removed",
    duplicate_rows_removed,
    "One record retained per order_id after business-field validation."
)
# Stable retention: keep the first raw occurrence.
# The source_systems column preserves all source provenance.
orders["source_systems"] = orders["order_id"].map(source_summary)
orders = orders.drop_duplicates(
    subset=["order_id"],
    keep="first"
).copy()
if orders["order_id"].duplicated().any():
    raise ValueError("Duplicate order IDs remain after cleaning.")
print("\nRepeated IDs before deduplication:", duplicate_ids)
print("Duplicate rows removed:", duplicate_rows_removed)
# ============================================================
# 7. VALIDATE ORDER STATUSES AND REFUNDS
# ============================================================
valid_statuses = {"DELIVERED", "REFUNDED", "CANCELLED"}
unexpected_statuses = sorted(
    set(orders["status"].dropna().unique()) - valid_statuses
)
if unexpected_statuses:
    raise ValueError(f"Unexpected statuses: {unexpected_statuses}")
refund_rows = orders.loc[orders["status"].eq("REFUNDED")].copy()
delivered_rows = orders.loc[orders["status"].eq("DELIVERED")].copy()
cancelled_rows = orders.loc[orders["status"].eq("CANCELLED")].copy()
if (refund_rows["gmv"] >= 0).any():
    raise ValueError("A refund row has non-negative GMV.")
add_audit("Delivered rows retained", len(delivered_rows))
add_audit("Refund rows retained", len(refund_rows))
add_audit("Cancelled rows retained", len(cancelled_rows))
print("\nStatus counts after cleaning:")
print(orders["status"].value_counts())
print("\nRefund GMV:", round(refund_rows["gmv"].sum(), 2))
# ============================================================
# 8. ADD NIGHT / DAY CLASSIFICATION
# ============================================================
# Night definition: 00:00 inclusive to 04:00 exclusive
orders["hour_band"] = orders["order_hour"].apply(
    lambda hour: "Night" if 0 <= hour < 4 else "Day"
)
# ============================================================
# 9. RELATIONSHIP VALIDATION
# ============================================================
if customers["customer_id"].duplicated().any():
    raise ValueError("Duplicate customer IDs in customer dimension.")
if stores["store_id"].duplicated().any():
    raise ValueError("Duplicate store IDs in store dimension.")
if riders["rider_id"].duplicated().any():
    raise ValueError("Duplicate rider IDs in rider dimension.")
if experiment["customer_id"].duplicated().any():
    raise ValueError("Duplicate customer IDs in experiment assignment.")
unmatched_customers = int(
    (~orders["customer_id"].isin(customers["customer_id"])).sum()
)
unmatched_stores = int(
    (~orders["store_id"].isin(stores["store_id"])).sum()
)
unmatched_riders = int(
    (~orders["rider_id"].isin(riders["rider_id"])).sum()
)
unmatched_experiment = int(
    (~customers["customer_id"].isin(experiment["customer_id"])).sum()
)
add_audit("Orders without customers", unmatched_customers)
add_audit("Orders without stores", unmatched_stores)
add_audit("Orders without riders", unmatched_riders)
add_audit("Customers without experiment assignment", unmatched_experiment)
print("\nRelationship validation:")
print("Orders without customers:", unmatched_customers)
print("Orders without stores:", unmatched_stores)
print("Orders without riders:", unmatched_riders)
print("Customers without experiment assignment:", unmatched_experiment)
if any([
    unmatched_customers,
    unmatched_stores,
    unmatched_riders,
    unmatched_experiment
]):
    raise ValueError("Relationship validation failed.")
# ============================================================
# 10. SAVE CLEANED DATASETS
# ============================================================
orders.to_csv(
    CLEAN / "orders_cleaned.csv",
    index=False
)
customers.to_csv(
    CLEAN / "customers_cleaned.csv",
    index=False
)
stores.to_csv(
    CLEAN / "stores_cleaned.csv",
    index=False
)
riders.to_csv(
    CLEAN / "riders_cleaned.csv",
    index=False
)
experiment.to_csv(
    CLEAN / "experiment_cleaned.csv",
    index=False
)
# Preserve the cost sheet in the cleaned data folder
with open(RAW / "cost_sheet.json", encoding="utf-8") as f:
    cost_data = json.load(f)
with open(CLEAN / "cost_sheet.json", "w", encoding="utf-8") as f:
    json.dump(cost_data, f, indent=4)
# ============================================================
# 11. FINAL AUDIT AND SUMMARY
# ============================================================
add_audit("Final cleaned order rows", len(orders))
add_audit("Final unique order IDs", orders["order_id"].nunique())
add_audit("Final duplicate order IDs", orders["order_id"].duplicated().sum())
audit_df = pd.DataFrame(audit)
audit_df.to_csv(
    CLEAN / "data_quality_audit.csv",
    index=False
)
print("\n" + "=" * 60)
print("CLEANING COMPLETED")
print("=" * 60)
print("\nFinal order rows:", len(orders))
print("Unique order IDs:", orders["order_id"].nunique())
print("Duplicate order IDs:", orders["order_id"].duplicated().sum())
print("\nFinal status counts:")
print(orders["status"].value_counts())
print("\nFinal city counts:")
print(orders["city"].value_counts())
print("\nFiles saved in:", CLEAN)
print("\nData quality audit:")
print(audit_df.to_string(index=False))