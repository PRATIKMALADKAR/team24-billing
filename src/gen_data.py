"""Generate 5 years (60 months) of SIMULATED meter data, Apr 2021 - Mar 2026."""
import csv, random
from pathlib import Path

random.seed(24)  # reproducible simulated data
season = {1: 0.95, 2: 1.00, 3: 1.15, 4: 1.25, 5: 1.00, 6: 0.75,
          7: 1.05, 8: 1.10, 9: 1.10, 10: 1.00, 11: 1.05, 12: 0.85}
GROWTH = 0.05   # assumed 5 percent yearly growth in load (new labs, hostels)
out = Path(__file__).resolve().parent.parent / "data" / "meter_readings.csv"

rows, reading, y, m = [], 100000, 2021, 4
for i in range(60):
    g = (1 + GROWTH) ** (i / 12)
    kwh = round(22000 * g * season[m] * random.uniform(0.95, 1.05))
    md = round(175 * g * season[m] * random.uniform(0.95, 1.05), 1)
    rows.append({"month": f"{y}-{m:02d}", "prev_reading_kwh": reading,
                 "curr_reading_kwh": reading + kwh, "max_demand_kva": md})
    reading += kwh
    m += 1
    if m == 13:
        m, y = 1, y + 1

# deliberately injected faults (to test data-quality handling)
rows[9]["max_demand_kva"] = ""                                      # 2022-01 missing value
rows[20]["curr_reading_kwh"] = rows[20]["prev_reading_kwh"] - 800   # 2022-12 negative usage
rows[28]["max_demand_kva"] = "N/A"                                  # 2023-08 non-numeric
rows[37]["max_demand_kva"] = 275.0                                  # 2024-05 above contract demand
rows[44]["curr_reading_kwh"] = rows[44]["prev_reading_kwh"]         # 2024-12 zero usage
rows[51]["max_demand_kva"] = 480.0                                  # 2025-07 out of range (> 375)

if out.exists():
    out.chmod(0o644)
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
print("Wrote", out, "-", len(rows), "records (", rows[0]["month"], "to", rows[-1]["month"], ")")
