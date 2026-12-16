#!/usr/bin/env python3
"""On 문서가 진 곳(다른 도구는 맞혔는데 On 문서는 틀린 곳)을 문서 id·짧은 예시와 함께 뽑는다 → raw/on_losses.json.
복잡 문서 묶음(CX-…, 재배포 안 함)은 글 예시 없이 id·구조만 적는다."""
import json, os, sys, collections, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_out import load, norm
from score_parse import gt_headings, gt_eval_tables, is_data_table, match_tables, NormIndex

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ids = lambda n: [l.split('\t')[0] for l in open(f'{W}/lists/{n}.txt', encoding='utf-8') if not l.startswith('#') and l.strip()]
def gt(i): return json.load(open(f'{W}/raw/gt/{i}.json', encoding='utf-8'))
def snip(i, t, n=40):
    if i.startswith('CX-'): return '(복잡 문서 — 글 예시 생략)'
    t = re.sub(r'\s+', ' ', t or '').strip()
    return t[:n] + ('…' if len(t) > n else '')

L = collections.defaultdict(list)
# 0) 실패
for tag in ('parse', 'pdf'):
    for l in open(f'{W}/raw/run_{tag}_onmunseo.jsonl', encoding='utf-8'):
        d = json.loads(l)
        if 'id' in d and not d['ok']:
            L['실패'].append({'id': d['id'], '까닭': d['err'][:160]})
# 1) P1
for i in ids('p1_headings'):
    g = gt(i); o = load('onmunseo', i)
    if o is None: continue
    H = gt_headings(g)
    oh = [norm(t) for lv, t in o.heads]
    for h in H:
        if h['src'] == '개요' and norm(h['text']) not in oh:
            k = load('kordoc', i); t = load('treesoop', i)
            others = [n for n, x in (('kordoc', k), ('treesoop', t)) if x and norm(h['text']) in [norm(y) for _, y in x.heads]]
            L['P1_개요문단_제목아님'].append({'id': i, '개요단계': h['level'], '글': snip(i, h['text']), '제목으로_낸_도구': others})
    gtn = {norm(h['text']) for h in H}
    sty = {norm(p['text']): (p['style'], p['head']) for p in g['paras'] if p['text'].strip()}
    for lv, t in o.heads:
        n = norm(t)
        if n and n not in gtn and len(n) > 40:
            st = sty.get(n)
            L['P1_긴_본문문단을_제목으로'].append({'id': i, '단계': lv, '글': snip(i, t, 50), '원문_문단모양': st[0] if st else '?', '개요여부': st[1] if st else '?'})
# 2) P3
for i in ids('p3_tables'):
    g = gt(i); o = load('onmunseo', i); a = load('airmang', i)
    if o is None: continue
    keep = gt_eval_tables(g); T = g['tables']
    m = match_tables([(k, T[k]) for k in keep], o.tables)
    for k in keep:
        t = T[k]
        if not is_data_table(t): continue
        ne = [c for c in t['cells'] if norm(c['own'])]
        if k not in m:
            L['P3_자료표를_표로_안냄'].append({'id': i, '표차례': k, '줄x칸': f"{t['rows']}x{t['cols']}", '첫칸': snip(i, ne[0]['own'] if ne else '', 20)})
            continue
        ot = o.tables[m[k]]; at = {(c['r'], c['c']): c for c in ot['cells']}
        def okn(dr, dc): return sum(1 for c in ne if (c['r'] + dr, c['c'] + dc) in at and norm(at[(c['r'] + dr, c['c'] + dc)]['own']) == norm(c['own']))
        if okn(0, 0) >= 0.9 * len(ne):
            # 자리 맞음 — 머리 칸·합친 칸만 확인
            for c in t['cells']:
                if c['header']:
                    oc = at.get((c['r'], c['c']))
                    if oc is not None and not oc.get('th'):
                        L['P3_머리칸을_th로_안냄'].append({'id': i, '표차례': k, '칸': (c['r'], c['c']), '글': snip(i, c['own'], 20)}); break
            continue
        best = max((okn(dr, dc), dr, dc) for dr in range(-3, 4) for dc in range(-2, 3))
        r0 = [c for c in t['cells'] if c['r'] == 0]
        if best[0] >= 0.9 * len(ne):
            full = len(r0) == 1 and r0[0]['cs'] == t['cols']
            L['P3_첫줄을_표밖으로(칸밀림)' if full else 'P3_줄칸밀림_그밖'].append({'id': i, '표차례': k, '원문': f"{t['rows']}x{t['cols']}", 'On': f"{ot['rows']}x{ot['cols']}", '밀림': (best[1], best[2]), '뺀_첫줄': snip(i, r0[0]['own'] if r0 else '', 25)})
        else:
            L['P3_표를_나눔·일부만'].append({'id': i, '표차례': k, '원문': f"{t['rows']}x{t['cols']}", 'On_맞은표': f"{ot['rows']}x{ot['cols']}", '맞은_칸_비율': round(best[0] / max(1, len(ne)), 2)})
    # 표 안의 표
    nested = [k for k, t in enumerate(T) if t['depth'] > 0 and t['ctx'] not in ('hf', 'note') and any(norm(c['own']) for c in t['cells'])]
    if nested:
        mn = match_tables([(k, T[k]) for k in nested], o.tables)
        ma = match_tables([(k, T[k]) for k in nested], a.tables) if a else {}
        for k in nested:
            on_in = k in mn and o.tables[mn[k]]['parent'] is not None
            a_in = k in ma and a.tables[ma[k]]['parent'] is not None
            if a_in and not on_in:
                L['P3_표안의표_칸안에_안둠'].append({'id': i, '표차례': k, '바깥표': T[k]['parent'][0], 'On': '표로 냈으나 바깥 칸 밖' if k in mn else '표로 안 냄'})
# 3) P4·P5·P6 — 점수 파일에서 On 만 낮은 문서
def rows(P):
    d = collections.defaultdict(dict)
    for l in open(f'{W}/raw/score_{P}.jsonl', encoding='utf-8'):
        r = json.loads(l); d[r['id']][r['tool']] = r
    return d
R4 = rows('P4')
for i, d in R4.items():
    on = d.get('onmunseo', {})
    if on.get('note_inline_mixed'):
        g = gt(i)
        for n in g['notes']:
            L['P4_주석이_문장가운데'].append({'id': i, '앞글': snip(i, n['before'][-15:], 15), '주석': snip(i, n['text'], 25), '뒷글': snip(i, n['after'][:15], 15)})
            break
R5 = rows('P5')
for i, d in R5.items():
    on = d.get('onmunseo', {})
    if on.get('tb_paras') and on.get('tb_found', 0) < on['tb_paras'] and d.get('kordoc', {}).get('tb_found', 0) > on.get('tb_found', 0):
        L['P5_글상자글_빠짐'].append({'id': i, '글상자문단': on['tb_paras'], 'On_나옴': on.get('tb_found', 0), 'kordoc_나옴': d['kordoc'].get('tb_found', 0)})
    if on.get('pic_docs') and not on.get('pic_docs_marked'):
        L['P5_그림자리_없음'].append({'id': i, '그림수': on.get('pics_gt'), '실패': not on.get('ok')})
R6 = rows('P6')
for i, d in R6.items():
    on = d.get('onmunseo', {}); best = max((v.get('tb_inorder', 0), t) for t, v in d.items())
    if on.get('tb_pieces') and on.get('tb_inorder', 0) < best[0]:
        L['P6_글상자_차례다름'].append({'id': i, '글상자조각': on['tb_pieces'], 'On_차례맞음': on.get('tb_inorder', 0), '가장잘한도구': best[1], '그도구_차례맞음': best[0]})
out = {k: {'수': len(v), '예시': v[:15]} for k, v in L.items()}
json.dump(out, open(f'{W}/raw/on_losses.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k, v in out.items():
    print(k, v['수'])
