"""Opens the real page in Chrome or Edge without a window, uses it, and compares its simulator with the Windows one."""
import asyncio, functools, http.server, json, os, platform, shutil, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEAM = [dict(name='Test', gear='equipped', members=[dict(key='Mavuika', carry=True), dict(key='Citlali'), dict(key='Bennett'), dict(key='Xilonen')])]
notes, done = [], threading.Event()


def browser():
    places = [os.path.join(os.environ.get(v, ''), p) for p in (r'Google\Chrome\Application\chrome.exe', r'Microsoft\Edge\Application\msedge.exe')
              for v in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA') if os.environ.get(v)]
    return next((p for p in places if os.path.exists(p)), None) or next(filter(None, map(shutil.which, ('google-chrome', 'chromium', 'chrome'))), None)


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript', '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.json': 'application/json'}

    def log_message(self, *a):
        pass

    def send_error(self, code, *a, **k):
        notes.append(dict(bad=f'{self.path.split("?")[0]} could not be loaded ({code})'))
        super().send_error(code, *a, **k)

    def do_POST(self):
        x = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        self.send_response(204)
        self.end_headers()
        done.set() if x.get('end') else notes.append(x)


def on_windows():
    """The same team in the Windows simulator."""
    from gto import engine, service
    from gto.roster import Roster
    e = engine.Engine(max(1, (os.cpu_count() or 2) // 4))

    class Tool(service.Service):
        def engine(self, shatter):
            return e
    s = Tool()
    s.roster = Roster(json.load(open(os.path.join(HERE, 'accounts', 'newer.json'), encoding='utf-8')))
    p = dict(kind='compare', teams=json.loads(json.dumps(TEAM)), settings={})
    i = s.start('compare', p)
    try:
        asyncio.run(s.work(i, 'compare', p))
    finally:
        e.proc and e.proc.kill()
    j = s.job(i)
    return None if j['error'] else j['result']['teams'][0]['dps']


def main():
    exe = browser()
    if not exe:
        print('Skipped: neither Chrome nor Edge was found.')
        return 0
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    prof = tempfile.mkdtemp(prefix='gto-browser-')
    b = subprocess.Popen([exe, '--headless=new', '--user-data-dir=' + prof, '--no-first-run', '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
                          '--window-size=1400,1100', f'http://127.0.0.1:{srv.server_port}/tests/browser.html'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        if not done.wait(270):
            notes.append(dict(bad='the page gave no answer within 4.5 minutes'))
    finally:
        if platform.system() == 'Windows':
            subprocess.run(['taskkill', '/T', '/F', '/PID', str(b.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            b.kill()
        b.wait()
        srv.shutdown()
        time.sleep(1)
        shutil.rmtree(prof, ignore_errors=True)
    dps = next((n['dps'] for n in notes if 'dps' in n), None)
    if dps and platform.system() == 'Windows':
        win = on_windows()
        near = win and abs(dps / win - 1) < .04
        notes.append({'ok' if near else 'bad': f'the page gives {dps:,.0f} DPS and the Windows simulator {win or 0:,.0f}' + ('' if near else ': one of them was probably not rebuilt')})
    elif not dps and not any('bad' in n for n in notes):
        notes.append(dict(bad='no DPS from the page'))
    for n in notes:
        if 'ok' in n or 'bad' in n:
            print(('ok    ' if 'ok' in n else 'WRONG ') + n.get('ok', n.get('bad')))
    return int(any('bad' in n for n in notes))


if __name__ == '__main__':
    sys.exit(main())
