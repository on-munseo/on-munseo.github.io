#!/bin/bash
# 속도 — 도구를 하나씩 차례로(나란히 돌리지 않음), 데우기 1번 뒤. 다른 무거운 일이 돌지 않을 때 돌린다. 문서마다 그때 부하(load)를 적는다.
cd "$(dirname "$0")/.."
for task in t1 t2; do L=lists/t1_hwpx.jsonl; [ $task = t2 ] && L=lists/t2_hwp.jsonl
  for t in on kordoc treesoop airmang dayoun flamingo; do echo "$task $t 시작 $(date +%T) $(uptime | sed 's/.*averages: //')" >> logs/run_speed.log; node scripts/run_read.mjs ${task}s $t $L --speed >> logs/run_speed.log 2>&1; done
  for t in pyhwpx claw jkf87skill imsebeom; do echo "$task $t 시작 $(date +%T) $(uptime | sed 's/.*averages: //')" >> logs/run_speed.log; tools/venv_bench/bin/python scripts/run_read_cli.py ${task}s $t $L --speed >> logs/run_speed.log 2>&1; done
done
echo "t2 jkf87hwp 시작 $(date +%T)" >> logs/run_speed.log; node scripts/run_read.mjs t2s jkf87hwp lists/t2_hwp.jsonl --speed >> logs/run_speed.log 2>&1
echo "모두 끝 $(date +%T)" >> logs/run_speed.log
