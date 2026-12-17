"""Test table for the billing application: normal, boundary and abnormal cases."""
import csv
from billing_app import (BASE, load_slabs, energy_charge, compute_bill, validate_row)

slabs = load_slabs(BASE / "config" / "tariff.csv")
rows = []


def check(name, kind, expected, obtained):
    if isinstance(obtained, float):
        obtained = round(obtained, 2)
    ok = abs(obtained - expected) < 0.5 if isinstance(expected, (int, float)) else obtained == expected
    rows.append({"test": name, "type": kind, "expected": expected, "obtained": obtained,
                 "result": "PASS" if ok else "FAIL"})


def rec(prev, curr, md):
    return {"prev_reading_kwh": prev, "curr_reading_kwh": curr, "max_demand_kva": md}


# normal cases
check("Energy charge for 12,000 kWh", "normal", 85000, energy_charge(12000, slabs))
check("Bill Apr-2024 (30,637 kWh, 219.7 kVA)", "normal", 325379, round(compute_bill(30637, 219.7, slabs)[3]))
check("Valid record accepted", "normal", "OK", validate_row(rec(100000, 123000, 180.0))[0])
# boundary cases
check("Energy at slab edge 5,000 kWh", "boundary", 32500, energy_charge(5000, slabs))
check("Energy just above edge 5,001 kWh", "boundary", 32507.5, energy_charge(5001, slabs))
check("Penalty at MD = contract (250 kVA)", "boundary", 0, compute_bill(20000, 250.0, slabs)[2])
check("Penalty at MD = 250.1 kVA", "boundary", 60, compute_bill(20000, 250.1, slabs)[2])
check("Fixed charge below 80% minimum (MD 150)", "boundary", 60000, compute_bill(20000, 150.0, slabs)[1])
check("Zero consumption: energy charge", "boundary", 0, compute_bill(0, 180.0, slabs)[0])
check("MD exactly 375 kVA accepted", "boundary", "OK", validate_row(rec(1000, 9000, 375.0))[0])
# abnormal cases
check("Missing demand value", "abnormal", "WARN", validate_row(rec(1000, 9000, ""))[0])
check("Non-numeric demand (N/A)", "abnormal", "WARN", validate_row(rec(1000, 9000, "N/A"))[0])
check("Negative consumption", "abnormal", "ERROR", validate_row(rec(9000, 8200, 180.0))[0])
check("Demand 480 kVA (out of range)", "abnormal", "ERROR", validate_row(rec(1000, 9000, 480.0))[0])
check("Zero or negative demand", "abnormal", "ERROR", validate_row(rec(1000, 9000, 0))[0])

print(f"{'No':<3} {'Type':<9} {'Test':<44} {'Expected':>9} {'Obtained':>9}  Result")
for i, r in enumerate(rows, 1):
    print(f"{i:<3} {r['type']:<9} {r['test']:<44} {str(r['expected']):>9} {str(r['obtained']):>9}  {r['result']}")
passed = sum(r["result"] == "PASS" for r in rows)
print(f"\n{passed}/{len(rows)} tests passed")
with open(BASE / "reports" / "test_results.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
