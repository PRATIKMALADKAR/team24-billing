import csv
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
CONTRACT_KVA = 250.0        # assumed contract demand (kVA)
FIXED_RS_PER_KVA = 300.0    # assumed fixed charge (Rs/kVA/month)
MIN_BILLING_FRACTION = 0.80 # billing demand >= 80% of contract demand
PENALTY_FACTOR = 2.0        # excess demand charged at 2x fixed rate
TAX_RATE = 0.06             # assumed electricity tax
LOG = BASE / "logs" / "process.log"

def log(level, msg):
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S} {level} {msg}"
    print(line)
    with open(LOG, "a") as f:
        f.write(line + "\n")

def load_slabs(path):
    with open(path) as f:
        return [(float(r["from_kwh"]), float(r["to_kwh"]), float(r["rate_rs_per_kwh"]))
                for r in csv.DictReader(f)]

def energy_charge(kwh, slabs):
    total = 0.0
    for lo, hi, rate in slabs:
        if kwh > lo:
            total += (min(kwh, hi) - lo) * rate
    return total

def main():
    slabs = load_slabs(BASE / "config" / "tariff.csv")
    results = []
    with open(BASE / "data" / "meter_readings.csv") as f:
        for r in csv.DictReader(f):
            month = r["month"]
            try:
                prev = float(r["prev_reading_kwh"])
                curr = float(r["curr_reading_kwh"])
                md = float(r["max_demand_kva"])
            except ValueError:
                log("WARN", f"{month} missing or non-numeric field - skipped")
                continue
            kwh = curr - prev
            if kwh < 0:
                log("ERROR", f"{month} negative consumption ({kwh:.0f} kWh) - skipped")
                continue
            if md <= 0 or md > 1.5 * CONTRACT_KVA:
                log("ERROR", f"{month} demand {md} kVA out of range - skipped")
                continue
            if md > CONTRACT_KVA:
                log("ALERT", f"{month} max demand {md} kVA exceeds contract {CONTRACT_KVA} kVA")
            if kwh == 0:
                log("WARN", f"{month} zero consumption - fixed charges only")
            energy = energy_charge(kwh, slabs)
            fixed = max(md, MIN_BILLING_FRACTION * CONTRACT_KVA) * FIXED_RS_PER_KVA
            penalty = max(0.0, md - CONTRACT_KVA) * FIXED_RS_PER_KVA * PENALTY_FACTOR
            total = (energy + fixed + penalty) * (1 + TAX_RATE)
            log("INFO", f"{month} kWh={kwh:.0f} MD={md} bill_Rs {total:.0f}")
            results.append({"month": month, "kwh": kwh, "max_demand_kva": md,
                            "energy_rs": round(energy), "fixed_rs": round(fixed),
                            "penalty_rs": round(penalty), "total_rs": round(total),
                            "rs_per_kwh": round(total / kwh, 2) if kwh > 0 else "NA"})
    out = BASE / "reports" / "bill_summary.csv"
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=results[0].keys())
        w.writeheader()
        w.writerows(results)
    log("INFO", f"Summary written: {len(results)} months processed")

if __name__ == "__main__":
    main()
