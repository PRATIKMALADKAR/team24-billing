"""Electricity billing and tariff analysis - Team 24 (final application).
Usage: python3 src/billing_app.py [input_csv]
"""
import calendar
import csv
import sys
from datetime import datetime
from pathlib import Path

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
except ImportError:          # graphs are optional
    plt = None

BASE = Path(__file__).resolve().parent.parent
CONTRACT_KVA = 250.0         # assumed contract demand (kVA)
FIXED_RS_PER_KVA = 300.0     # assumed fixed charge (Rs/kVA/month)
MIN_BILLING_FRACTION = 0.80  # billing demand >= 80% of contract demand
PENALTY_FACTOR = 2.0         # excess demand charged at 2x fixed rate
TAX_RATE = 0.06              # assumed electricity tax
POWER_FACTOR = 0.95          # assumed, used for load factor
MAX_VALID_KVA = 1.5 * CONTRACT_KVA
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


def validate_row(r):
    """Return (level, message, values). level is OK / WARN / ERROR."""
    try:
        prev = float(r["prev_reading_kwh"])
        curr = float(r["curr_reading_kwh"])
        md = float(r["max_demand_kva"])
    except (ValueError, TypeError, KeyError):
        return "WARN", "missing or non-numeric field - skipped", None
    kwh = curr - prev
    if kwh < 0:
        return "ERROR", f"negative consumption ({kwh:.0f} kWh) - skipped", None
    if md <= 0 or md > MAX_VALID_KVA:
        return "ERROR", f"demand {md} kVA out of range - skipped", None
    return "OK", "", (kwh, md)


def compute_bill(kwh, md, slabs):
    energy = energy_charge(kwh, slabs)
    fixed = max(md, MIN_BILLING_FRACTION * CONTRACT_KVA) * FIXED_RS_PER_KVA
    penalty = max(0.0, md - CONTRACT_KVA) * FIXED_RS_PER_KVA * PENALTY_FACTOR
    total = (energy + fixed + penalty) * (1 + TAX_RATE)
    return energy, fixed, penalty, total


def hours_in_month(month):
    y, m = int(month[:4]), int(month[5:7])
    return calendar.monthrange(y, m)[1] * 24


def month_index(month):
    return int(month[:4]) * 12 + int(month[5:7])


def fin_year(month):
    y, m = int(month[:4]), int(month[5:7])
    s = y if m >= 4 else y - 1
    return f"FY{s}-{(s + 1) % 100:02d}"


def process(input_csv, slabs):
    results, skipped = [], 0
    with open(input_csv) as f:
        for r in csv.DictReader(f):
            month = r["month"]
            level, msg, vals = validate_row(r)
            if level != "OK":
                log(level, f"{month} {msg}")
                skipped += 1
                continue
            kwh, md = vals
            if md > CONTRACT_KVA:
                log("ALERT", f"{month} max demand {md} kVA exceeds contract {CONTRACT_KVA} kVA")
            if kwh == 0:
                log("WARN", f"{month} zero consumption - fixed charges only")
            energy, fixed, penalty, total = compute_bill(kwh, md, slabs)
            pre_tax = energy + fixed + penalty
            lf = kwh / (md * POWER_FACTOR * hours_in_month(month))
            log("INFO", f"{month} kWh={kwh:.0f} MD={md} bill_Rs {total:.0f}")
            results.append({
                "month": month, "fy": fin_year(month), "kwh": round(kwh),
                "max_demand_kva": md, "energy_rs": round(energy), "fixed_rs": round(fixed),
                "penalty_rs": round(penalty), "total_rs": round(total),
                "rs_per_kwh": round(total / kwh, 2) if kwh > 0 else "NA",
                "load_factor": round(lf, 3),
                "energy_pct": round(100 * energy / pre_tax, 1),
                "fixed_pct": round(100 * fixed / pre_tax, 1),
                "penalty_pct": round(100 * penalty / pre_tax, 1),
                "mom_change_pct": ""})
    for i in range(1, len(results)):          # month-on-month: consecutive, non-zero months only
        a, b = results[i - 1], results[i]
        consecutive = month_index(b["month"]) - month_index(a["month"]) == 1
        if consecutive and a["kwh"] > 0 and b["kwh"] > 0:
            b["mom_change_pct"] = round(100 * (b["total_rs"] - a["total_rs"]) / a["total_rs"], 1)
    return results, skipped


def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def yearly(results):
    out = {}
    for r in results:
        y = out.setdefault(r["fy"], {"fy": r["fy"], "months": 0, "kwh": 0, "total_rs": 0,
                                     "energy_rs": 0, "fixed_rs": 0, "penalty_rs": 0,
                                     "peak_md_kva": 0, "alert_months": 0})
        y["months"] += 1
        for k in ("kwh", "total_rs", "energy_rs", "fixed_rs", "penalty_rs"):
            y[k] += r[k]
        y["peak_md_kva"] = max(y["peak_md_kva"], r["max_demand_kva"])
        y["alert_months"] += r["max_demand_kva"] > CONTRACT_KVA
    rows = list(out.values())
    for y in rows:
        y["avg_rs_per_kwh"] = round(y["total_rs"] / y["kwh"], 2)
    return rows


def write_report(results, skipped, fy_rows, path):
    tot = sum(r["total_rs"] for r in results)
    en, fx, pn = (sum(r[k] for r in results) for k in ("energy_rs", "fixed_rs", "penalty_rs"))
    pre = en + fx + pn
    valid = [r for r in results if r["rs_per_kwh"] != "NA"]
    top = sorted(results, key=lambda r: r["total_rs"], reverse=True)[:3]
    worst_rate = max(valid, key=lambda r: r["rs_per_kwh"])
    low_lf = min(valid, key=lambda r: r["load_factor"])
    jump = max((r for r in results if r["mom_change_pct"] != ""), key=lambda r: r["mom_change_pct"])
    alerts = [r for r in results if r["max_demand_kva"] > CONTRACT_KVA]
    lines = [
        "ELECTRICITY BILLING ANALYSIS REPORT (SIMULATED DATA, project-defined tariff)",
        f"Generated: {datetime.now():%Y-%m-%d %H:%M:%S}",
        f"Period: {results[0]['month']} to {results[-1]['month']}",
        f"Months billed: {len(results)}   Records skipped (bad data): {skipped}",
        f"Total estimated bill: Rs {tot:,}",
        f"Total energy: {sum(r['kwh'] for r in results):,} kWh",
        "",
        "COST CONTRIBUTORS (before tax)",
        f"  Slab energy charge : Rs {en:,}  ({100 * en / pre:.1f}%)",
        f"  Fixed demand charge: Rs {fx:,}  ({100 * fx / pre:.1f}%)",
        f"  Demand penalty     : Rs {pn:,}  ({100 * pn / pre:.1f}%)",
        "",
        "TOP 3 COSTLIEST MONTHS",
    ] + [f"  {r['month']}: Rs {r['total_rs']:,} ({r['kwh']:,} kWh, MD {r['max_demand_kva']} kVA)" for r in top] + [
        "",
        f"Highest cost per kWh : {worst_rate['month']} at Rs {worst_rate['rs_per_kwh']}/kWh",
        f"Lowest load factor   : {low_lf['month']} (LF = {low_lf['load_factor']})",
        f"Largest month-on-month rise: {jump['month']} (+{jump['mom_change_pct']}%)",
        f"Months with max demand above {CONTRACT_KVA:.0f} kVA: {len(alerts)}  -> "
        + ", ".join(r["month"] for r in alerts),
        "",
        "YEARLY SUMMARY (financial year, April-March)",
    ] + [f"  {y['fy']}: Rs {y['total_rs']:,}  {y['kwh']:,} kWh  avg Rs {y['avg_rs_per_kwh']}/kWh  "
         f"peak {y['peak_md_kva']} kVA  penalty Rs {y['penalty_rs']:,}  alerts {y['alert_months']}"
         for y in fy_rows] + [
        "",
        "RECOMMENDATION",
        "  Keep maximum demand below the contract demand (stagger lab/AC load) to avoid the 2x penalty;",
        "  shifting energy out of the top slab (above 30,000 kWh) also lowers the average Rs/kWh.",
    ]
    Path(path).write_text("\n".join(lines) + "\n")


def make_charts(results, fy_rows):
    if plt is None:
        log("WARN", "matplotlib not installed - charts skipped")
        return
    months = [r["month"] for r in results]
    step = max(1, len(months) // 12)
    ticks = list(range(0, len(months), step))
    colors = ["#C0392B" if r["max_demand_kva"] > CONTRACT_KVA else "#2A9D8F" for r in results]
    plt.figure(figsize=(10, 4.5))
    plt.bar(range(len(months)), [r["total_rs"] / 1e5 for r in results], color=colors)
    plt.xticks(ticks, [months[i] for i in ticks], rotation=45, ha="right")
    plt.ylabel("Estimated bill (Rs lakh)")
    plt.title("Monthly bill (red = max demand above contract) - simulated data")
    plt.tight_layout()
    plt.savefig(BASE / "reports" / "monthly_bill.png", dpi=130)
    plt.close()
    plt.figure(figsize=(10, 4.5))
    plt.plot(range(len(months)), [r["max_demand_kva"] for r in results], marker="o", ms=3, color="#1F2A44")
    plt.axhline(CONTRACT_KVA, color="#C0392B", ls="--", label=f"Contract demand {CONTRACT_KVA:.0f} kVA")
    plt.xticks(ticks, [months[i] for i in ticks], rotation=45, ha="right")
    plt.ylabel("Maximum demand (kVA)")
    plt.title("Maximum demand vs contract demand - simulated data")
    plt.legend()
    plt.tight_layout()
    plt.savefig(BASE / "reports" / "max_demand.png", dpi=130)
    plt.close()
    plt.figure(figsize=(8, 4.5))
    x = range(len(fy_rows))
    en = [y["energy_rs"] / 1e5 for y in fy_rows]
    fx = [y["fixed_rs"] / 1e5 for y in fy_rows]
    pn = [y["penalty_rs"] / 1e5 for y in fy_rows]
    plt.bar(x, en, label="Energy (slab)", color="#2A9D8F")
    plt.bar(x, fx, bottom=en, label="Fixed demand", color="#F2A900")
    plt.bar(x, pn, bottom=[a + b for a, b in zip(en, fx)], label="Penalty", color="#C0392B")
    plt.xticks(x, [y["fy"] for y in fy_rows])
    plt.ylabel("Cost before tax (Rs lakh)")
    plt.title("Cost contributors by financial year - simulated data")
    plt.legend()
    plt.tight_layout()
    plt.savefig(BASE / "reports" / "cost_breakdown.png", dpi=130)
    plt.close()
    log("INFO", "Charts written: monthly_bill.png, max_demand.png, cost_breakdown.png")


def main():
    input_csv = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE / "data" / "meter_readings.csv"
    slabs = load_slabs(BASE / "config" / "tariff.csv")
    results, skipped = process(input_csv, slabs)
    if not results:
        log("ERROR", "no valid records - nothing to report")
        return
    fy_rows = yearly(results)
    write_csv(BASE / "reports" / "bill_summary.csv", results)
    write_csv(BASE / "reports" / "yearly_summary.csv", fy_rows)
    write_report(results, skipped, fy_rows, BASE / "reports" / "analysis_report.txt")
    make_charts(results, fy_rows)
    log("INFO", f"Summary written: {len(results)} months processed, {skipped} skipped")


if __name__ == "__main__":
    main()
