#!/usr/bin/env python3
"""공개 목록 + 받아 둔 문서 폴더 → 측정 대본이 읽는 목록(scripts 용 lists/*.jsonl, parse 용 parse/lists/*.txt).

쓰는 법: python3 make_local_lists.py --lists ../lists_public --docs <문서 폴더>
없는 문서는 빼고 몇 개인지 알린다(빠진 만큼 숫자가 달라질 수 있다).
"""
import argparse, glob, json, os
H = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('--lists', required=True); ap.add_argument('--docs', required=True); a = ap.parse_args()
D = {os.path.basename(p).rsplit('.', 1)[0]: os.path.abspath(p) for p in glob.glob(os.path.join(a.docs, '*.*')) if not p.endswith('.jsonl')}
def ids(n): return [json.loads(l)['id'] for l in open(os.path.join(a.lists, n + '.jsonl'), encoding='utf-8') if l.strip()]
def say(n, ok, al): print(f'{n}: {ok}/{al}' + ('' if ok == al else f'  (빠진 문서 {al - ok}개)'))
pair = lambda i: i[:-1] + ('p' if i.endswith('h') else 'h')   # 짝: 끝 글자 h(한글 문서) ↔ p(PDF)
for d in ('lists', 'raw', 'out', 'gt', 'logs', 'work', 't7/files', 't7/gt', 'parse/lists', 'parse/raw/out', 'parse/raw/gt', 'parse/logs', 'law/raw'): os.makedirs(os.path.join(H, d), exist_ok=True)
for n in ('t1_hwpx', 't2_hwp'):
    I = ids(n); ok = [i for i in I if i in D and pair(i) in D]
    with open(f'{H}/lists/{n}.jsonl', 'w', encoding='utf-8') as f:
        for i in ok: f.write(json.dumps({'id': i, 'file': D[i], 'pdf': D[pair(i)]}, ensure_ascii=False) + '\n')
    say(n, len(ok), len(I))
P = {}
for n in ('p1_headings', 'p2_bullets', 'p3_tables', 'p4_notes', 'p5_objects', 'p6_order', 'p7_pdf50', 'p7_hwpx50', 'p8_office', 'speed_hwpx300', 'speed_hwp_all'):
    I = ids(n); P[n] = [i for i in I if i in D]; say(n, len(P[n]), len(I))
P['parse_all'] = sorted(set().union(*[P[n] for n in P if n[:2] in ('p1', 'p2', 'p3', 'p4', 'p5', 'p6')]))
P['gt_all'] = sorted(set(P['parse_all']) | set(P['p7_hwpx50']))   # XML 정답을 만들 HWPX
for n, I in P.items():
    with open(f'{H}/parse/lists/{n}.txt', 'w', encoding='utf-8') as f:
        f.write(f'# {n} {len(I)}개\n' + ''.join(f'{i}\t{D[i]}\n' for i in I))
with open(f'{H}/parse/lists/all_pdf.txt', 'w', encoding='utf-8') as f:
    f.write('# id\t경로\t짝id\t자료\n' + ''.join(f'{i}\t{D[i]}\t{pair(i)}\t-\n' for i in P['p7_pdf50']))
# T6 서식 10개(재배포 불가 문서를 받은 경우에만): make_t6_tasks.py 가 읽는 작은 manifest
I = ids('t6_forms'); ok = [i for i in I if i in D]; T = f'{H}/lists/t6_src'; os.makedirs(T, exist_ok=True)
with open(f'{T}/manifest.jsonl', 'w', encoding='utf-8') as f:
    for i in ok:   # 이름은 서식마다 달라야 같은 판으로 걸러지지 않는다(숫자는 지워지므로 글자로 바꿈)
        f.write(json.dumps({'id': i, 'fmt': 'hwpx', 'name': '서식-' + i.translate({48 + n: chr(97 + n) for n in range(10)}), 'file': os.path.relpath(D[i], T)}, ensure_ascii=False) + '\n')
say('t6_forms', len(ok), len(I))
