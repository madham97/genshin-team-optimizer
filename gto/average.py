"""Combines several simulations of the same team."""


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
