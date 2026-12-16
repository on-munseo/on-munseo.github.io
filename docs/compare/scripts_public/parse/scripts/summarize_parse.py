#!/usr/bin/env python3
"""raw/score_P*.jsonl → 도구별 합계 표(raw/summary_parse.json, 화면 출력)."""
import json, os, collections, sys
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORDER = ['onmunseo', 'kordoc', 'treesoop', 'airmang', 'flamingo', 'dayoooun', 'pyhwpx', 'clawhwp', 'jkf87', 'imsebeom']


def load(P):
    rows = collections.defaultdict(list)
    p = f'{W}/raw/score_{P}.jsonl'
    if not os.path.exists(p):
        return rows
    for l in open(p, encoding='utf-8'):
        d = json.loads(l); rows[d['tool']].append(d)
    return rows


def pct(a, b):
    return None if not b else round(100 * a / b, 1)


def S(rows, k):
    return sum(r.get(k, 0) for r in rows)


def main():
    out = {}
    R = {P: load(P) for P in ['P1', 'P2', 'P3', 'P4', 'P5', 'P6']}
    for t in ORDER:
        o = {}
        r = R['P1'].get(t, [])
        if r:
            o['P1'] = {'docs': len(r), 'fail': sum(1 for x in r if not x['ok']), 'gt_heads': S(r, 'n_gt'),
                       '제목_재현율': pct(S(r, 'found'), S(r, 'n_gt')), '단계_맞음': pct(S(r, 'pairs_ok'), S(r, 'pairs')), 'pairs': S(r, 'pairs'),
                       '개요_n': S(r, 'n_ol'), '개요_제목으로': pct(S(r, 'found_ol'), S(r, 'n_ol')), '개요_단계맞음': pct(S(r, 'pairs_ok_ol'), S(r, 'pairs_ol')), '개요_pairs': S(r, 'pairs_ol'),
                       '제목모양_n': S(r, 'n_ts'), '제목모양_제목으로': pct(S(r, 'found_ts'), S(r, 'n_ts')),
                       '도구_제목줄': S(r, 'tool_heads'), '제목줄_정밀도': pct(S(r, 'tool_heads_match'), S(r, 'tool_heads'))}
        r = R['P2'].get(t, [])
        if r:
            o['P2'] = {'docs': len(r), 'fail': sum(1 for x in r if not x['ok']), 'typed': S(r, 'n_typed'), 'auto': S(r, 'n_auto'),
                       '쳐넣은_나옴': pct(S(r, 'found_typed'), S(r, 'n_typed')), '쳐넣은_표지': pct(S(r, 'marker_typed'), S(r, 'n_typed')),
                       '자동_나옴': pct(S(r, 'found_auto'), S(r, 'n_auto')), '자동_표지_정확': pct(S(r, 'marker_auto'), S(r, 'n_auto')),
                       '자동_표지_무엇이든': pct(S(r, 'marker_auto_any'), S(r, 'n_auto')),
                       '차례_맞음': pct(S(r, 'order_lis'), S(r, 'order_n'))}
        r = R['P3'].get(t, [])
        if r:
            o['P3'] = {'docs': len(r), 'fail': sum(1 for x in r if not x['ok']), 'tables': S(r, 'n_tables'),
                       '표로_냄': pct(S(r, 'found'), S(r, 'n_tables')), '표수_같음_문서': pct(S(r, 'count_equal'), len(r)),
                       '행열_맞음': pct(S(r, 'shape_ok'), S(r, 'n_tables')),
                       '칸위치_글_맞음': pct(S(r, 'cells_ok'), S(r, 'cells')), 'cells': S(r, 'cells'),
                       '칸위치_밀림허용': pct(S(r, 'cells_shift_ok'), S(r, 'cells')), '칸글_위치무관': pct(S(r, 'cells_any_ok'), S(r, 'cells')),
                       '합친칸_맞음': pct(S(r, 'merged_ok'), S(r, 'merged')), 'merged': S(r, 'merged'),
                       '빈칸_자리_맞음': pct(S(r, 'empty_ok'), S(r, 'empty')), 'empty': S(r, 'empty'),
                       '머리칸_th': pct(S(r, 'header_ok'), S(r, 'header')), 'header': S(r, 'header'),
                       '자료표_n': S(r, 'd_n_tables'), '자료표_표로_냄': pct(S(r, 'd_found'), S(r, 'd_n_tables')), '자료표_행열_맞음': pct(S(r, 'd_shape_ok'), S(r, 'd_n_tables')),
                       '자료표_칸위치': pct(S(r, 'd_cells_ok'), S(r, 'd_cells')), '자료표_칸위치_밀림허용': pct(S(r, 'd_cells_shift_ok'), S(r, 'd_cells')),
                       '자료표_칸글_위치무관': pct(S(r, 'd_cells_any_ok'), S(r, 'd_cells')), '자료표_합친칸': pct(S(r, 'd_merged_ok'), S(r, 'd_merged')), 'd_merged': S(r, 'd_merged'),
                       '자료표_빈칸자리': pct(S(r, 'd_empty_ok'), S(r, 'd_empty')), '자료표_머리칸_th': pct(S(r, 'd_header_ok'), S(r, 'd_header')),
                       '표안의표_표로': pct(S(r, 'nested_found'), S(r, 'nested_n')), '표안의표_칸안에': pct(S(r, 'nested_inplace'), S(r, 'nested_n')),
                       'nested': S(r, 'nested_n')}
        r = R['P4'].get(t, [])
        if r:
            n = S(r, 'notes')
            o['P4'] = {'docs': len(r), 'fail': sum(1 for x in r if not x['ok']), 'notes': n,
                       '주석_따로': pct(S(r, 'note_separate'), n), '주석_문단끝': pct(S(r, 'note_same_para'), n),
                       '주석_문장가운데_섞임': pct(S(r, 'note_inline_mixed'), n), '주석_빠짐': pct(S(r, 'note_missing'), n),
                       'hf': S(r, 'hf'), '머리꼬리_따로': pct(S(r, 'hf_separate'), S(r, 'hf')), '머리꼬리_섞임': pct(S(r, 'hf_mixed'), S(r, 'hf')),
                       '머리꼬리_빠짐': pct(S(r, 'hf_missing'), S(r, 'hf')),
                       '쪽번호_문서': S(r, 'pagenum_docs'), '쪽번호_새어나옴': pct(S(r, 'pagenum_leak_docs'), S(r, 'pagenum_docs'))}
        r = R['P5'].get(t, [])
        if r:
            o['P5'] = {'docs': len(r), 'fail': sum(1 for x in r if not x['ok']),
                       '그림자리_문서': pct(S(r, 'pic_docs_marked'), S(r, 'pic_docs')), 'pic_docs': S(r, 'pic_docs'),
                       '그림자리_수': pct(S(r, 'pics_marked'), S(r, 'pics_gt')), 'pics': S(r, 'pics_gt'),
                       '글상자_문단': pct(S(r, 'tb_found'), S(r, 'tb_paras')), 'tb_paras': S(r, 'tb_paras'),
                       '글상자_글자': pct(S(r, 'tb_chars_found'), S(r, 'tb_chars')),
                       '수식': pct(S(r, 'eq_found'), S(r, 'eq')), 'eq': S(r, 'eq')}
        r = R['P6'].get(t, [])
        if r:
            o['P6'] = {'docs': len(r), 'fail': sum(1 for x in r if not x['ok']), 'pieces': S(r, 'pieces'),
                       '나옴': pct(S(r, 'found'), S(r, 'pieces')), '차례_맞음_전체대비': pct(S(r, 'lis'), S(r, 'pieces')),
                       '차례_맞음_나온것중': pct(S(r, 'lis'), S(r, 'found')),
                       '글상자조각': S(r, 'tb_pieces'), '글상자_나옴': pct(S(r, 'tb_found'), S(r, 'tb_pieces')), '글상자_차례맞음': pct(S(r, 'tb_inorder'), S(r, 'tb_pieces'))}
        if o:
            out[t] = o
    json.dump(out, open(f'{W}/raw/summary_parse.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    for P in ['P1', 'P2', 'P3', 'P4', 'P5', 'P6']:
        print('=====', P)
        for t in ORDER:
            if t in out and P in out[t]:
                print(f'{t:10s}', json.dumps(out[t][P], ensure_ascii=False))


if __name__ == '__main__':
    main()
