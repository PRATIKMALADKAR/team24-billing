# Data Dictionary (SIMULATED data, seed 24)
| Field | Unit | Meaning | Range |
|---|---|---|---|
| month | YYYY-MM | Billing month | 2021-04 to 2026-03 (60 months) |
| prev_reading_kwh | kWh | Previous cumulative meter reading | >= 0 |
| curr_reading_kwh | kWh | Current cumulative meter reading | >= prev |
| max_demand_kva | kVA | Maximum demand in the month | 0 to 375 (1.5x contract) |

Model: seasonal pattern, 5 percent yearly load growth, random noise +/-5 percent.
Injected faults: 2022-01 missing demand, 2022-12 negative usage, 2023-08 "N/A" demand,
2024-05 demand 275 kVA, 2024-12 zero usage, 2025-07 demand 480 kVA (out of range).
Tariff (config/tariff.csv) and contract demand 250 kVA are project-defined assumptions.
