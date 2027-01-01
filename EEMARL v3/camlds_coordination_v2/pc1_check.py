"""Compare a PC 1 replication (results/pc1) with the committed development-PC results and write PC1_RECORD.json.

Usage: python pc1_check.py record   -> exit 0 only if every check agrees
       python pc1_check.py codehash -> print the digest of this version's code/config and its parent files
"""
import hashlib, json, os, platform, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEV, PC1 = HERE / 'results', HERE / 'results' / 'pc1'
CODE = sorted(HERE.glob('*.py')) + [HERE / 'config.json', HERE / 'Run-PC1.ps1'] + [
    HERE.parent / 'role_network_ack' / 'ack_world.py', HERE.parent / 'role_network_ack' / 'run_ack.py',
    HERE.parent / 'camlds_diagnostic' / 'world.py', HERE.parent / 'camlds_diagnostic' / 'common.py']


def lf_sha(p):
    return hashlib.sha256(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest()


def codehash():
    return hashlib.sha256(''.join(f'{p.relative_to(HERE.parent)}:{lf_sha(p)}\n' for p in CODE).encode()).hexdigest()


def main():
    if sys.argv[1:] == ['codehash']:
        print(codehash()); return 0
    checks = {}
    d_dev = json.load(open(DEV / 'stage3' / 'digest.json')); d_pc1 = json.load(open(PC1 / 'stage3' / 'digest.json'))
    checks['audit_global_digest_equal'] = d_dev['global_digest'] == d_pc1['global_digest']
    checks['audit_condition_digests_equal'] = d_dev['digests'] == d_pc1['digests']
    g_dev = json.load(open(DEV / 'stage3' / 'GATE.json')); g_pc1 = json.load(open(PC1 / 'stage3' / 'GATE.json'))
    checks['gate_equal'] = g_dev == g_pc1
    checks['config_equal'] = json.load(open(DEV / 'stage3' / 'audit.json'))['config_sha256'] == \
        json.load(open(PC1 / 'stage3' / 'audit.json'))['config_sha256'] == lf_sha(HERE / 'config.json')
    v = json.load(open(PC1 / 'stage1' / 'VERIFY_CLAIMS.json'))
    checks['claims_all_agree'] = v['passed'] == v['total'] == json.load(open(DEV / 'stage1' / 'VERIFY_CLAIMS.json'))['total']
    led = json.load(open(PC1 / 'stage1' / 'LEDGER.json'))
    checks['ledger_reconciled'] = led['episodes'] == json.load(open(DEV / 'stage1' / 'LEDGER.json'))['episodes'] and \
        all(c['agrees'] for c in led['earlier_half_cost_checks'])
    tests = (PC1 / 'tests_pc1.log').read_text(encoding='utf-8', errors='replace') if (PC1 / 'tests_pc1.log').exists() else ''
    checks['tests_ok'] = '\nOK' in tests and 'FAILED' not in tests
    import numpy
    record = dict(checks=checks, passed=all(checks.values()), gate_passed=g_pc1['passed'], code_hash=codehash(),
                  audit_global_digest=d_pc1['global_digest'], stack=dict(python=platform.python_version(), numpy=numpy.__version__,
                  platform=platform.platform(), cpus=os.cpu_count(), machine=platform.node()),
                  note='rules-only audit and read-only checks on CPU; no training and no CUDA work in this version')
    json.dump(record, open(PC1 / 'PC1_RECORD.json', 'w'), indent=1)
    for k, ok in checks.items():
        print(('PASS ' if ok else 'FAIL ') + k)
    print('Stage 3 gate:', 'PASS' if g_pc1['passed'] else 'FAIL (pipeline stops; no pilot, no 12-combination run)')
    return 0 if record['passed'] else 1


if __name__ == '__main__':
    sys.exit(main())
