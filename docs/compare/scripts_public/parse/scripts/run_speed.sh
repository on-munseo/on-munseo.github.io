#!/bin/bash
# 깨끗한 속도·메모리 측정 — 도구마다 차례로, 문서마다 하나씩(병렬 없음), 데우기 1번 뒤.
# 다른 무거운 일이 돌지 않을 때 돌린다. 시작·끝 load average 를 적는다.
# 쓰임: scripts/run_speed.sh [회차 이름(기본 r1)]
cd "$(dirname "$0")/.."; W=$PWD
R=${1:-r1}
LOG=logs/speed_$R.log
TOOLS="onmunseo kordoc treesoop airmang flamingo dayoooun pyhwpx clawhwp jkf87 imsebeom jkf87mcp"
echo "시작 $(date '+%F %T') $(uptime)" >> $LOG
for t in $TOOLS; do
  for L in speed_hwpx300 speed_hwp_all; do
    tag=${L/speed_/sp${R}_}
    echo "$(date '+%F %T') $t $L 앞 load: $(sysctl -n vm.loadavg)" >> $LOG
    tools/venv/bin/python scripts/runner.py --tool $t --list lists/$L.txt --tag $tag >> $LOG 2>&1
    echo "$(date '+%F %T') $t $L 뒤 load: $(sysctl -n vm.loadavg)" >> $LOG
  done
done
echo "끝 $(date '+%F %T') $(uptime)" >> $LOG
