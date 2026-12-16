#!/usr/bin/env python3
"""겨루기 실행 대본 — 도구 하나로 문서 목록을 한 번에 하나씩(병렬 없이) 읽는다.

쓰임: python runner.py --tool onmunseo --list lists/x.txt --tag x [--timeout 60] [--no-warm]
- 목록 파일: 한 줄에 「id<TAB>절대경로」.
- 결과: raw/out/<tool>/<id>.txt (도구가 돌려준 글 그대로), raw/run_<tag>_<tool>.jsonl (문서마다 시간·메모리·실패).
- 데우기: 목록 첫 문서를 한 번 읽고 버린 뒤 처음부터 잰다.
- 메모리: 이 대본이 띄운 모든 자식 프로세스(도구 서버·CLI)의 RSS 합을 25ms 마다 재어 문서마다 가장 큰 값.
- 60초 넘으면 「시간 넘김」, 서버를 죽이고 다시 띄운다.
"""
import argparse, asyncio, json, os, sys, time, threading, tempfile, shutil
import psutil

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = W + '/tools'
NODE = shutil.which('node') or 'node'
PY = T + '/venv/bin/python'
TMP = W + '/tmp_run'
os.makedirs(TMP, exist_ok=True)

# 도구마다: kind(mcp/line/cli), 명령, 읽기 방법
TOOLS = {
    'onmunseo': dict(kind='mcp', cmd=[NODE, T + '/npm/node_modules/on-munseo-local/local/main.js'],
                     call=[('on_read', {'file_path': '{path}'})]),
    'kordoc': dict(kind='mcp', cmd=[NODE, T + '/npm/node_modules/.bin/kordoc-mcp'],
                   call=[('parse_document', {'file_path': '{path}'})]),
    'treesoop': dict(kind='mcp', cmd=[NODE, T + '/npm/node_modules/hwp-mcp/dist/server.js'],
                     call=[('convert_hwp_markdown', {'file_path': '{path}'})]),
    'airmang': dict(kind='mcp', cmd=[T + '/venv/bin/hwpx-mcp-server'],
                    call=[('document_to_markdown', {'filename': '{path}'})]),
    'flamingo': dict(kind='mcp', cmd=[NODE, T + '/npm/node_modules/hwpx-mcp-server/dist/index.js'],
                     call='open_export'),
    'dayoooun': dict(kind='mcp', cmd=[NODE, T + '/dayoooun_hwpx-mcp/mcp-server/dist/index.js'],
                     call='open_export'),
    'jkf87mcp': dict(kind='mcp', cmd=[T + '/venv_jkf87mcp/bin/hwp-mcp'],
                     call=[('hwp_read_file', {'path': '{path}'})]),
    'pyhwpx': dict(kind='line', cmd=[PY, W + '/scripts/worker_pyhwpx.py']),
    'clawhwp': dict(kind='cli', cmd=[NODE, T + '/DoHyun468_claw-hwp/plugins/claw-hwp/skills/hwp/scripts/extract_text.js',
                                     '--format', 'markdown', '{path}']),
    'jkf87': dict(kind='cli', cmd=[PY, T + '/jkf87_hwpx-skill/scripts/text_extract.py', '{path}', '--format', 'markdown']),
    'imsebeom': dict(kind='cli', cmd=[PY, T + '/imsebeom_hwpx-skills/hwpx/scripts/hwpx_edit.py', '{path}', '--list-text']),
}


class MemWatch:
    """자식 프로세스(도구 서버·CLI) RSS 합을 10ms 마다 재어 가장 큰 값을 기록.
    자식 목록은 0.2초마다 새로 찾고, 문서가 끝날 때마다 한 번 더 잰다(짧은 호출도 빠지지 않게)."""
    def __init__(self):
        self.me = psutil.Process(os.getpid())
        self.peak = 0
        self.all_peak = 0
        self.stop = False
        self.kids = []
        self.kids_t = 0
        threading.Thread(target=self.loop, daemon=True).start()

    def sample(self):
        now = time.time()
        if now - self.kids_t > 0.2:
            try:
                self.kids = self.me.children(recursive=True)
            except Exception:
                self.kids = []
            self.kids_t = now
        s = 0
        for c in self.kids:
            try:
                s += c.memory_info().rss
            except Exception:
                pass
        if s > self.peak:
            self.peak = s
        if s > self.all_peak:
            self.all_peak = s
        return s

    def loop(self):
        while not self.stop:
            self.sample()
            time.sleep(0.01)

    def reset(self):
        self.kids_t = 0
        self.peak = 0


def fill(obj, path, extra=None):
    if isinstance(obj, dict):
        return {k: fill(v, path, extra) for k, v in obj.items()}
    if isinstance(obj, str):
        s = obj.replace('{path}', path)
        if extra:
            for k, v in extra.items():
                s = s.replace('{' + k + '}', v)
        return s
    return obj


def result_text(res):
    parts = []
    for c in res.content or []:
        t = getattr(c, 'text', None)
        if t is not None:
            parts.append(t)
        else:
            parts.append('[non-text content: %s]' % getattr(c, 'type', '?'))
    if not parts and getattr(res, 'structuredContent', None):
        parts.append(json.dumps(res.structuredContent, ensure_ascii=False))
    return '\n'.join(parts)


class McpTool:
    def __init__(self, name, spec):
        self.name, self.spec = name, spec
        self.stack = None
        self.session = None

    async def start(self):
        from contextlib import AsyncExitStack
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        self.stack = AsyncExitStack()
        env = dict(os.environ)
        if os.environ.get('BENCH_DOCS'):  # 문서가 이 폴더 밖에 있을 때 — hwpx-mcp-server 는 허락한 폴더만 읽는다
            env['HWPX_AUTOMATION_WORKSPACE_ROOTS'] = json.dumps([W, os.path.abspath(os.environ['BENCH_DOCS'])])
        p = StdioServerParameters(command=self.spec['cmd'][0], args=self.spec['cmd'][1:], env=env, cwd=W)
        errlog = open(f'{W}/logs/stderr_{self.name}.log', 'a')
        r, w = await self.stack.enter_async_context(stdio_client(p, errlog=errlog))
        self.session = await self.stack.enter_async_context(ClientSession(r, w))
        await self.session.initialize()

    async def stop(self):
        try:
            await asyncio.wait_for(self.stack.aclose(), 10)
        except BaseException:
            pass
        # 남은 자식 정리
        for c in psutil.Process(os.getpid()).children(recursive=True):
            try:
                c.kill()
            except Exception:
                pass
        self.session = None

    async def call(self, name, args):
        res = await self.session.call_tool(name, args)
        txt = result_text(res)
        if res.isError:
            raise RuntimeError('도구 오류: ' + txt[:500])
        return txt

    async def read(self, path):
        c = self.spec['call']
        if c == 'open_export':
            # flamingo·dayoooun: 문서 열기 → HTML 내보내기 → 닫기 (도구가 마크다운을 내지 않아 가장 구조가 많은 HTML 을 씀)
            t = await self.call('open_document', {'file_path': path})
            try:
                doc_id = json.loads(t).get('doc_id') or json.loads(t).get('id')
            except Exception:
                import re
                m = re.search(r'"?doc_id"?\s*[:=]\s*"?([\w\-]+)', t)
                doc_id = m.group(1) if m else None
            if not doc_id:
                raise RuntimeError('열기 실패: ' + t[:300])
            out = f'{TMP}/{self.name}_{os.getpid()}.html'
            if os.path.exists(out):
                os.remove(out)
            t2 = await self.call('export_to_html', {'doc_id': doc_id, 'output_path': out})
            html = open(out, encoding='utf-8', errors='replace').read() if os.path.exists(out) else ''
            try:
                await self.call('close_document', {'doc_id': doc_id})
            except Exception:
                pass
            if not html:
                raise RuntimeError('HTML 없음: ' + t2[:300])
            return html
        outs = []
        for name, args in c:
            outs.append(await self.call(name, fill(args, path)))
        return '\n'.join(outs)


class LineTool:
    """줄 단위 일꾼(파이썬 라이브러리를 따로 띄운 프로세스) — 경로 한 줄 보내면 JSON 한 줄 받음."""
    def __init__(self, name, spec):
        self.name, self.spec = name, spec
        self.proc = None

    async def start(self):
        self.proc = await asyncio.create_subprocess_exec(
            *self.spec['cmd'], stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=open(f'{W}/logs/stderr_{self.name}.log', 'a'), limit=1 << 30)
        line = await self.proc.stdout.readline()  # 준비됨 신호
        if not line.startswith(b'READY'):
            raise RuntimeError('일꾼 시작 실패')

    async def stop(self):
        try:
            self.proc.kill()
            await self.proc.wait()
        except Exception:
            pass

    async def read(self, path):
        self.proc.stdin.write((path + '\n').encode())
        await self.proc.stdin.drain()
        line = await self.proc.stdout.readline()
        if not line:
            raise RuntimeError('일꾼 죽음')
        d = json.loads(line)
        if not d.get('ok'):
            raise RuntimeError(d.get('err', '?'))
        return d['text']


class CliTool:
    def __init__(self, name, spec):
        self.name, self.spec = name, spec
        self.proc = None

    async def start(self):
        pass

    async def stop(self):
        if self.proc and self.proc.returncode is None:
            try:
                self.proc.kill()
                await self.proc.wait()
            except Exception:
                pass

    async def read(self, path):
        cmd = [fill(a, path) for a in self.spec['cmd']]
        self.proc = await asyncio.create_subprocess_exec(
            *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, cwd=TMP, limit=1 << 30)
        out, err = await self.proc.communicate()
        if self.proc.returncode != 0:
            raise RuntimeError(f'종료코드 {self.proc.returncode}: ' + err.decode('utf-8', 'replace')[-500:])
        return out.decode('utf-8', 'replace')


def make(name):
    spec = TOOLS[name]
    return {'mcp': McpTool, 'line': LineTool, 'cli': CliTool}[spec['kind']](name, spec)


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tool', required=True)
    ap.add_argument('--list', required=True)
    ap.add_argument('--tag', required=True)
    ap.add_argument('--timeout', type=float, default=60)
    ap.add_argument('--no-warm', action='store_true')
    ap.add_argument('--skip-done', action='store_true', help='이미 결과 파일이 있는 문서는 건너뜀(정확도만 잴 때)')
    a = ap.parse_args()
    items = []
    for l in open(a.list, encoding='utf-8'):
        l = l.rstrip('\n')
        if l and not l.startswith('#'):
            i, p = l.split('\t')[:2]
            items.append((i, p))
    outdir = f'{W}/raw/out/{a.tool}'
    os.makedirs(outdir, exist_ok=True)
    logf = open(f'{W}/raw/run_{a.tag}_{a.tool}.jsonl', 'w', encoding='utf-8')
    mem = MemWatch()
    tool = make(a.tool)
    t0 = time.time()
    await tool.start()
    start_sec = time.time() - t0
    restarts = 0
    if not a.no_warm and items:
        try:
            await asyncio.wait_for(tool.read(items[0][1]), a.timeout)
        except BaseException as e:
            await tool.stop(); await tool.start(); restarts += 1
    load0 = os.getloadavg()
    for n, (i, p) in enumerate(items):
        if a.skip_done and os.path.exists(f'{outdir}/{i}.txt'):
            continue
        mem.reset()
        rec = {'tool': a.tool, 'id': i, 'fmt': p.rsplit('.', 1)[-1].lower()}
        t1 = time.perf_counter()
        try:
            txt = await asyncio.wait_for(tool.read(p), a.timeout)
            rec['sec'] = time.perf_counter() - t1
            rec['ok'] = True
            rec['chars'] = len(txt)
            with open(f'{outdir}/{i}.txt', 'w', encoding='utf-8') as f:
                f.write(txt)
        except asyncio.TimeoutError:
            rec['sec'] = time.perf_counter() - t1
            rec['ok'] = False; rec['timeout'] = True; rec['err'] = f'시간 넘김({a.timeout:.0f}초)'
        except BaseException as e:
            rec['sec'] = time.perf_counter() - t1
            rec['ok'] = False; rec['err'] = (type(e).__name__ + ': ' + str(e))[:600]
        mem.kids_t = 0; mem.sample()
        rec['rss_mb'] = round(mem.peak / 1048576, 1)
        if not rec['ok']:
            # 죽었거나 멈췄으면 다시 띄운다(다음 문서에 영향 없게)
            if rec.get('timeout') or 'Closed' in rec.get('err', '') or '죽음' in rec.get('err', '') or 'Connection' in rec.get('err', ''):
                await tool.stop()
                try:
                    await tool.start(); restarts += 1
                except BaseException as e:
                    rec['restart_err'] = str(e)[:200]
        logf.write(json.dumps(rec, ensure_ascii=False) + '\n'); logf.flush()
        if n % 25 == 0:
            print(a.tool, n, len(items), rec.get('ok'), round(rec['sec'], 2), flush=True)
    load1 = os.getloadavg()
    await tool.stop()
    mem.stop = True
    import resource
    ru = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss  # macOS: 바이트 — 끝난 자식 가운데 가장 큰 RSS
    summ = {'children_maxrss_mb': round(ru / 1048576, 1), 'tool': a.tool, 'tag': a.tag, 'n': len(items), 'start_sec': round(start_sec, 2), 'restarts': restarts,
            'peak_rss_mb_all': round(mem.all_peak / 1048576, 1), 'load_before': load0, 'load_after': load1,
            'wall_sec': round(time.time() - t0, 1), 'when': time.strftime('%F %T')}
    logf.write(json.dumps({'summary': summ}, ensure_ascii=False) + '\n')
    print(json.dumps(summ, ensure_ascii=False))


if __name__ == '__main__':
    asyncio.run(main())
