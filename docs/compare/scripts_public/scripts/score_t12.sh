#!/bin/bash
# T1·T2·T3 채점 한 번에
cd "$(dirname "$0")/.."
T="on kordoc treesoop treesoop_md airmang airmang_text dayoun flamingo pyhwpx claw claw_md jkf87skill jkf87skill_tables imsebeom jkf87hwp"
P=tools/venv_bench/bin/python
$P scripts/score_read.py t1 lists/t1_hwpx.jsonl $T
$P scripts/score_read.py t2 lists/t2_hwp.jsonl $T
$P scripts/score_tables.py on kordoc treesoop airmang dayoun flamingo pyhwpx claw jkf87skill imsebeom treesoop_md airmang_text claw_md jkf87skill_tables on_tables on_tables_all treesoop_tables dayoun_tables flamingo_tables
