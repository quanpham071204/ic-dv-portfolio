#!/usr/bin/env bash
# Launch soc-25mhz-06L; keep the real exit code (L42).
cd ~/soc-teleport/SoC
echo "start $(date '+%F %T %z')" > ~/soc-teleport-logs/06L-exit.txt
NNA_PDK_ROOT=$HOME/m6-pdk NNA_CONFIG=openlane/soc/config-06L.json NNA_CTS_OVERLAY=0 \
  bash openlane/run_nna.sh --run-tag soc-25mhz-06L </dev/null > ~/soc-teleport-logs/06L.log 2>&1
rc=$?
echo "exit $rc $(date '+%F %T %z')" >> ~/soc-teleport-logs/06L-exit.txt
