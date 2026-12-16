#!/bin/bash
# 속도 측정 여러 회차를 잇달아(회차마다 도구 차례 같음). 쓰임: scripts/run_speed_rounds.sh r2 r3
cd "$(dirname "$0")/.."
for R in "$@"; do scripts/run_speed.sh $R; done
