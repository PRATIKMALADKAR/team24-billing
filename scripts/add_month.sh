#!/bin/bash
# Usage: ./scripts/add_month.sh MONTH CURR_READING_KWH MAX_DEMAND_KVA
# Example: ./scripts/add_month.sh 2026-04 450000 190.5
cd "$(dirname "$0")/.." || exit 1
if [ $# -ne 3 ]; then echo "Usage: $0 YYYY-MM curr_reading_kwh max_demand_kva"; exit 1; fi
prev=$(tail -n 1 data/meter_readings.csv | tr -d '\r' | cut -d, -f3)
echo "$1,$prev,$2,$3" >> data/meter_readings.csv
echo "Added: $1,$prev,$2,$3"
