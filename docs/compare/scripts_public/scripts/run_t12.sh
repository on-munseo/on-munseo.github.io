#!/bin/bash
# T1·T2 읽기 정확도 — 도구 × 목록을 4개씩 나란히 돌린다(CPU 를 다 쓰지 않게)
cd "$(dirname "$0")/.."
MCP="on kordoc treesoop airmang airmang_text dayoun flamingo jkf87hwp treesoop_md"
CLI="pyhwpx claw claw_md jkf87skill jkf87skill_tables imsebeom"
{
for task in t1 t2; do L=lists/t1_hwpx.jsonl; [ $task = t2 ] && L=lists/t2_hwp.jsonl
  for t in $MCP; do echo "node scripts/run_read.mjs $task $t $L"; done
  for t in $CLI; do echo "tools/venv_bench/bin/python scripts/run_read_cli.py $task $t $L"; done
done
} | xargs -P 4 -I{} bash -c '{} >> logs/run_t12.log 2>&1'
echo "모두 끝 $(date +%T)" >> logs/run_t12.log
