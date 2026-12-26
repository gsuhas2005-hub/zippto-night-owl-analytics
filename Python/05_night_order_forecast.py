import pandas as pd
from pathlib import Path
project = Path(r"D:\Zippto Project")
input_file = project / "outputs" / "weekly_night_orders.csv"
output_file = project / "outputs" / "night_order_forecast.csv"
df = pd.read_csv(input_file)
df["week_start"] = pd.to_datetime(df["week_start"])
df = df.sort_values("week_start")
if df.empty or df["night_delivered_orders"].isna().any():
    raise ValueError("Missing or empty weekly order history.")
if df["week_start"].duplicated().any():
    raise ValueError("Duplicate week_start values found.")
# Use the latest three actual weeks
weekly_average = df["night_delivered_orders"].tail(3).mean()
last_week = df["week_start"].max()
forecast = pd.DataFrame({
    "week_start": [
        last_week + pd.Timedelta(weeks=i)
        for i in range(1, 5)
    ],
    "forecast_night_orders": [
        round(weekly_average)
    ] * 4
})
forecast.to_csv(output_file, index=False)
print("ACTUAL WEEKS:", len(df))
print("LATEST ACTUAL WEEK:", last_week.date())
print("THREE-WEEK AVERAGE:", round(weekly_average, 2))
print("\nFOUR-WEEK FORECAST:")
print(forecast.to_string(index=False))
print("\nTOTAL FORECAST ORDERS:",
      forecast["forecast_night_orders"].sum())
print("\nSaved:", output_file)