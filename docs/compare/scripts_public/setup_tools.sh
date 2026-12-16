#!/bin/bash
# 겨룬 도구를 이 폴더의 tools/ 안에만 설치한다(전역 설치 없음). 필요한 것: git · Node.js 22 이상 · uv(파이썬 가상환경).
# 판은 2026-12-15 에 잰 것으로 고정. 최신판으로 재려면 아래 판 번호·커밋을 바꾼다.
set -euo pipefail
cd "$(dirname "$0")"; ROOT=$PWD; mkdir -p tools/src; cd tools
clone() { [ -d "src/$2" ] || git clone -q "https://github.com/$1.git" "src/$2"; git -C "src/$2" checkout -q "$3"; }
clone dayoooun/hwpx-mcp     dayoooun_hwpx-mcp     33711d3229abd63aece92f11cd35b9ec69338fa9
clone jkf87/hwpx-skill      jkf87_hwpx-skill      cb0caeab45465193dd374b54c565c9bcf065ec7e
clone imsebeom/hwpx-skills  imsebeom_hwpx-skills  98d0a9c898990c126c0e69e1f3cb3f6bab2b0675
clone DoHyun468/claw-hwp    DoHyun468_claw-hwp    95e17482457475c1939a49cdd2ff6f7ff7b97dd0
npm_in() { mkdir -p "$1"; (cd "$1"; [ -f package.json ] || npm init -y >/dev/null; shift; npm install --silent "$@"); }
npm_in npm_bench    @modelcontextprotocol/sdk@1.32.1
npm_in npm_on       on-munseo-local@0.3.9
npm_in npm_kordoc   kordoc@4.25.87
npm_in npm_treesoop hwp-mcp@0.3.0
npm_in npm_flamingo hwpx-mcp-server@0.5.6
[ -d build_dayoun ] || cp -R src/dayoooun_hwpx-mcp build_dayoun
(cd build_dayoun/mcp-server; npm install --silent; npm run build >/dev/null)
venv() { local d=$1; shift; [ -d "$d" ] || uv venv -q -p 3.12 "$d"; VIRTUAL_ENV=$PWD/$d uv pip install -q "$@"; }
HWPMCP="git+https://github.com/jkf87/hwp-mcp@8d5fbe56069b4035c367cf2409e4bea2102ba7b6"
venv venv_bench lxml==6.2.1 pdfminer.six==20260107 python-docx==1.1.2 openpyxl==3.1.5 python-pptx==1.0.2 python-hwpx==7.3.1
venv venv_python_hwpx python-hwpx==7.3.1 lxml==6.2.1
# hwpx-mcp-server 는 python-hwpx 를 딸려 받으므로 잰 판으로 고정
venv venv_hwpx_mcp_server hwpx-mcp-server==8.3.1 python-hwpx==7.3.1 sse-starlette==3.8.0
venv venv_airmang_ingest 'hwpx-mcp-server[ingest]==8.3.1' python-hwpx==7.3.1 sse-starlette==3.8.0
venv venv_jkf87skill -r src/jkf87_hwpx-skill/requirements-one-shot.txt python-hwpx==7.3.1
venv venv_jkf87hwp "$HWPMCP"
# 파싱 세부·속도(parse/)는 폴더 이름이 조금 다르다
mkdir -p "$ROOT/parse/tools"; cd "$ROOT/parse/tools"
npm_in npm hwp-mcp@0.3.0 kordoc@4.25.87 on-munseo-local@0.3.9 hwpx-mcp-server@0.5.6
for d in DoHyun468_claw-hwp jkf87_hwpx-skill imsebeom_hwpx-skills; do ln -sfn "../../tools/src/$d" "$d"; done
ln -sfn ../../tools/build_dayoun dayoooun_hwpx-mcp
PY=${PARSE_PY:-3.14}
[ -d venv ] || uv venv -q -p "$PY" venv
VIRTUAL_ENV=$PWD/venv uv pip install -q python-hwpx==7.3.1 hwpx-mcp-server==8.3.1 mcp==1.30.0 pdfminer.six==20260107 python-docx==1.2.0 openpyxl==3.1.5 python-pptx==1.0.2 psutil lxml==6.2.1
[ -d venv_jkf87mcp ] || uv venv -q -p "$PY" venv_jkf87mcp
VIRTUAL_ENV=$PWD/venv_jkf87mcp uv pip install -q "$HWPMCP"
echo "설치 끝"
