"""The browser version. Python runs in a web worker through Pyodide, simulations run in more workers."""
import asyncio, json, math, re
from .optimizer import UserError
from .roster import Roster
from .service import Service


PIECE = 30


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


class WebEngine:
    def __init__(self, batch, shatter):
        self.batch, self.shatter, self.cache, self.sims = batch, shatter, {}, 0

    async def run(self, cfgs, progress=None, stop=None):
        from pyodide.ffi import create_proxy
        new = list(dict.fromkeys(c for c in cfgs if c not in self.cache))
        # long simulations are cut into pieces so that every worker has something to do
        parts, owner = [], []
        for i, c in enumerate(new):
            it = int(re.search(r'iteration=(\d+)', c).group(1))
            n = math.ceil(it / PIECE) if it > PIECE else 1
            for _ in range(n):
                parts.append(re.sub(r'iteration=\d+', f'iteration={math.ceil(it / n)}', c, count=1))
                owner.append(i)
        tick = create_proxy(lambda d: progress(d, len(parts)) if progress else None)
        try:
            if new:
                self.sims += len(new)
                got = [[] for _ in new]
                for i, r in zip(owner, json.loads(await self.batch(json.dumps(parts), self.shatter, tick))):
                    got[i].append(r)
                for c, rs in zip(new, got):
                    bad = next((r for r in rs if r.get('err')), None)
                    if not bad:
                        self.cache[c] = average(rs)
                    elif bad['err'] != 'stopped':
                        self.cache[c] = bad
        finally:
            tick.destroy()
        if len(self.cache) > 50000:
            out = [self.cache.get(c) for c in cfgs]
            self.cache.clear()
        else:
            out = [self.cache.get(c) for c in cfgs]
        return [r or {'err': 'stopped', 'dps': 0, 'chars': []} for r in out]


class Web(Service):
    def __init__(self, batch):
        super().__init__()
        self.batch, self.engines, self.tasks = batch, {}, set()

    def engine(self, shatter):
        if shatter not in self.engines:
            self.engines[shatter] = WebEngine(self.batch, shatter)
        return self.engines[shatter]

    def call(self, path, body):
        """Same routes as the local server. Returns JSON text."""
        p = json.loads(body) if body else {}
        try:
            if path == 'state':
                r = self.state()
            elif path == 'import':
                self.roster = Roster(p)
                r = self.state()
            elif path == 'start':
                i = self.start(p['kind'], p)
                t = asyncio.ensure_future(self.work(i, p['kind'], p))
                self.tasks.add(t)
                t.add_done_callback(self.tasks.discard)
                r = {'id': i}
            elif path == 'job':
                r = self.job(p['id'])
            elif path == 'stop':
                self.stop()
                r = {}
            elif path == 'proven':
                r = self.proven()
            else:
                raise UserError('Not found')
            return json.dumps(r)
        except (UserError, ValueError, KeyError) as e:
            return json.dumps({'__error': str(e)})
