# T4 에서 만든 파일 목록 → lists/t4_outputs.jsonl (세 리더로 다시 읽을 것)
import glob, json, os
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
with open('lists/t4_outputs.jsonl', 'w') as f:
    for p in sorted(glob.glob('t4/out/*/m*.hwpx')):
        t, n = p.split('/')[-2:]; f.write(json.dumps({'id': f'{t}__{n[:-5]}', 'file': os.path.abspath(p)}, ensure_ascii=False) + '\n')
