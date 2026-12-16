#!/usr/bin/env python3
# 공개 흐름에서는 쓰지 않음 — 처음 표본을 뽑을 때 쓴 대본으로, 이 저장소에 없는 원래 문서 묶음(manifest.jsonl)을 찾는다. 같은 문서로 다시 재려면 ../../make_local_lists.py 를 쓴다.
"""표본 목록 만들기(씨앗 1215). 결과: lists/*.txt (id<TAB>절대경로)."""
import json, os, random
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEED = 1215
def load(fmt):
    d = {}
    for l in open(f'{W}/lists/all_{fmt}.txt', encoding='utf-8'):
        if l.startswith('#'): continue
        i, p, pair, corp = l.rstrip('\n').split('\t')
        d[i] = (p, pair, corp)
    return d
HX, HW, PD = load('hwpx'), load('hwp'), load('pdf')
F = {}
for l in open(f'{W}/lists/features.jsonl', encoding='utf-8'):
    f = json.loads(l); F[f['id']] = f
gt_ok = set(F)
def write(name, ids, src, note):
    with open(f'{W}/lists/{name}.txt', 'w', encoding='utf-8') as f:
        f.write(f'# {note} — 씨앗 {SEED}, {len(ids)}개\n')
        for i in ids:
            f.write(f'{i}\t{src[i][0]}\n')
    print(name, len(ids))
def samp(pool, k, salt):
    pool = sorted(pool)
    r = random.Random(f'{SEED}-{salt}')
    return sorted(r.sample(pool, min(k, len(pool))))
korea_pair = [i for i in HX if HX[i][2] == 'corpus_korea_n' and HX[i][1] in PD and i in gt_ok]
write('speed_hwpx300', samp(korea_pair, 300, 'speed'), HX, '속도: 정책브리핑 HWPX 중 같은 id PDF 짝이 있는 것 무작위 300')
hwp_pair = sorted(i for i in HW if HW[i][2] == 'corpus_korea_n' and HW[i][1] in PD)
write('speed_hwp_all', hwp_pair, HW, '속도: 정책브리핑 HWP 중 PDF 짝이 있는 것 전부')
# 파싱 과제
write('p1_headings', sorted(i for i in gt_ok if F[i]['outline'] > 0 or F[i]['title_style'] > 0), HX,
      'P1: 개요 문단 또는 제목 문단 모양이 있는 HWPX 전부(정답 기준은 채점 대본에서 표·그림 제목 모양을 뺌)')
p2 = set(samp([i for i in gt_ok if F[i]['typed'] >= 3], 100, 'p2')) | {i for i in gt_ok if F[i]['auto_bullet'] + F[i]['auto_num'] > 0}
write('p2_bullets', sorted(p2), HX, 'P2: 쳐 넣은 글머리 3개 이상 무작위 100 + 자동 글머리·번호 문단이 있는 것 전부')
p3 = set(samp([i for i in gt_ok if F[i]['tables22'] > 0], 100, 'p3')) | set(samp([i for i in gt_ok if F[i]['nested'] > 0], 50, 'p3n'))
write('p3_tables', sorted(p3), HX, 'P3: 2x2 이상 표가 있는 것 무작위 100 + 표 안의 표가 있는 것 무작위 50')
p4 = {i for i in gt_ok if F[i]['footnotes'] + F[i]['endnotes'] + F[i]['headers'] + F[i]['footers'] > 0} | set(samp([i for i in gt_ok if F[i]['pagenum'] > 0], 50, 'p4'))
write('p4_notes', sorted(p4), HX, 'P4: 각주·미주·머리말·꼬리말 글이 있는 것 전부 + 쪽 번호 있는 것 무작위 50')
p5 = set(samp([i for i in gt_ok if F[i]['pics'] > 0], 50, 'p5')) | {i for i in gt_ok if F[i]['textboxes'] > 0 or F[i]['equations'] > 0}
write('p5_objects', sorted(p5), HX, 'P5: 그림 있는 것 무작위 50 + 글상자·수식이 있는 것 전부')
p6 = sorted(i for i in gt_ok if F[i]['textboxes'] > 0 or F[i]['multicol'] > 0)
write('p6_order', p6, HX, 'P6: 글상자(또는 다단)가 있는 것 전부 — 다단 문서는 자료에 0개')
allp = sorted(set().union(*[set(l.split('\t')[0] for l in open(f'{W}/lists/{n}.txt', encoding='utf-8') if not l.startswith('#')) for n in ['p1_headings', 'p2_bullets', 'p3_tables', 'p4_notes', 'p5_objects', 'p6_order']]))
sp = set(l.split('\t')[0] for l in open(f'{W}/lists/speed_hwpx300.txt', encoding='utf-8') if not l.startswith('#'))
write('parse_union_extra', [i for i in allp if i not in sp], HX, 'P1~P6 문서 가운데 속도 표본(speed_hwpx300)에 없는 것 — 정확도용 실행')
# P7 후보: PDF 무작위 차례(나중에 글층 확인 후 앞 50개)
cand = [i for i in PD if PD[i][1] in gt_ok]
r = random.Random(f'{SEED}-p7'); cand = sorted(cand); r.shuffle(cand)
write('p7_pdf_candidates', cand, PD, 'P7 후보: 같은 id HWPX 정답이 있는 PDF 를 무작위 차례로(앞에서부터 글층 있는 50개를 씀)')
