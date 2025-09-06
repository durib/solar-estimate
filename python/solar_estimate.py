import os
import pandas as pd
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
from datetime import datetime

# ==== CONFIGURATION ====
excel_file = "SolarEstimate.xlsx"
value_column = "AC System Output (W)"
day_col = "Day"
month_col = "Month"
hour_col = "Hour"

# ==== ENV VARIABLES ====
energy_start = os.getenv("ENERGY_START", "2024-01-01")
start_date = datetime.strptime(energy_start, "%Y-%m-%d")

url = os.getenv("INFLUXDB_URL", "http://localhost:8086")
org = os.getenv("INFLUXDB_ORG", "default-org")
bucket = os.getenv("INFLUXDB_BUCKET", "solar-estimate")
token = os.getenv("INFLUXDB_TOKEN")

print(f"⚡ ENERGY_START = {start_date.date()}")
print(f"🌍 InfluxDB URL: {url}, Org: {org}, Bucket: {bucket}")

if not token:
    raise RuntimeError("❌ INFLUXDB_ADMIN_TOKEN not set in environment")

# ==== LOAD ALL SHEETS ====
dfs = pd.read_excel(excel_file, sheet_name=None, skiprows=31)

# ==== CONNECT TO INFLUXDB ====
client = InfluxDBClient(url=url, token=token, org=org)
write_api = client.write_api(write_options=SYNCHRONOUS)

total_points = 0

# ==== PROCESS EACH SHEET ====
for sheet_name, df in dfs.items():
    print(f"Processing sheet: {sheet_name}")

    df = df.dropna(subset=[value_column, day_col, month_col, hour_col])

    for _, row in df.iterrows():
        try:
            month = int(row[month_col])
            day = int(row[day_col])
            hour = int(row[hour_col])

            # ---- YEAR CALCULATION ----
            if (month, day) < (start_date.month, start_date.day):
                year = start_date.year + 1
            else:
                year = start_date.year

            timestamp = datetime(year=year, month=month, day=day, hour=hour)

            point = (
                Point("solar_output")
                .tag("sheet", sheet_name)
                .field("ac_output_watts", float(row[value_column]))
                .time(timestamp, WritePrecision.S)
            )
            write_api.write(bucket=bucket, org=org, record=point)
            total_points += 1

        except Exception as e:
            print(f"Skipping row in {sheet_name} due to error: {e}")

print(f"✅ Wrote {total_points} points to InfluxDB (across {len(dfs)} sheets)")
