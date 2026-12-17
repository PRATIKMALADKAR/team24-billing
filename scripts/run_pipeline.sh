#!/bin/bash
# Full pipeline: network check -> billing app -> tests. Run by hand or by cron.
cd "$(dirname "$0")/.." || exit 1
LOG=logs/pipeline.log
echo "$(date '+%F %T') pipeline start" >> $LOG
if ping -c 1 -W 2 github.com >/dev/null 2>&1; then
  echo "$(date '+%F %T') network OK" >> $LOG
else
  echo "$(date '+%F %T') network DOWN" >> $LOG
fi
python3 src/billing_app.py >> $LOG 2>&1 || echo "$(date '+%F %T') billing_app FAILED" >> $LOG
python3 src/test_cases.py | tail -1 >> $LOG 2>&1
echo "$(date '+%F %T') pipeline end" >> $LOG
