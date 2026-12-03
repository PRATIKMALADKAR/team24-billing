import csv, random
from pathlib import Path

random.seed(24)  # reproducible simulated data
season = {1:0.95,2:1.00,3:1.15,4:1.25,5:1.00,6:0.75,
          7:1.05,8:1.10,9:1.10,10:1.00,11:1.05,12:0.85}
out = Path(__file__).resolve().parent.parent / "data" / "meter_readings.csv"

rows, reading, y, m = [], 100000, 2024, 4
for _ in range(24):
    kwh = round(24000 * season[m] * random.uniform(0.95, 1.05))
    md = round(170 * season[m] * random.uniform(0.95, 1.05), 1)
    rows.append({"month": f"{y}-{m:02d}", "prev_reading_kwh": reading,
                 "curr_reading_kwh": reading + kwh, "max_demand_kva": md})
    reading += kwh
    m += 1
    if m == 13:
        m, y = 1, y + 1

# deliberately injected faults (to test data-quality handling)
rows[7]["max_demand_kva"] = 265.0                                    # exceeds contract demand
rows[10]["max_demand_kva"] = ""                                      # missing value
rows[15]["curr_reading_kwh"] = rows[15]["prev_reading_kwh"] - 500    # invalid (negative usage)

with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys())
    w.writeheader()
    w.writerows(rows)
print("Wrote", out, "-", len(rows), "records")
