"""Export CasinoLimit's engagement table (casinolimit_d1/cl_world.PAYOFF) for the stdlib-only mission v1.1.

The table is the one every CasinoLimit run so far used: D1.0's D3FEND rule applied to each technique's tactic.
Run once (needs numpy/torch, as cl_world does); `python export_payoff.py check` re-derives it and compares.
"""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
OUT = HERE / 'payoff_cl.json'


def derive():
    sys.path.insert(0, str(REPO / 'casinolimit_d1'))
    import cl_world as CW
    rows = [[float(x) for x in CW.PAYOFF[i]] for i in range(CW.NT)]
    return dict(source='casinolimit_d1/cl_world.py PAYOFF (D1.0 D3FEND rule over CasinoLimit tactics)',
                actions=['null_response', 'decoy_network_resource', 'decoy_environment', 'decoy_credential',
                         'decoy_file', 'decoy_persona'],
                labels=list(CW.LABELS), tactics={t: CW.TACTICS[t]['tactic'] for t in CW.LABELS},
                payoff=rows, cl_world_table_sha256=CW.table_sha256(CW.PAYOFF))


def text(d):
    return json.dumps(d, indent=1, sort_keys=True) + '\n'


if __name__ == '__main__':
    d = derive()
    if sys.argv[1:] == ['check']:
        same = OUT.read_text(encoding='utf-8').replace('\r\n', '\n') == text(d)
        print('PAYOFF CHECK', 'PASS' if same else 'FAIL')
        sys.exit(0 if same else 1)
    OUT.write_text(text(d), encoding='utf-8', newline='\n')
    print('wrote', OUT, hashlib.sha256(text(d).encode()).hexdigest())
