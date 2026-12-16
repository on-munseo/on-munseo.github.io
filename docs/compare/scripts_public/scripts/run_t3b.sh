#!/bin/bash
# T3 보조 — 표 전용 기능으로 다시 뽑기(T1 표본)
cd "$(dirname "$0")/.."
printf "%s\n" on_tables on_tables_all treesoop_tables dayoun_tables flamingo_tables | xargs -P 4 -I{} bash -c 'node scripts/run_read.mjs t1 {} lists/t1_hwpx.jsonl >> logs/run_t3b.log 2>&1'
echo "모두 끝 $(date +%T)" >> logs/run_t3b.log
