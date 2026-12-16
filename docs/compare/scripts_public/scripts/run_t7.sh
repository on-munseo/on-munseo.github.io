#!/bin/bash
# T7 그 밖 형식 읽기 — 형식을 읽는다고 적힌 도구(kordoc·On 문서)와, 적혀 있지 않아도 대표 읽기 기능에 넣어 보는 도구(hwpx-mcp-server·treesoop·claw)
cd "$(dirname "$0")/.."
for t in kordoc on airmang airmang_ingest treesoop; do node scripts/run_read.mjs t7 $t lists/t7_files.jsonl >> logs/run_t7.log 2>&1; done
tools/venv_bench/bin/python scripts/run_read_cli.py t7 claw lists/t7_files.jsonl >> logs/run_t7.log 2>&1
echo "모두 끝 $(date +%T)" >> logs/run_t7.log
