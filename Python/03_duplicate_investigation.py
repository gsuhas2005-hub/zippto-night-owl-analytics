from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw"
orders = pd.read_csv(DATA / "orders.csv", low_memory=False)
customers = pd.read_csv(DATA / "customers.csv")
# --------------------------------------------------
# 1. Check whether unmatched customers are test orders
# --------------------------------------------------
print("\n========== 1. UNMATCHED CUSTOMER INVESTIGATION ==========")
customer_match = orders["customer_id"].isin(customers["customer_id"])
print(pd.crosstab(
    orders["is_test"],
    customer_match,
    rownames=["Is test order"],
    colnames=["Customer exists"],
    margins=True
))
print("\nUnmatched customer rows by status:")
print(
    orders.loc[~customer_match]
    .groupby(["is_test", "status"])
    .size()
    .to_string()
)
# --------------------------------------------------
# 2. Understand repeated order IDs
# --------------------------------------------------
print("\n========== 2. REPEATED ORDER ID SUMMARY ==========")
duplicate_ids = orders[
    orders["order_id"].duplicated(keep=False)
].copy()
summary = duplicate_ids.groupby("order_id").agg(
    row_count=("order_id", "size"),
    source_count=("source_system", "nunique"),
    status_count=("status", "nunique"),
    customer_count=("customer_id", "nunique"),
    store_count=("store_id", "nunique"),
    gmv_count=("gmv", "nunique"),
    rider_count=("rider_id", "nunique"),
    test_flag_count=("is_test", "nunique")
)
print("Repeated order IDs:", len(summary))
print("\nRows per repeated ID:")
print(summary["row_count"].value_counts().sort_index())
print("\nNumber of distinct statuses per repeated ID:")
print(summary["status_count"].value_counts().sort_index())
print("\nNumber of source systems per repeated ID:")
print(summary["source_count"].value_counts().sort_index())
print("\nIDs with multiple statuses:")
print(summary[summary["status_count"] > 1].head(15))
print("\nIDs with different customers, stores, or GMV:")
print(
    summary[
        (summary["customer_count"] > 1)
        | (summary["store_count"] > 1)
        | (summary["gmv_count"] > 1)
    ].head(15)
)
# --------------------------------------------------
# 3. Check status combinations for repeated IDs
# --------------------------------------------------
print("\n========== 3. STATUS COMBINATIONS ==========")
status_combinations = (
    duplicate_ids.groupby("order_id")["status"]
    .agg(lambda x: " + ".join(sorted(set(x))))
    .value_counts()
)
print(status_combinations)
# --------------------------------------------------
# 4. Compare timestamps after converting both systems
#    to UTC for comparison
# --------------------------------------------------
print("\n========== 4. TIMESTAMP NORMALIZATION CHECK ==========")
# Identify the timestamp source
legacy_mask = orders["source_system"].eq("legacy_pos")
app_mask = orders["source_system"].eq("app")
# Create a consistent timezone-aware UTC column
orders["created_at_utc"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, UTC]"
)
# Legacy POS timestamps are already marked as UTC
orders.loc[legacy_mask, "created_at_utc"] = pd.to_datetime(
    orders.loc[legacy_mask, "created_at"],
    utc=True,
    errors="coerce"
)
# App timestamps are naive but represent IST
app_ist = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    errors="coerce"
).dt.tz_localize("Asia/Kolkata")
# Convert app timestamps to UTC for a consistent comparison
orders.loc[app_mask, "created_at_utc"] = app_ist.dt.tz_convert("UTC")
# Convert all timestamps to IST for business analysis
orders["created_at_ist"] = orders["created_at_utc"].dt.tz_convert(
    "Asia/Kolkata"
)
print("Legacy POS rows:", legacy_mask.sum())
print("App rows:", app_mask.sum())
print("UTC parsing failures:", orders["created_at_utc"].isna().sum())
print("IST parsing failures:", orders["created_at_ist"].isna().sum())
print("\nTimestamp conversion examples:")
print(
    orders[
        ["source_system", "created_at", "created_at_utc", "created_at_ist"]
    ].head(15).to_string(index=False)
)
print("\n========== TIMESTAMP NORMALIZATION COMPLETE ==========")
# --------------------------------------------------
# 5. Refund linkage check
# --------------------------------------------------
print("\n========== 5. REFUND LINKAGE ==========")
status_by_id = orders.groupby("order_id")["status"].agg(
    lambda x: set(x)
)
refund_ids = set(
    orders.loc[orders["status"] == "REFUNDED", "order_id"]
)
delivered_ids = set(
    orders.loc[orders["status"] == "DELIVERED", "order_id"]
)
print("Unique refund IDs:", len(refund_ids))
print("Refund IDs also appearing as delivered:", len(refund_ids & delivered_ids))
print("Refund IDs without a delivered row:", len(refund_ids - delivered_ids))
print("\nStatus combinations for refund IDs:")
print(
    orders[orders["order_id"].isin(refund_ids)]
    .groupby("order_id")["status"]
    .agg(lambda x: " + ".join(sorted(set(x))))
    .value_counts()
)
print("\n========== INVESTIGATION COMPLETE ==========")
# --------------------------------------------------
# 6. FINAL DUPLICATE FIELD VALIDATION
# --------------------------------------------------
print("\n========== 6. FINAL DUPLICATE FIELD VALIDATION ==========")
# Work on a copy; do not modify the original orders
check = orders.copy()
# Standardize city spellings for comparison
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
check["city_compare"] = (
    check["city"].astype("string").str.strip().str.lower()
    .map(city_map)
)
# Compare timestamps after conversion to IST
check["timestamp_compare"] = orders["created_at_ist"]
# Exclude only technical source fields from business comparison
comparison_columns = [
    "customer_id",
    "store_id",
    "rider_id",
    "city_compare",
    "timestamp_compare",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]
repeated = check[
    check["order_id"].duplicated(keep=False)
]
differences = repeated.groupby("order_id")[
    comparison_columns
].nunique(dropna=False)
different_fields = differences.columns[
    (differences > 1).any()
].tolist()
print("Repeated IDs:", repeated["order_id"].nunique())
print("Business fields with differences:", different_fields)
print("\nDistinct value counts across repeated IDs:")
print(differences.max().sort_values(ascending=False).to_string())
print("\nRepeated IDs with any business-field differences:")
problem_ids = differences[(differences > 1).any(axis=1)]
print("Count:", len(problem_ids))
print(problem_ids.head(20).to_string())
print("\nSource-system combinations:")
print(
    repeated.groupby("order_id")["source_system"]
    .nunique().value_counts().sort_index().to_string()
)
print("\n========== FINAL DUPLICATE VALIDATION COMPLETE ==========")