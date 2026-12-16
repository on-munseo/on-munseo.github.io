#!/bin/bash
# 정확도용 실행: 도구들을 4개씩 동시에(문서는 도구마다 하나씩 차례로). 여기서 잰 시간은 속도 결과에 쓰지 않는다.
# 쓰임: scripts/run_parse_all.sh <목록> <이름표>   (TOOLS 환경변수로 도구를 고를 수 있음)
cd "$(dirname "$0")/.."; W=$PWD
LIST=${1:-lists/parse_all.txt}; TAG=${2:-parse}
TOOLS=${TOOLS:-"onmunseo kordoc treesoop airmang flamingo dayoooun pyhwpx clawhwp jkf87 imsebeom"}
printf "%s\n" $TOOLS | \
  xargs -P 4 -I{} sh -c "tools/venv/bin/python scripts/runner.py --tool {} --list $LIST --tag $TAG > logs/run_${TAG}_{}.log 2>&1"
echo done
