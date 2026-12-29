"""Talks to the bundled gcsim-based simulator. One process stays open and runs jobs in parallel."""
import itertools, json, os, platform, subprocess, sys, threading
from concurrent.futures import Future

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def average(rs):
    if len(rs) == 1:
        return rs[0]
    n, out = len(rs), dict(rs[0])
    mean = lambda f: sum(f(r) for r in rs) / n
    out['dps'], out['sd'] = mean(lambda r: r['dps']), mean(lambda r: r['sd'])
    out['chars'] = [dict(c, dps=mean(lambda r: r['chars'][i]['dps']),
                         abils={k: mean(lambda r: r['chars'][i]['abils'].get(k, 0)) for k in {k for r in rs for k in r['chars'][i]['abils']}})
                    for i, c in enumerate(out['chars'])]
    return out


class EngineError(Exception):
    pass


class Engine:
    def __init__(self, workers=None, shatter=False):
        exe = 'teamengine.exe' if platform.system() == 'Windows' else 'teamengine-linux'
        self.path = os.path.join(HERE, 'engine', exe)
        if not os.path.exists(self.path):
            raise EngineError(f'Simulator not found: {self.path}')
        self.args = [self.path] + (['-workers', str(workers)] if workers else []) + (['-shatter'] if shatter else [])
        self.proc, self.pending, self.ids = None, {}, itertools.count(1)
        self.lock = threading.Lock()
        self.writing = threading.Lock()   # separate, so results can still be read while a job is being sent
        self.cache = {}
        self.sims = 0

    def _start(self):
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        self.proc = subprocess.Popen(self.args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                     text=True, encoding='utf-8', bufsize=1, creationflags=flags)
        threading.Thread(target=self._read, args=(self.proc,), daemon=True).start()

    def _read(self, proc):
        for line in proc.stdout:
            r = json.loads(line)
            with self.lock:
                f = self.pending.pop(r['id'], None)
            if f:
                f.set_result(r)
        with self.lock:
            left, self.pending = self.pending, {}
        for f in left.values():
            f.set_result({'err': 'The simulator stopped unexpectedly.', 'dps': 0, 'chars': []})

    def submit(self, cfg):
        if cfg in self.cache:
            f = Future()
            f.set_result(self.cache[cfg])
            return f
        f = Future()
        with self.lock:
            if self.proc is None or self.proc.poll() is not None:
                self._start()
            i = str(next(self.ids))
            self.pending[i] = f
            self.sims += 1
            proc = self.proc
        try:
            with self.writing:
                proc.stdin.write(json.dumps({'id': i, 'cfg': cfg}) + '\n')
                proc.stdin.flush()
        except OSError:
            with self.lock:
                lost = self.pending.pop(i, None)
            if lost:
                f.set_result({'err': 'The simulator could not start.', 'dps': 0, 'chars': []})
        f.add_done_callback(lambda x: self._remember(cfg, x.result()))
        return f

    def _remember(self, cfg, r):
        if len(self.cache) > 50000:
            self.cache.clear()
        if not r.get('err'):
            self.cache[cfg] = r

    def run(self, cfgs, progress=None, stop=None):
        """Run many configs, keeping order. progress(done, total) is called along the way."""
        fs, n = [], len(cfgs)
        for i, c in enumerate(cfgs):
            if stop and stop():
                break
            fs.append(self.submit(c))
            if len(fs) > 400:          # keep the queue short so Stop reacts quickly
                fs[i - 400].result()
                if progress and i % 50 == 0:
                    progress(i - 400, n)
        out = []
        for i, f in enumerate(fs):
            out.append(f.result())
            if progress and i % 25 == 0:
                progress(i, n)
        return out + [{'err': 'stopped', 'dps': 0, 'chars': []}] * (n - len(out))
