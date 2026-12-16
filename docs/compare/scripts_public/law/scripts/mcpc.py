"""작은 MCP(Streamable HTTP) 클라이언트 — 표준 라이브러리만. 모든 HTTP 요청을 raw/http_log.jsonl 에 남김."""
import json, time, urllib.request, sys, os, threading
LOG = os.path.join(os.path.dirname(__file__), '..', 'raw', 'http_log.jsonl')
_lock = threading.Lock()
class MCP:
    def __init__(self, url, name, timeout=60):
        self.url, self.name, self.timeout = url, name, timeout
        self.sid = None; self.id = 0
    def _post(self, body, kind):
        data = json.dumps(body).encode()
        h = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream',
             'User-Agent': 'mcp-bench-client/0.1'}
        if self.sid: h['Mcp-Session-Id'] = self.sid
        h['MCP-Protocol-Version'] = '2025-03-26'
        req = urllib.request.Request(self.url, data=data, headers=h, method='POST')
        t0 = time.time(); err = None; txt = ''; status = None
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                status = r.status
                sid = r.headers.get('Mcp-Session-Id')
                if sid: self.sid = sid
                txt = r.read().decode('utf-8', 'replace')
        except Exception as e:
            err = repr(e)[:300]
            try: txt = e.read().decode('utf-8','replace')[:2000]
            except Exception: pass
        dt = time.time() - t0
        with _lock, open(LOG, 'a') as f:
            f.write(json.dumps({'tool': self.name, 'kind': kind, 'ts': time.strftime('%H:%M:%S'), 'sec': round(dt,3), 'status': status, 'err': err}, ensure_ascii=False) + '\n')
        return txt, dt, err
    @staticmethod
    def _parse(txt):
        txt = txt.strip()
        if not txt: return None
        if txt.startswith('{'): return json.loads(txt)
        out = None
        for line in txt.splitlines():
            if line.startswith('data:'):
                try:
                    j = json.loads(line[5:].strip())
                    if 'result' in j or 'error' in j: out = j
                except Exception: pass
        return out
    def rpc(self, method, params=None, kind=None):
        self.id += 1
        body = {'jsonrpc': '2.0', 'id': self.id, 'method': method}
        if params is not None: body['params'] = params
        txt, dt, err = self._post(body, kind or method)
        return self._parse(txt) if not err else {'error': {'message': err, 'body': txt}}, dt
    def init(self):
        r, dt = self.rpc('initialize', {'protocolVersion': '2025-03-26', 'capabilities': {}, 'clientInfo': {'name': 'bench', 'version': '0.1'}})
        self._post({'jsonrpc': '2.0', 'method': 'notifications/initialized'}, 'notif')
        return r
    def tools(self):
        return self.rpc('tools/list')[0]
    def call(self, tool, args):
        r, dt = self.rpc('tools/call', {'name': tool, 'arguments': args}, kind='call:' + tool)
        text = ''
        if r and 'result' in r:
            for c in r['result'].get('content', []):
                if c.get('type') == 'text': text += c['text']
            iserr = r['result'].get('isError', False)
        else:
            iserr = True; text = json.dumps(r, ensure_ascii=False)[:2000] if r else 'EMPTY'
        return {'text': text, 'sec': round(dt, 3), 'isError': iserr}
