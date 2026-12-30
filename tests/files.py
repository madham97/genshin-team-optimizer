"""Missing files, mismatched data and private data, checked on the copy that Git would publish."""
import ast, glob, json, os, re, subprocess, sys

bad = []
read = lambda f: open(f, encoding='utf-8').read()

# 1. The page loads its Python and data by name, so the list has to be complete
js = read('web/pyworker.js')
m = re.search(r"const SRC=\[([^\]]*)\]\.map\(f=>'gto/'\+f\+'\.py'\)\.concat\(\[([^\]]*)\]\.map\(f=>'data/'\+f\+'\.json'\)\)", js)
if not m:
    bad.append('web/pyworker.js: the SRC list has another form now, so update tests/files.py')
else:
    names = [set(re.findall(r"'(\w+)'", x)) for x in m.groups()]
    for f in [f'gto/{x}.py' for x in names[0]] + [f'data/{x}.json' for x in names[1]]:
        if not os.path.exists(f):
            bad.append(f'web/pyworker.js loads {f}, which does not exist')
    for f in glob.glob('gto/*.py'):
        n = os.path.basename(f)[:-3]
        if n not in names[0] | {'engine'}:            # engine.py starts the Windows program; the page has its own
            bad.append(f'{f} is missing from SRC in web/pyworker.js, so the page would crash')
        for d in re.findall(r"'data', '(\w+)\.json'", read(f)):
            if d not in names[1] | {'roster', 'my_profiles'}:
                bad.append(f'{f} reads data/{d}.json, which is missing from SRC in web/pyworker.js')

# 2. Files that pages point to
for page in ('index.html', 'web/index.html'):
    for x in re.findall(r'(?:src|href)="([^"#?:]+)"', read(page)):
        if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(page), x))):
            bad.append(f'{page} points to {x}, which does not exist')
for f in ('web/simworker.js', 'web/backend.js', 'web/example.json', 'engine/web/sim.wasm.gz', 'engine/web/wasm_exec.js', 'engine/teamengine.exe', 'engine/source/changes.patch', '.nojekyll'):
    if not os.path.exists(f):
        bad.append(f + ' is missing')

# 3. The data files fit together
for f in glob.glob('data/*.json') + glob.glob('tests/**/*.json', recursive=True):
    try:
        json.loads(read(f))
    except ValueError as e:
        bad.append(f'{f} is not valid JSON: {e}')
for f in glob.glob('gto/*.py') + glob.glob('tests/*.py') + ['app.py']:
    try:
        ast.parse(read(f))
    except SyntaxError as e:
        bad.append(f'{f}: {e}')
if not bad:
    from gto import optimizer as O, profiles
    from gto.build import PROFILES
    from gto.roster import GAME
    chars, sets = GAME['chars'], GAME['sets']
    for k in PROFILES:
        if k not in chars:
            bad.append(f'gto/profiles.py: unknown character {k}')
    for line in profiles.R.strip().splitlines():
        for s in line.split('|', 5)[4].split():
            if s not in profiles.S:
                bad.append(f"gto/profiles.py: {line.split('|')[0]} uses the unknown set {s}")
    for s in profiles.S.values():
        if s not in sets:
            bad.append(f'gto/profiles.py: the set {s} is not in data/game.json')
    for k, v in O.TRUST.items():
        if k not in chars or v[0] not in ('checked', 'rough', 'low') or v[0] != 'checked' and not v[1]:
            bad.append(f'data/benchmarks.json: the trust entry for {k} is wrong')
    bosses = {b['name'] for b in O.load_bosses()['bosses']}
    for b, rows in O.load_clears()['bosses'].items():
        if b not in bosses:
            bad.append(f'data/clears.json has {b}, which is not in data/bosses.json')
        for c in rows:
            bad += [f"data/clears.json: unknown character {x['key']}" for x in c['team'] if x['key'] not in chars]
    for k, p in PROFILES.items():
        for where, ways in profiles.playstyles(k, p).items():
            bad += [f'gto/profiles.py: {k} has a scripted rotation without a name in STYLE_NAMES' for n, r in ways if '`' in r and n.startswith('Built-in')]

# 4. Nothing private
for top, dirs, names in os.walk('.'):
    if top == '.' and 'vendor' in dirs:
        dirs.remove('vendor')
    dirs[:] = [d for d in dirs if d != '__pycache__']
    for n in names:
        f = os.path.join(top, n).replace('\\', '/')[2:]
        if re.search(r'roster.*\.json|my_profiles|leyline', f, re.I):
            bad.append(f'PRIVATE: {f} looks like somebody\'s own data')
        if not n.endswith(('.py', '.js', '.json', '.md', '.html', '.css', '.bat', '.txt')):
            continue
        t = open(f, encoding='utf-8', errors='replace').read()
        if n.endswith('.json') and '"artifacts"' in t and '"characters"' in t and '"synthetic"' not in t[:200]:
            bad.append(f'PRIVATE: {f} looks like a real roster export')
        if re.search(r'C:[\\/]+Users[\\/]+\w', t):
            bad.append(f'PRIVATE: {f} names a folder of somebody\'s PC')
        for x in set(re.findall(r'[\w.+-]+@[\w-]+\.[a-z]{2,}\b', t)) - {'noreply@anthropic.com'}:
            bad.append(f'PRIVATE: {f} contains an email address')

print('\n'.join(dict.fromkeys(bad)) or 'All files are there, the data fits together, and nothing private is included.')
sys.exit(bool(bad))
