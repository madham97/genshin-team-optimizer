"""Genshin Team Optimizer. Run:  python app.py   (it opens in your browser)"""
import argparse, asyncio, glob, json, os, shutil, sys, threading, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

if sys.version_info < (3, 8):
    sys.exit('Please install Python 3.8 or newer from python.org.')

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gto.engine import Engine, EngineError
from gto.optimizer import UserError
from gto.roster import Roster
from gto.service import ROSTER, Service, read, write

TYPES = {'.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css'}


class App(Service):
    def __init__(self, workers):
        super().__init__()
        self.workers, self.engines, self.lock = workers, {}, threading.Lock()
        if os.path.exists(ROSTER):
            try:
                self.roster = Roster(read(ROSTER))
            except Exception as e:
                print('Could not read data/roster.json:', e)
        if not self.roster:       # an export dropped into the project folder works too
            for f in sorted(glob.glob(os.path.join(HERE, '*.json')), key=os.path.getmtime, reverse=True):
                try:
                    self.load(read(f))
                    print('Loaded your roster from', os.path.basename(f))
                    break
                except Exception:
                    pass

    def load(self, good):
        r = Roster(good)
        if os.path.exists(ROSTER):
            shutil.copyfile(ROSTER, ROSTER.replace('.json', '.previous.json'))
        write(ROSTER, good)
        self.roster = r

    def engine(self, shatter):
        with self.lock:
            if shatter not in self.engines:
                self.engines[shatter] = Engine(self.workers, shatter)
            return self.engines[shatter]

    def start(self, kind, p):
        i = super().start(kind, p)
        threading.Thread(target=lambda: asyncio.run(self.work(i, kind, p)), daemon=True).start()
        return i


class Handler(BaseHTTPRequestHandler):
    app = None

    def log_message(self, *a):
        pass

    def local(self):      # only this computer's own page may talk to the app
        return self.headers.get('Host', '').rsplit(':', 1)[0] in ('127.0.0.1', 'localhost')

    def send(self, data, code=200, kind='application/json'):
        b = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(code)
        self.send_header('Content-Type', kind + '; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if not self.local():
            return self.send({'error': 'Not allowed'}, 403)
        u = urlparse(self.path)
        if u.path == '/api/state':
            return self.send(self.app.state())
        if u.path == '/api/job':
            return self.send(self.app.job(parse_qs(u.query).get('id', [''])[0]))
        if u.path == '/api/proven' and self.app.roster:
            return self.send(self.app.proven())
        name = 'index.html' if u.path == '/' else os.path.basename(u.path)
        f = os.path.join(HERE, 'web', name)
        ext = os.path.splitext(name)[1]
        if ext in TYPES and os.path.isfile(f):
            with open(f, 'rb') as h:
                return self.send(h.read(), kind=TYPES[ext])
        self.send({'error': 'Not found'}, 404)

    def do_POST(self):
        if not self.local() or 'application/json' not in self.headers.get('Content-Type', ''):
            return self.send({'error': 'Not allowed'}, 403)
        try:
            p = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or '{}')
            if self.path == '/api/import':
                self.app.load(p)
                return self.send(self.app.state())
            if self.path == '/api/start':
                return self.send({'id': self.app.start(p['kind'], p)})
            if self.path == '/api/stop':
                self.app.stop()
                return self.send({})
            self.send({'error': 'Not found'}, 404)
        except (UserError, EngineError, ValueError, KeyError) as e:
            self.send({'error': str(e)}, 400)


def main():
    a = argparse.ArgumentParser(description='Genshin Team Optimizer')
    a.add_argument('--port', type=int, default=8765)
    a.add_argument('--workers', type=int, help='simulations to run at once (default: all cores but two)')
    a.add_argument('--no-browser', action='store_true')
    a = a.parse_args()
    Handler.app = App(a.workers)
    srv = None
    for port in range(a.port, a.port + 20):
        try:
            srv = ThreadingHTTPServer(('127.0.0.1', port), Handler)
            break
        except OSError:
            continue
    if not srv:
        sys.exit('No free port found.')
    url = f'http://127.0.0.1:{port}/'
    print(f'Genshin Team Optimizer is running at {url}\nKeep this window open. Press Ctrl+C or close it to stop.')
    if not a.no_browser:
        threading.Timer(.6, webbrowser.open, [url]).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
