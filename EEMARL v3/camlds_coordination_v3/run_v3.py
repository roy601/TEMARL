"""One pipeline: tests -> new rule audit -> full audit replay -> gate -> [three-arm pilot -> full pilot replay] -> report.

    python run_v3.py freeze                                  freeze AUDIT_SPEC.json (before any audit outcome)
    python run_v3.py audit-all --root results/pc1 --workers 20     selftest, audit, full replay, gate, report, compare
    python run_v3.py pilot-all --root results/pc1 --workers 20     pilot (ONLY after a verified PASS), full replay, report
    python run_v3.py <stage> --root ...   stages: identity selftest audit audit-verify gate compare pilot pilot-verify report

Every stage is resumable: it skips work whose verified output exists for the same code identity, and pilot cells resume
from their integrity-checked checkpoints. The pilot starts ONLY when the audit has been fully replayed and the frozen
gate passed; a gate FAIL is a complete, verified negative result (STOP.json) and never starts training. The
12-combination experiment is not part of this runner. Nothing here commits or pushes (Run-PC1.ps1 does, after checks).
"""
import argparse, contextlib, hashlib, json, os, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_v3 as AU                                  # noqa: E402
import services as SV                                  # noqa: E402

DEV = HERE / 'results' / 'dev'


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def write(p, obj):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(obj, indent=1), encoding='utf-8', newline='\n')


class Tee:
    def __init__(self, stream, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.stream, self.file = stream, open(path, 'a', encoding='utf-8')

    def write(self, text):
        self.stream.write(text); self.file.write(text); self.file.flush()

    def flush(self):
        self.stream.flush(); self.file.flush()


def run(args):
    """Run a child process, streaming its output to the console and the log."""
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1', PYTHONUNBUFFERED='1')
    p = subprocess.Popen([sys.executable] + args, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding='utf-8', errors='replace', env=env)
    for line in p.stdout:
        print(line, end='')
    return p.wait()


def identity():
    return AU.code_identity()


def freeze(amend=None):
    current = dict(spec_sha256=AU.spec_sha(), services_identity=SV.identity())
    if AU.LOCK_PATH.exists():
        lock = read(AU.LOCK_PATH)
        if {k: lock[k] for k in current} == current:
            print('already frozen', current); return lock
        if not amend:
            raise SystemExit('AUDIT_SPEC.json or the service taxonomy changed after freezing. Record an amendment in '
                             'AUDIT_SPEC.json and re-freeze with --amend "<reason>" BEFORE any audit is run.')
        if any((HERE / 'results').glob('*/audit/audit.json')):
            raise SystemExit('An audit has already been run: amendments after outcomes are not allowed; start a new version.')
        history = lock.get('history', []) + [{k: lock[k] for k in ('spec_sha256', 'services_identity', 'frozen_at')}]
    else:
        history = []
    lock = dict(current, frozen_at=time.strftime('%Y-%m-%d %H:%M:%S'), amendment=amend, history=history,
                note='frozen before any audit outcome of this version was computed')
    write(AU.LOCK_PATH, lock)
    print('frozen', lock)
    return lock


def selftest(root):
    out = Path(root) / 'selftest.json'
    if out.exists() and read(out).get('passed') and read(out).get('code_identity') == identity():
        print('selftest: already passed for this code'); return True
    log = Path(root) / 'logs' / 'selftest.log'; log.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING='utf-8', PYTHONDONTWRITEBYTECODE='1')
    env.pop('V3_QUICK', None)
    t0 = time.time()
    with open(log, 'w', encoding='utf-8') as f:
        rc = subprocess.run([sys.executable, '-m', 'unittest', 'test_v3', '-v'], cwd=HERE, stdout=f,
                            stderr=subprocess.STDOUT, env=env).returncode
    text = log.read_text(encoding='utf-8', errors='replace')
    ran = next((int(line.split()[1]) for line in text.splitlines() if line.startswith('Ran ')), 0)
    ok = rc == 0 and '\nOK' in text and ran > 0
    write(out, dict(passed=ok, tests=ran, code_identity=identity(), seconds=round(time.time() - t0, 1),
                    purpose='mechanism and learner correctness, not scientific results'))
    print(f'selftest: {"PASS" if ok else "FAIL"} ({ran} tests, {time.time() - t0:.0f}s)')
    if not ok:
        raise SystemExit('tests failed: see ' + str(log))
    return True


def audit(root, workers):
    out = Path(root) / 'audit'
    if (out / 'audit.json').exists():
        a = read(out / 'audit.json')
        if a['code_identity'] == identity() and a['spec_sha256'] == AU.spec_sha():
            print('audit: already complete for this code and specification'); return
        raise SystemExit(f'{out} holds an audit of different code/specification; keep it and use a new --root')
    if run(['audit_v3.py', '--out', str(out), '--workers', str(workers)]):
        raise SystemExit('audit failed')


def audit_verify(root, workers):
    out = Path(root) / 'audit'
    v = out / 'AUDIT_VERIFY.json'
    if v.exists() and read(v)['passed'] and read(v)['code_identity'] == identity():
        print('audit-verify: already verified'); return
    if run(['audit_v3.py', '--out', str(out), '--workers', str(workers), '--verify']):
        raise SystemExit('audit replay FAILED: nothing may be pushed or trained')


def gate(root):
    out = Path(root) / 'audit'
    if not (out / 'AUDIT_VERIFY.json').exists() or not (out / 'GATE.json').exists():
        raise SystemExit('the audit has not been run and fully replayed: no gate decision')
    v = read(out / 'AUDIT_VERIFY.json')
    if not (v['passed'] and v['code_identity'] == identity()):
        raise SystemExit('the audit is not fully replayed for this code: no gate decision')
    g = read(out / 'GATE.json')['gate']
    if not g['passed'] and not (out / 'STOP.json').exists():
        raise SystemExit('gate failed but STOP.json is missing')
    print('gate:', 'PASS -> pilot world ' + str(g['pilot_world']) if g['passed'] else 'FAIL -> verified negative result; no training')
    return g


def compare(root):
    """Cross-machine record: this machine's verified audit against the committed development-PC audit."""
    root = Path(root)
    if root.resolve() == DEV.resolve():
        print('compare: this is the development record'); return True
    if not (DEV / 'audit' / 'digest.json').exists():
        write(root / 'COMPARE_DEV.json', dict(reference=None, note='no committed development audit to compare with'))
        print('compare: no development record'); return True
    d, p = read(DEV / 'audit' / 'digest.json'), read(root / 'audit' / 'digest.json')
    da, pa = read(DEV / 'audit' / 'audit.json'), read(root / 'audit' / 'audit.json')
    checks = dict(global_digest_equal=d['global_digest'] == p['global_digest'],
                  condition_digests_equal=d['digests'] == p['digests'],
                  gate_equal=read(DEV / 'audit' / 'GATE.json') == read(root / 'audit' / 'GATE.json'),
                  spec_equal=da['spec_sha256'] == pa['spec_sha256'] == AU.spec_sha(),
                  services_equal=da['services_identity'] == pa['services_identity'] == SV.identity(),
                  code_equal=da['code_identity'] == pa['code_identity'] == identity(),
                  episodes_equal=da['episodes'] == pa['episodes'])
    differing = sorted(k for k in d['digests'] if d['digests'][k] != p['digests'].get(k))
    write(root / 'COMPARE_DEV.json', dict(passed=all(checks.values()), checks=checks, differing_conditions=differing[:50],
                                          dev_digest=d['global_digest'], this_digest=p['global_digest']))
    print('compare with development PC:', 'IDENTICAL' if all(checks.values()) else 'DIFFERENT', checks)
    if not all(checks.values()):
        raise SystemExit('this machine differs from the committed development audit: keep every file; no push, no training')
    return True


def train_job(key, device, root, opts):
    import train_v3
    dest = train_v3.cell_dir(tuple(key), root); dest.mkdir(parents=True, exist_ok=True)
    with open(dest / 'train.log', 'a', encoding='utf-8') as f, contextlib.redirect_stdout(f):
        return train_v3.train_cell(tuple(key), device, root, opts)


def verify_job(key, device, root, opts):
    import train_v3
    train_v3.verify_cell(tuple(key), device, root, opts, rerun=True)
    return f'{tuple(key)} full replay verified'


def parallel(fn, keys, device, root, opts, workers):
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(fn, list(k), device, str(root), opts): k for k in keys}
        for n, fut in enumerate(as_completed(futures), 1):
            try:
                print(f'[{n}/{len(keys)}] {fut.result()}', flush=True)
            except Exception:
                for other in futures:
                    other.cancel()
                raise


def pilot(root, device, workers):
    g = gate(root)
    if not g['passed']:
        print('pilot: not started (gate FAIL)'); return False
    import train_v3
    opts = train_v3.settings(g['pilot_world'])
    proot = Path(root) / 'pilot'
    plan_file = proot / 'PILOT_PLAN.json'
    plan = dict(cells=[list(k) for k in train_v3.plan()], options=opts, code_identity=identity(), gate=g,
                spec_sha256=AU.spec_sha(), device=device, not_launched='the 12-combination experiment')
    if plan_file.exists():
        if read(plan_file) != json.loads(json.dumps(plan)):
            raise SystemExit('an existing pilot plan differs (code, gate, device or options); keep it and use a new --root')
    else:
        write(plan_file, plan)
    parallel(train_job, train_v3.plan(), device, proot, opts, workers)
    return True


def pilot_verify(root, device, workers):
    g = gate(root)
    if not g['passed']:
        print('pilot-verify: nothing to verify (gate FAIL)'); return False
    import train_v3
    proot = Path(root) / 'pilot'
    plan = read(proot / 'PILOT_PLAN.json')
    if plan['code_identity'] != identity():
        raise SystemExit('pilot plan belongs to different code')
    done = proot / 'PILOT_VERIFY.json'
    if done.exists() and read(done)['passed'] and read(done)['code_identity'] == identity():
        print('pilot-verify: already verified'); return True
    parallel(verify_job, train_v3.plan(), device, proot, plan['options'], workers)
    files = sorted(p for p in proot.rglob('*') if p.is_file() and not p.name.startswith('resume')
                   and p.name not in ('PILOT_VERIFY.json', 'train.log'))
    write(done, dict(passed=True, full_replay=True, cells=len(train_v3.plan()), code_identity=identity(),
                     hashes={p.relative_to(proot).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}))
    print('pilot-verify: all cells fully replayed')
    return True


def report(root):
    if run(['report_v3.py', '--root', str(root)]):
        raise SystemExit('report failed')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('stage', choices=['freeze', 'identity', 'selftest', 'audit', 'audit-verify', 'gate', 'compare', 'pilot',
                                      'pilot-verify', 'report', 'audit-all', 'pilot-all'])
    ap.add_argument('--root', default=str(DEV))
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--device', choices=['cpu', 'cuda'], default='cpu')
    ap.add_argument('--amend', default=None)
    a = ap.parse_args()
    if a.stage == 'identity':
        print(identity()); return
    if a.stage == 'freeze':
        freeze(a.amend); return
    AU.check_lock()
    root = Path(a.root)
    sys.stdout = Tee(sys.__stdout__, root / 'logs' / 'run_v3.log')
    print(f'\n=== {time.strftime("%Y-%m-%d %H:%M:%S")} run_v3 {a.stage} root={root} code={identity()[:16]}')
    st = a.stage
    if st in ('selftest', 'audit-all'):
        selftest(root)
    if st in ('audit', 'audit-all'):
        audit(root, a.workers)
    if st in ('audit-verify', 'audit-all'):
        audit_verify(root, a.workers)
    if st in ('gate', 'audit-all'):
        gate(root)
    if st in ('report', 'audit-all'):
        report(root)
    if st in ('compare', 'audit-all'):
        compare(root)
    if st in ('pilot', 'pilot-all'):
        pilot(root, a.device, a.workers)
    if st in ('pilot-verify', 'pilot-all'):
        pilot_verify(root, a.device, a.workers)
    if st == 'pilot-all':
        report(root)
    if st in ('audit-all', 'pilot-all'):
        g = gate(root)
        status = ('PILOT_VERIFIED' if st == 'pilot-all' else 'AUDIT_PASS_VERIFIED') if g['passed'] \
            else 'AUDIT_FAIL_VERIFIED (negative result; no training)'
        write(root / 'STATUS.json', dict(status=status, stage=st, code_identity=identity(),
                                         time=time.strftime('%Y-%m-%d %H:%M:%S')))
        print('STATUS:', status)


if __name__ == '__main__':
    try:
        main()
    except SystemExit as stop:
        if stop.code not in (None, 0):
            print('STOPPED:', stop.code, flush=True)
            sys.exit(1)
    except Exception:
        import traceback
        traceback.print_exc(file=sys.stdout)
        sys.exit(1)
