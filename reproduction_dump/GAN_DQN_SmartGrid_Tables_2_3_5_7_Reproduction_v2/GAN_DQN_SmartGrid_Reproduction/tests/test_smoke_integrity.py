import csv,json,gzip,hashlib
from pathlib import Path
import pytest
from corrected_metrics import mttc,fpr,rrl,dus,asr
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'results/equivalent_smoke'
def test_smoke_raw_metrics_and_pairing():
    with (D/'seed_metrics.csv').open(newline='') as f: rows=list(csv.DictReader(f))
    assert len(rows)==7
    tape=None
    for r in rows:
        p=D/'seed_11'/r['method'];status=json.loads((p/'complete.json').read_text());
        for name,h in status['hashes'].items():assert hashlib.sha256((p/name).read_bytes()).hexdigest()==h
        with gzip.open(p/'events.json.gz','rt') as f: e=json.load(f)
        assert len(e['cycles'])==200
        ids=[z['traffic_id'] for z in e['cycles']]
        if tape is None:tape=ids
        else:assert ids==tape
        assert float(r['MTTC'])==pytest.approx(mttc(e['attacks'],.9))
        assert float(r['FPR'])==pytest.approx(fpr([z['label'] for z in e['cycles']],[z['alert'] for z in e['cycles']]))
        v=rrl(e['recoveries'],.9)
        assert (v is None and r['RRL']=='') or float(r['RRL'])==pytest.approx(v)
        snaps=json.loads((p/'snapshots.json').read_text());assert list(snaps)==['40','100','200']
        for k,z in snaps.items():assert z['DUS']==pytest.approx(dus(z['active_decoys'],z['active_steps'],z['confidence_sum'],z['interactions']))
    static=next(float(r['exposure']) for r in rows if r['method']=='static')
    for r in rows:assert float(r['ASR'])==pytest.approx(asr(static,float(r['exposure'])))
def test_four_distinct_learned_checkpoints():
    import torch
    hashes=set()
    for m in ['drl','gan_drl','drl_deception','full']:
        p=D/'seed_11'/m/'checkpoint.pt';c=torch.load(p,map_location='cpu',weights_only=True)
        assert c['extra']['method']==m and c['extra']['training_episodes']==3 and c['update_counter']==233
        assert c['action_dim']==(3 if m in ['drl','gan_drl'] else 6)
        hashes.add(hashlib.sha256(p.read_bytes()).hexdigest())
    assert len(hashes)==4

def test_heldout_partition():
    d=D/'seed_11/data';ids=[]
    for n in ['train','validation','test']:
        with (d/f'{n}.csv').open(newline='') as f:ids.append({r['timestamp_id'] for r in csv.DictReader(f)})
    assert [len(x) for x in ids]==[420,90,90] and not ids[0]&ids[1] and not ids[0]&ids[2] and not ids[1]&ids[2]
    with (d/'test.csv').open(newline='') as f:test_ids={int(r['timestamp_id']) for r in csv.DictReader(f)}
    with gzip.open(D/'seed_11/full/events.json.gz','rt') as f:assert {r['traffic_id'] for r in json.load(f)['cycles']}<=test_ids
