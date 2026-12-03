#!/bin/bash
cd "$(dirname "$0")/.." || exit 1
echo "$(date '+%F %T') pipeline start" >> logs/pipeline.log
if ping -c 1 -W 2 github.com >/dev/null 2>&1; then
  echo "$(date '+%F %T') network OK" >> logs/pipeline.log
else
  echo "$(date '+%F %T') network DOWN" >> logs/pipeline.log
fi
python3 src/bill_prototype.py >> logs/pipeline.log 2>&1
echo "$(date '+%F %T') pipeline end" >> logs/pipeline.log
