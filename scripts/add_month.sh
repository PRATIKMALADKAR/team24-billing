#!/bin/bash
# Usage: ./scripts/add_month.sh YYYY-MM curr_reading_kwh max_demand_kva [force]
cd "$(dirname "$0")/.." || exit 1
F=data/meter_readings.csv
if [ $# -lt 3 ]; then echo "Usage: $0 YYYY-MM curr_reading_kwh max_demand_kva [force]"; exit 1; fi
[ -w "$F" ] || chmod u+w "$F"
sed -i 's/\r$//' "$F"
[ -n "$(tail -c1 "$F")" ] && echo >> "$F"
prev=$(tail -n 1 "$F" | cut -d, -f3)
last=$(tail -n 1 "$F" | cut -d, -f1)
if [ "$2" -le "$prev" ] && [ "$4" != "force" ]; then
  echo "REFUSED: current reading $2 must be greater than previous reading $prev (last month in file: $last)."
  echo "Add 'force' as a 4th argument only to test an abnormal case."
  exit 1
fi
echo "$1,$prev,$2,$3" >> "$F"
echo "Added row. Last 3 lines of the file now:"
tail -n 3 "$F"
python3 src/bill_prototype.py | tail -n 4
