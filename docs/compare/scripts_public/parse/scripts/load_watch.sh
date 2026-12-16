#!/bin/bash
# 속도 측정 동안 1분마다 load average 와 CPU 를 많이 쓰는 프로세스 5개를 적는다(보기만 함). 쓰임: scripts/load_watch.sh <끝낼 회차 로그>
W="$(cd "$(dirname "$0")/.." && pwd)"; LOG=$W/logs/load_watch.log
while true; do
  { echo "$(date '+%F %T') $(sysctl -n vm.loadavg)"; ps -Ao pcpu,comm -r | sed -n 2,6p | awk '{c=$2; n=split(c,a,"/"); printf "   %s%% %s\n", $1, a[n]}'; } >> $LOG
  [ -n "$1" ] && grep -q "^끝 " "$1" 2>/dev/null && break
  sleep 60
done
