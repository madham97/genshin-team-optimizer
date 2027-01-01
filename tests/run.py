"""Checks the whole project in about a minute: python tests/run.py

  --accept   the plans changed on purpose: save the new ones as the expected ones
  --only x   run one part: files, plans, sims or browser

Everything runs on a copy that holds only the files Git would publish, so a file that exists on this
PC but was never added is caught. Your own roster and data/my_profiles.json are never used.
"""
import os, shutil, subprocess, sys, tempfile, time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARTS = {'files': 'Files and privacy', 'plans': 'Plans and rules', 'sims': 'Every rotation in the simulator', 'browser': 'The page in a browser'}


def git(*a):
    r = subprocess.run(['git', '-C', REPO, *a], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        sys.exit('Git failed: ' + r.stderr.decode('utf-8', 'replace').strip())
    return [x for x in r.stdout.decode('utf-8').split('\0') if x]


def main():
    args = sys.argv[1:]
    only = args[args.index('--only') + 1:][:1] if '--only' in args else []
    if '--only' in args and (not only or only[0] not in PARTS):
        sys.exit('Use --only with one of: ' + ', '.join(PARTS))
    t0, bad = time.time(), []
    tracked = git('ls-files', '-z')
    forgotten = git('ls-files', '-z', '--others', '--exclude-standard')
    gone = [f for f in tracked if not os.path.exists(os.path.join(REPO, f))]
    if forgotten:
        bad.append('Not added to Git, so the live page would not have them: ' + ', '.join(forgotten))
    if gone:
        bad.append('Deleted here but still in Git: ' + ', '.join(gone))
    top = tempfile.mkdtemp(prefix='gto-tests-')
    copy = os.path.join(top, 'project')
    try:
        for f in tracked:
            if f not in gone:
                os.makedirs(os.path.dirname(os.path.join(copy, f)), exist_ok=True)
                shutil.copyfile(os.path.join(REPO, f), os.path.join(copy, f))
        new = os.path.join(top, 'expected.json')
        jobs = {}
        for p in only or PARTS:
            script = os.path.join(copy, 'tests', p + '.py')
            if not os.path.exists(script):
                bad.append(f'tests/{p}.py is not in Git')
                continue
            log = open(os.path.join(top, p + '.log'), 'w+', encoding='utf-8')
            env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=copy, NEW_PLANS=new)
            jobs[p] = (subprocess.Popen([sys.executable, script], cwd=copy, env=env, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL), log)
        ok = True
        for p, (proc, log) in jobs.items():
            try:
                code = proc.wait(max(1, 600 - (time.time() - t0)))
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                code = 'took more than 10 minutes'
            log.seek(0)
            text = log.read().strip()
            log.close()
            ok = ok and code == 0
            print(f"{'PASS' if code == 0 else 'FAIL'}  {PARTS[p]}" + (f' ({code})' if isinstance(code, str) else ''))
            print('\n'.join('      ' + x for x in text.splitlines()), flush=True)
        for x in bad:
            print('FAIL  ' + x)
        if '--accept' in args and not os.path.exists(new):
            print('Nothing was saved: a plan broke a rule, or the plans were not tested.')
        elif '--accept' in args:
            shutil.copyfile(new, os.path.join(REPO, 'tests', 'expected.json'))
            print('The new plans are saved as the expected ones in tests/expected.json. Run the tests again to confirm.')
        ok = ok and not bad
        print(f"\n{'Everything passed' if ok else 'SOMETHING FAILED'} in {time.time() - t0:.0f} seconds.")
        return 0 if ok else 1
    finally:
        shutil.rmtree(top, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())
