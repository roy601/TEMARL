"""Protocol cloning and a mandatory six-pair gate. No report draws during fitting."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'aarf_v1_pilot'
sys.path.insert(0,str(BASE))
from role_common import (A,H,E,CFG,HP,paths,code_id,encoder,bundles,stack,sha,write,
                         assert_same,Source,setup,plan,REPO,runs,cells)
from learning import (Learners,aggregate,evaluate,checked_load,torch_save,save_rows,
                      Bank,Network,LOCAL,D,M,T)
import audit
import json
import numpy as np
import torch

from role_common import OUT as OLD
OUT=ROOT/'results'
SPEC=dict(scale=.125,episodes=256,epochs=120,batch=512,lr=.002,tolerance=.02,
          warmup=10,release_fraction=.25,anchor=1.,p1_loss=.02)
METRICS=('E1','P1','depth','cost_per_engaged')
PAIRS=[(f,s) for f in CFG['folds'] for s in CFG['seeds']]


from functools import lru_cache


@lru_cache(None)
def identity():
    return paths.fingerprint(dict(parent=code_id(),spec=SPEC,
        files={p.name:paths.sha_lf(p) for p in ROOT.glob('*.py')}))


def require_audit():
    proof=json.loads((OLD/'AUDIT_VERIFY.json').read_text())
    saved=json.loads((OLD/'AUDIT.json').read_text())
    if not (proof['passed'] and proof['gate_passed'] and saved['passed'] and
            proof['code']==saved['code']==code_id() and len(saved['hashes'])==90):
        raise RuntimeError('Original v0.2 audit missing or stale')
    for key,digest in saved['hashes'].items():
        if sha(OLD/'audit_rows'/(key+'.json.gz'))!=digest:raise RuntimeError('Changed audit '+key)


def pair(f,s,root=OUT):return root/'bc'/f/f's{s}'


def teach(x,scorer):
    return audit.actions(x,'protocol',scorer)


def validate_samples(x,y,scorer):
    if x.shape!=(len(y),A,D) or y.shape!=(len(x),A) or not len(x) or not np.isfinite(x).all():
        raise ValueError('Invalid demonstration tensors')
    for i,row in enumerate(x):
        assert_same(teach(row,scorer).tolist(),y[i].tolist(),f'BC labels[{i}]')


def dataset(f,s,bank,path):
    source=Source(f,100000+s)
    env=Network(bank);xs=[];ys=[];ids=set()
    for _ in range(SPEC['episodes']):
        b=source.next();ids.update(a.run_id for a in b[0]);env.reset(b)
        while not env.done:
            x=env.local();a=teach(x,env.scorer)
            xs.append(x);ys.append(a);env.step(a)
    if not ids or not ids<={r['id'] for r in runs(f,'train')}:raise RuntimeError('Off-split demonstration')
    x=np.stack(xs);y=np.stack(ys)
    np.savez_compressed(path,x=x,y=y)
    with np.load(path,allow_pickle=False) as saved:
        validate_samples(saved['x'],saved['y'],env.scorer)
    import hashlib
    digest=hashlib.sha256(x.astype('<f4',copy=False).tobytes()+y.astype('<i8',copy=False).tobytes()).hexdigest()
    return x.reshape(-1,D),y.ravel(),sorted(ids),digest


def logits(actor,x):
    return actor(x[:,:LOCAL],x[:,LOCAL:LOCAL+H],recent=x[:,-1])


def soften(actor):
    with torch.no_grad():
        for param in actor.head[-1].parameters():param.mul_(SPEC['scale'])


def fit(net,x,y):
    actor=net.actors[0]
    opt=torch.optim.Adam(actor.parameters(),lr=SPEC['lr'])
    X=net.tensor(x);Y=torch.as_tensor(y,dtype=torch.long,device=net.device)
    freq=torch.bincount(Y,minlength=6).float()
    weights=freq.clamp_min(1).rsqrt()
    curve=[]
    print('BC train samples',len(Y),'class counts',freq.tolist(),flush=True)
    for epoch in range(1,SPEC['epochs']+1):
        actor.train()
        for ix in torch.randperm(len(Y),device=net.device).split(SPEC['batch']):
            loss=torch.nn.functional.cross_entropy(logits(actor,X[ix]),Y[ix],weight=weights)
            if not torch.isfinite(loss):raise FloatingPointError('Invalid BC loss')
            opt.zero_grad(set_to_none=True);loss.backward()
            torch.nn.utils.clip_grad_norm_(actor.parameters(),1.);opt.step()
        actor.eval()
        with torch.no_grad():
            z=torch.cat([logits(actor,q) for q in X.split(2048)])
            margin=z.gather(1,Y[:,None]).flatten()-z.scatter(1,Y[:,None],-torch.inf).amax(1)
            curve.append(dict(epoch=epoch,errors=int((z.argmax(1)!=Y).sum()),min_margin=float(margin.min())))
            if epoch%10==0:print('BC training',curve[-1],flush=True)
            if curve[-1]['min_margin']>=2:break
    soften(actor)
    with torch.no_grad():
        softened=torch.cat([logits(actor,q) for q in X.split(2048)])
        if not torch.isfinite(softened).all() or not torch.equal(softened.argmax(1),z.argmax(1)):
            raise RuntimeError('Scale changed greedy actions or invalid logits')
        deviation=float(1-softened.softmax(1).gather(1,Y[:,None]).mean())
    return dict(curve=curve,labels=freq.tolist(),sampled_disagreement=deviation)


def gate_checks(student,teacher):
    if any(r['E1']<=0 or r['P1'] is None or any(not np.isfinite(r[k]) for k in METRICS) for r in (student,teacher)):
        raise ValueError('Empty engagement or missing protection denominator')
    return {k:abs(student[k]-teacher[k])<=SPEC['tolerance']*abs(teacher[k])+1e-12 for k in METRICS}


def choose(curve):
    start=curve[0]
    if start['update']!=0:raise ValueError('Missing clone')
    valid=[r for r in curve if r['P1']>=start['P1']-SPEC['p1_loss']
           and r['cost_per_engaged']<=start['cost_per_engaged']]
    return max(valid,key=lambda r:(r['E1'],r['P1'],-r['update']))


def clone_pair(f,s,device,root=OUT):
    model,rec=encoder(f,s);bank=Bank(model);folder=pair(f,s,root)
    folder.mkdir(exist_ok=True,parents=True)
    net=Learners('v1_IPPO',s,device,model)
    x,y,ids,digest=dataset(f,s,bank,folder/'samples.npz')
    stats=fit(net,x,y)
    torch_save(folder/'actor.pt',dict(actor=net.actors.state_dict(),code=identity(),fold=f,seed=s,
                                    encoder=rec['checkpoint_sha256']))
    write(folder/'fit.json',dict(code=identity(),stack=stack(device),fold=f,seed=s,training_runs=ids,
        train_tensor_digest=digest,samples=len(y),sha256=sha(folder/'actor.pt'),stats=stats))
    # Verify the saved local rows before discarding the bulky training cache.
    (folder/'samples.npz').unlink()


def score_pair(f,s,device,root=OUT,rebuild=False):
    folder=pair(f,s,root);model,enc=encoder(f,s)
    net=Learners('v1_IPPO',s,device,model)
    record=json.loads((folder/'fit.json').read_text())
    ck=checked_load(folder/'actor.pt')
    if (record['code']!=identity() or record['stack']!=stack(device) or record['sha256']!=sha(folder/'actor.pt')
        or (ck['code'],ck['fold'],ck['seed'])!=(identity(),f,s) or ck['encoder']!=enc['checkpoint_sha256']
        or not set(record['training_runs'])<={r['id'] for r in runs(f,'train')}):
        raise RuntimeError('BC provenance mismatch')
    if (record['fold'],record['seed'])!=(f,s) or record['samples']<=0:
        raise RuntimeError('Invalid BC manifest')
    if not record['training_runs'] or not all(torch.isfinite(v).all() for v in ck['actor'].values()):
        raise RuntimeError('Invalid clone')
    net.actors.load_state_dict(ck['actor'])
    bank=Bank(model)
    import tempfile
    if rebuild:
        with tempfile.TemporaryDirectory() as tmp:
            x,y,ids,digest=dataset(f,s,bank,Path(tmp)/'replay.npz')
        if digest!=record['train_tensor_digest'] or len(y)!=record['samples'] or ids!=record['training_runs']:
            raise RuntimeError('BC training-only label replay failed')
    bs=bundles(f,s,CFG['select_repeats'])
    teacher=aggregate(audit.play(bank,bs,'protocol'))
    student=aggregate(evaluate(net,bank,bs))
    assert_same(teacher,json.loads((OLD/'AUDIT.json').read_text())['summaries'][f'{f}/s{s}/protocol'],'v0.2 protocol')
    checks=gate_checks(student,teacher)
    checks['coordination_active']=all(r['handoffs']>0 and r['collection_commands']>0 for r in (teacher,student))
    return dict(teacher=teacher,student=student,checks=checks,passed=all(checks.values()),
                actor=record['sha256'],fit=sha(folder/'fit.json'))


def gate(device,replay=False):
    require_audit()
    if not replay and (OUT/'MANIFEST.json').exists():
        previous=json.loads((OUT/'MANIFEST.json').read_text())
        if not (OUT/'GATE.json').exists() or previous['gate']!=sha(OUT/'GATE.json'):
            raise RuntimeError('Existing training depends on a different gate. Preserve results.')
    data={}
    for f,s in PAIRS:
        folder=pair(f,s)
        if not replay and not (folder/'fit.json').exists():
            if (OUT/'GATE.json').exists() or (OUT/'MANIFEST.json').exists():
                raise RuntimeError('Missing frozen BC artifact, preserve results and inspect')
            print('CLONING TRAIN ONLY',f,s,flush=True)
            clone_pair(f,s,device)
        rec=score_pair(f,s,device,rebuild=replay);data[f'{f}/s{s}']=rec
        print(f,s,rec['checks'],flush=True)
    report=dict(code=identity(),stack=stack(device),spec=SPEC,pairs=data,passed=all(r['passed'] for r in data.values()))
    if replay:
        assert_same(report,json.loads((OUT/'GATE.json').read_text()),'BC gate')
        write(OUT/'GATE_VERIFY.json',dict(code=identity(),digest=sha(OUT/'GATE.json'),passed=report['passed']))
    else:
        if (OUT/'GATE.json').exists():
            assert_same(report,json.loads((OUT/'GATE.json').read_text()),'prior BC gate')
        else:write(OUT/'GATE.json',report)
        lines=['# BC gate: 2% relative tolerance per metric, fold and seed','',
               '| Pair | Policy | E1 | P1 | Depth | Cost/engaged | Handoffs | Collection commands | Failed metrics |',
               '|---|---|---:|---:|---:|---:|---:|---:|---|']
        for key,v in data.items():
            for name in ('teacher','student'):
                lines.append('| '+key+' | '+name+' | '+' | '.join(f'{v[name][m]:.5f}' for m in METRICS+('handoffs','collection_commands'))+
                    ' | '+(', '.join(k for k,b in v['checks'].items() if not b) if name=='student' else '')+' |')
        (OUT/'GATE.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return report['passed']
