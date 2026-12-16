# 한글 문서 도구 비교 — 측정 대본

`benchmark_2026-12.md`의 숫자를 낸 대본입니다. On 문서를 만든 쪽이 AI(Claude)로 짜고 돌렸습니다. 도구 판은 2026-12-15에 잰 것으로 고정했습니다.

## 필요한 것

git · Node.js 22 이상 · [uv](https://docs.astral.sh/uv/)(파이썬 3.12와 3.14를 받아 씀) · macOS에서만 돌려 봤습니다. 도구는 이 폴더의 `tools/` 안에만 설치됩니다. 법령 대본은 파이썬 표준 라이브러리만 씁니다(잴 때는 Python 3.9).

- 판을 고정하지 않은 것: psutil(속도 측정용)과, npm 꾸러미가 딸려 받는 하위 꾸러미.
- 공개 사본으로 처음부터 다시 돌려 본 것은 T1~T7과 P1~P7입니다. **P8, 속도, 법령 서버를 부르는 대본은 공개 사본으로 돌려 보지 않았습니다.** `fetch_docs.py`는 문서 3개만 받아 봤습니다.
- `lists_public`의 `t5_hwpx`·`t7_sources`는 이번에 고른 결과를 적어 둔 것이고, 대본은 읽지 않습니다. T5·T7 표본은 `make_t5_tasks.py`·`make_t7.py`가 받아 둔 T1 문서에서 씨앗 1215로 다시 고르므로, 받은 문서가 빠지면 다른 20개가 골라질 수 있습니다.

## 1. 준비

```bash
./setup_tools.sh
python3 fetch_docs.py --lists ../lists_public --docs ~/bench_docs        # 문서마다 1초씩 쉽니다
python3 make_local_lists.py --lists ../lists_public --docs ~/bench_docs  # 빠진 문서 수를 알려 줍니다
export BENCH_DOCS=~/bench_docs    # 도구가 읽어도 되는 문서 폴더
B=tools/venv_bench/bin/python; H=tools/venv_python_hwpx/bin/python
```

「재배포 불가」 문서(CX-…)는 기본으로 받지 않습니다. 해당 기관의 이용 조건을 확인한 뒤 `--with-restricted`로 받으세요. T6은 이 문서가 있어야 돌아갑니다.

## 2. 읽기·표·만들기·고치기·채우기·그 밖 형식 (T1~T7)

```bash
$B scripts/make_gt_pdf.py lists/t1_hwpx.jsonl lists/t2_hwp.jsonl   # 정답
$B scripts/make_gt_tables.py lists/t1_hwpx.jsonl
scripts/run_t12.sh; scripts/run_t3b.sh; scripts/score_t12.sh       # T1·T2·T3

for t in on on_gov kordoc airmang treesoop treesoop_style dayoun dayoun_style flamingo flamingo_build; do node scripts/run_t4.mjs $t; done
for t in pyhwpx pyhwpx_style claw jkf87skill imsebeom; do $B scripts/run_t4_cli.py $t; done
$B scripts/make_t4_outputs.py                                      # 만든 파일을 세 도구로 다시 읽음
for t in on kordoc; do node scripts/run_read.mjs t4r $t lists/t4_outputs.jsonl; done
$B scripts/run_read_cli.py t4r pyhwpx lists/t4_outputs.jsonl; $H scripts/score_t4.py

$B scripts/make_t5_tasks.py
for t in on treesoop airmang dayoun flamingo kordoc; do node scripts/run_t5.mjs $t; done
for t in pyhwpx pyhwpx_all imsebeom claw jkf87skill; do $B scripts/run_t5_cli.py $t; done
$H scripts/score_t5.py on treesoop airmang dayoun flamingo kordoc pyhwpx pyhwpx_all imsebeom claw jkf87skill

$B scripts/make_t6_tasks.py lists/t6_src
for t in on kordoc airmang dayoun flamingo; do node scripts/run_t6.mjs $t; done
for t in jkf87skill claw; do $B scripts/run_t6_cli.py $t; done
$H scripts/score_t6.py on kordoc airmang dayoun flamingo jkf87skill claw

$B scripts/make_t7.py; scripts/run_t7.sh; $B scripts/score_t7.py kordoc on airmang airmang_ingest treesoop claw
```

`airmang_ingest`는 답에 파일 경로를 함께 냅니다. 이 폴더까지의 경로에 한글이 있으면 그 글자가 군더더기로 세어져 정밀도가 내려가니, 영문 경로에 두고 돌리세요.

T4 점수는 「열림 %, 글 재현율 %, 표 보존 %, 제목 모양 다름 %」 네 값의 평균입니다. `on_gov`(On 문서 `on_write_gov` 보고서 꼴)는 보조 줄입니다. 글 재현율은 만든 파일을 python-hwpx·kordoc·On 문서로 다시 읽은 값의 평균이고, T4~T6의 「열림·유효」는 python-hwpx로 열어 봅니다.

## 3. 파싱 세부·속도 (P1~P8)

```bash
cd parse; P=tools/venv/bin/python
$P scripts/gt_hwpx.py lists/gt_all.txt raw/gt 4
scripts/run_parse_all.sh lists/parse_all.txt parse
scripts/run_parse_all.sh lists/p7_pdf50.txt pdf
$P scripts/score_parse.py; $P scripts/summarize_parse.py; $P scripts/score_pdf.py
$P scripts/score_office.py gt; scripts/run_parse_all.sh lists/p8_office.txt office; $P scripts/score_office.py score
scripts/run_speed_rounds.sh r1 r2 r3     # 다른 프로그램을 끄고
for r in r1 r2 r3; do $P scripts/summarize_speed.py $r; done; cd ..
```

## 4. 법령 (L1~L4)

공개 서버를 실제로 부릅니다. 남의 서버이니 간격을 줄이거나 되풀이해 돌리지 마세요. On 근거는 이어 부르면 하루 막힐 수 있습니다. 도구 이름표는 `on`·`moleg`(법제처)·`gomdori`(chrisryugj 공개 서버)·`beopmang`(법망)입니다.

```bash
cd law; K=on,moleg,gomdori,beopmang; O=moleg,gomdori,beopmang
python3 -I scripts/l1_fill_gt.py                                   # law.go.kr에서 정답 조문을 받음
python3 -I scripts/run_l1.py $K; python3 -I scripts/score_l1.py $K
python3 -I scripts/run_l2.py $O; python3 -I scripts/run_l2_batch.py $O; python3 -I scripts/run_l2_citeonly.py beopmang
python3 -I scripts/run_l3.py $O; python3 -I scripts/run_on_late.py  # On 근거의 L2·L3(15초 간격)
python3 -I scripts/score_l3.py $K; python3 -I scripts/score_l3_cases.py $K
python3 -I scripts/run_l4_idle.py $K
```

L2에서 잡은 수는 저장된 답(`raw/L2*`)을 보고 셌고, 채점 대본은 없습니다. 문장 40개(`law/lists/L2_문장40.tsv`)는 만든 쪽이 썼고, 그 가운데 24개가 의료·응급 법률을 인용합니다.

L3 자동 판정(`score_l3.py`)은 답을 눈으로 확인해 2칸을 0으로 고쳤습니다. 이 고침은 대본에 들어 있지 않아, 그대로 돌리면 On 근거 13/30, 법망 1/30이 나옵니다(문서의 값은 12/30, 0/30). 고친 두 칸은 다음과 같습니다. 대본의 과제 이름표는 가 = 위임 잇기, 나 = 최근 개정 공포일, 다 = 별표·서식입니다.

| 도구 | 칸 | 0으로 고친 까닭 |
|---|---|---|
| 법망(`beopmang`) | 「다」(별표·서식) 1건 | 다른 법률의 글이 정답 별표 이름과 맞아떨어진 것 |
| On 근거(`on`) | 「나」(최근 개정 공포일) 공공기관의 정보공개에 관한 법률 1건 | 답에 공포일은 없었고, 조문의 개정 표시(`<개정 2023.5.16>`)가 공포일과 같은 날이었던 것 |

## 폴더

| 자리 | 내용 |
|---|---|
| `scripts/` | T1~T7 실행·채점. `overview.py`는 「한눈에 보기」 표와 「앞섬·뒤짐·비슷」 판정(값은 결과 표에서 손으로 옮겨 적은 것, 숫자를 새로 재지 않음). `make_lists.py`는 처음 표본을 뽑은 대본으로, 공개 흐름에서는 쓰지 않음(대신 `make_local_lists.py`) |
| `parse/scripts/` | P1~P8과 속도. 이 가운데 `make_lists.py`·`make_index.py`·`features.py`·`pick_pdf.py`는 처음 표본을 뽑을 때 쓴 것으로, 이 저장소에 없는 원래 문서 묶음(`manifest.jsonl`)이나 그것으로 만든 전체 목록(`lists/all_hwpx.txt` 등)을 읽습니다. **공개 흐름에서는 쓰지 않습니다**(목록은 `lists_public`, 경로는 `make_local_lists.py`가 만듦) |
| `law/scripts/`·`law/lists/` | 법령 과제와 정답(조문 글은 싣지 않음) |
| `t4/` | 만들기 과제의 원고 10개 |

문서 파일과 도구의 출력은 싣지 않습니다.

## 라이선스

이 폴더(`scripts_public/`)의 대본과 원고(`t4/`)는 MIT 라이선스입니다(`LICENSE`). On 문서 프로그램(`on-munseo-local`)의 이용 조건과는 따로입니다. 대본이 받는 문서는 각 문서의 이용 조건(`lists_public`의 `license` 칸)을 따르고, 겨룬 도구는 각 도구의 라이선스를 따릅니다.
