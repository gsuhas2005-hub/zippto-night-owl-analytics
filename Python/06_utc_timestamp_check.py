import pandas as pd
from pathlib import Path
file_path = Path("data/raw/orders.csv")
if not file_path.exists():
    raise FileNotFoundError(f"Raw file not found: {file_path.resolve()}")
df = pd.read_csv(file_path, dtype=str)
if "created_at" not in df.columns:
    raise ValueError(
        f"created_at column not found. Available columns: {list(df.columns)}"
    )
utc_rows = df["created_at"].str.strip().str.endswith("Z", na=False)
print("========== Q11: UTC TIMESTAMP AUDIT ==========")
print(f"Total raw order rows: {len(df)}")
print(f"UTC-stamped rows: {int(utc_rows.sum())}")
print(f"Not UTC-stamped rows: {int((~utc_rows).sum())}")
print(f"Missing timestamps: {int(df['created_at'].isna().sum())}")
output = pd.DataFrame({
    "metric": [
        "Total raw order rows",
        "UTC-stamped rows",
        "Not UTC-stamped rows",
        "Missing timestamps"
    ],
    "value": [
        len(df),
        int(utc_rows.sum()),
        int((~utc_rows).sum()),
        int(df["created_at"].isna().sum())
    ]
})
output.to_csv("outputs/q11_utc_timestamp_audit.csv", index=False)
print("\nSaved: outputs/q11_utc_timestamp_audit.csv")