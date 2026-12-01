"""Corrected equivalent experiment. Faithful mode fails closed; no targets enter training."""
import argparse,csv,hashlib,json,os,sys,time,zipfile,copy,gzip,statistics
from pathlib import Path
for key in ('OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[key]='1'
ROOT=Path(__file__).resolve().parent;SPEC=ROOT/'configs/reconstruction.json'
ARCHIVE_SHA='e5520fa141e944e2241393319c70b26dccfc18af54b5b9a5ff02439977feee58'
NEEDS={2:{'drl','gan_drl','drl_deception','full'},3:{'static','pca','drl','random','full'},5:{'full'},7:{'static','drl','full'}}
LEARNED={'drl','gan_drl','drl_deception','full'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def atomic_json(p,obj):
    p=Path(p);tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(obj,indent=2,allow_nan=False),encoding='utf-8');tmp.replace(p)
def write_csv(p,rows):
    if not rows:return
    p=Path(p);tmp=p.with_suffix(p.suffix+'.tmp')
    with tmp.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    tmp.replace(p)
def source(archive,out):
    if sha(archive)!=ARCHIVE_SHA:raise RuntimeError('Author ZIP hash mismatch')
    target=out/'_local_author_source';target.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive) as z:
        for i in z.infolist():
            if not (target/i.filename).resolve().is_relative_to(target.resolve()):raise RuntimeError('Unsafe archive')
        z.extractall(target)
    root=next(p for p in target.iterdir() if (p/'SRC').is_dir());sys.path.insert(0,str(root/'SRC'));return root

def run(args,selected):
    import numpy as np,pandas as pd,torch,yaml
    torch.set_num_threads(1)
    if args.device=='cuda' and not torch.cuda.is_available():raise RuntimeError('CUDA unavailable')
    device=torch.device(args.device);spec=json.loads(SPEC.read_text());profile=spec[args.profile];seeds=spec[args.profile+'_seeds'];methods=sorted(set().union(*(NEEDS[t] for t in selected)))
    out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=True)
    identity={'profile':args.profile,'device':args.device,'tables':sorted(selected),'spec_sha256':sha(SPEC),'runner_sha256':sha(ROOT/'run.py'),'env_sha256':sha(ROOT/'reconstructed_env.py'),'metric_sha256':sha(ROOT/'corrected_metrics.py'),'author_sha256':ARCHIVE_SHA}
    manifest=out/'identity.json'
    if manifest.exists():
        if not args.resume or json.loads(manifest.read_text())!=identity:raise RuntimeError('Existing output requires matching --resume; use new directory for changes')
    else:atomic_json(manifest,identity)
    src=source(args.author_zip,out)
    import data_pipeline as data,train as tr,models
    from reconstructed_env import CorrectedEnv
    from sklearn.preprocessing import StandardScaler
    from sklearn.decomposition import PCA
    from corrected_metrics import asr
    start=time.monotonic();allrows=[]
    for seed in seeds:
        d=out/f'seed_{seed}';d.mkdir(exist_ok=True)
        cfg=yaml.safe_load((src/'config.yaml').read_text());cfg.pop('expected_reference_outputs',None)
        cfg['paths']={'generated_data_dir':str(d/'data'),'model_dir':str(d/'models'),'result_dir':str(d/'training'),'figure_dir':str(d/'figures')}
        cfg['reproducibility']['global_seed']=seed;cfg['traffic']['samples_per_run']=profile['samples'];cfg['gan'].update(epochs=profile['gan_epochs'],synthetic_attack_samples=profile['gan_samples']);cfg['dqn'].update(episodes=profile['dqn_episodes'],max_steps_per_episode=profile['train_steps'])
        paths=tr.ensure_directories(cfg);atomic_json(d/'config.json',cfg)
        inputs=d/'inputs.json'
        requires_gan=any(spec['methods'][m][0] for m in methods)
        if args.resume and inputs.exists():
            provenance=json.loads(inputs.read_text())
            if not all((d/f).is_file() and sha(d/f)==h for f,h in provenance['hashes'].items()):raise RuntimeError('Input integrity failure: '+str(d))
            train,val,test=[pd.read_csv(paths['generated']/f'{n}.csv') for n in ('train','validation','test')]
            features=provenance['features']
        else:
            if any((d/m/'complete.json').exists() for m in methods):raise RuntimeError('Completed job without input provenance')
            rng=data.set_global_seed(seed);nodes,edges,graph=data.build_smartgrid_topology(cfg,rng);dataset=data.generate_dataset(cfg,nodes,graph,rng);train,val,test=data.split_dataset(dataset,cfg,rng);features=data.feature_columns(dataset)
            nodes.to_csv(paths['generated']/'smartgrid_nodes.csv',index=False);edges.to_csv(paths['generated']/'smartgrid_edges.csv',index=False)
            for name,df in [('train',train),('validation',val),('test',test)]:df.to_csv(paths['generated']/f'{name}.csv',index=False)
            # Reload CSVs so first run and resume use the identical persisted representation.
            train,val,test=[pd.read_csv(paths['generated']/f'{n}.csv') for n in ('train','validation','test')]
            if requires_gan:
                models.set_torch_seed(seed);tr.train_gan(cfg,train,features,paths,device)
            input_files=[f for f in paths['generated'].glob('*.csv')]+[f for f in paths['models'].iterdir() if f.is_file()]+[f for f in paths['results'].glob('*.csv')]
            atomic_json(inputs,{'features':features,'hashes':{str(f.relative_to(d)):sha(f) for f in input_files}})
        assert not set(train.timestamp_id)&set(test.timestamp_id) and not set(val.timestamp_id)&set(test.timestamp_id) and not set(train.timestamp_id)&set(val.timestamp_id)
        stats=(train[features].mean(),train[features].std().replace(0,1).fillna(1));gan_scaled=gan_original=None
        if requires_gan:
            gan_scaled=np.load(paths['models']/'generated_attack_samples.npy',allow_pickle=False)
            gan_original=pd.read_csv(paths['generated']/'gan_synthetic_attacks.csv')[features].to_numpy()
        for method in methods:
            md=d/method;md.mkdir(exist_ok=True);finished=md/'complete.json'
            if args.resume and finished.exists():
                status=json.loads(finished.read_text())
                if all((md/f).is_file() and sha(md/f)==h for f,h in status['hashes'].items()):allrows.append(status['row']);print('verified skip',seed,method,flush=True);continue
                raise RuntimeError('Completed job integrity failure: '+str(md))
            g,dec,dim=spec['methods'][method];mc=copy.deepcopy(cfg)
            if not dec:mc['dqn']['action_space']=[a for a in mc['dqn']['action_space'] if a in ['maintain','reroute_flow','quarantine_node']]
            def env(split,steps,env_seed,record=False):
                return CorrectedEnv(mc,seed=env_seed,dataset_path=paths['generated']/f'{split}.csv',use_gan=g,use_deception=dec,use_dim=dim,generated_attack_samples=gan_scaled if g else None,max_steps=steps,train_stats=stats,dt=spec['seconds_per_cycle'],record=record,gan_original=gan_original if g else None,gan_inject=(split=='train' and g))
            agent=None
            if method in LEARNED:
                models.set_torch_seed(seed+1000);e=env('train',profile['train_steps'],seed+1000)
                agent=models.DQNAgent(mc['dqn']['state_dim'],len(mc['dqn']['action_space']),mc['dqn']['hidden_dims'],mc,device,seed+1000)
                logs=[]
                for ep in range(profile['dqn_episodes']):
                    s=e.reset();done=False;losses=[];ret=0
                    while not done:
                        a=agent.select_action(s);ns,r,done,_=e.step(a);agent.remember(s,a,r,ns,done);s=ns;ret+=r
                        if len(agent.memory)>=profile['warmup']:
                            update=agent.update()
                            if update:losses.append(update.loss)
                    agent.decay_epsilon();logs.append({'episode':ep+1,'reward':ret,'updates':agent.update_counter,'loss':statistics.fmean(losses) if losses else None})
                    if (ep+1)%100==0:print(seed,method,'training episode',ep+1,flush=True)
                if agent.update_counter<=0:raise RuntimeError('No training updates')
                agent.save(md/'checkpoint.pt',extra={'method':method,'seed':seed,'profile':args.profile,'action_names':mc['dqn']['action_space'],'spec_sha256':identity['spec_sha256'],'training_episodes':profile['dqn_episodes']});write_csv(md/'train.csv',logs)
                agent2=models.DQNAgent(mc['dqn']['state_dim'],len(mc['dqn']['action_space']),mc['dqn']['hidden_dims'],mc,device,seed+1000)
                meta=agent2.load(md/'checkpoint.pt');assert meta['method']==method and meta['seed']==seed and meta['action_names']==mc['dqn']['action_space'] and meta['spec_sha256']==identity['spec_sha256'];agent=agent2;agent.policy_net.eval()
            e=env('test',profile['eval_steps'],seed+100000,True);state=e.reset();policy_rng=np.random.default_rng(seed+300000)
            if method=='pca':
                benign=train.loc[train.label==0,features].to_numpy();scaler=StandardScaler().fit(benign);scaled=scaler.transform(benign);pca=PCA(n_components=cfg['baselines']['pca_anomaly_detector']['variance_retained'],svd_solver='full').fit(scaled)
                err=lambda x:np.mean((x-pca.inverse_transform(pca.transform(x)))**2,axis=1)
                threshold=max(float(np.percentile(err(scaled),cfg['baselines']['pca_anomaly_detector']['anomaly_percentile'])),1e-9);pca_scores=err(scaler.transform(test[features].to_numpy()))/threshold
            points=[profile['eval_steps']//5,profile['eval_steps']//2,profile['eval_steps']];snaps={};done=False
            while not done:
                if agent:a=agent.select_action(state,training=False)
                elif method=='static':
                    alert=e._estimate_threat_score(e._current_flow())>=cfg['baselines']['static_ids']['detection_threshold'];e.policy_alert=float(alert);a=e.action_names.index('quarantine_node' if alert else 'maintain')
                elif method=='pca':
                    v=pca_scores[int(e.tape[e.step_id])];e.policy_alert=float(v>=1);a=e.action_names.index('quarantine_node' if v>=1.55 else 'reroute_flow' if v>=1 else 'maintain')
                else:a=e.action_names.index('deploy_decoy' if policy_rng.random()<cfg['baselines']['randomized_deception']['decoy_probability'] else 'maintain')
                state,_,done,_=e.step(a)
                if e.step_id in points:snaps[str(e.step_id)]={'seconds':e.step_id*e.dt,'DUS':e.measure_dus(),'active_decoys':np.flatnonzero(e.node_states==2).tolist(),'active_steps':e.active_steps.tolist(),'interactions':e.interactions.tolist(),'confidence_sum':e.confidence_sum.tolist()}
            row={'seed':seed,'method':method,**e.metrics_corrected(),'DUS_20pct':snaps[str(points[0])]['DUS'],'DUS_50pct':snaps[str(points[1])]['DUS'],'DUS_100pct':snaps[str(points[2])]['DUS'],'ASR':None}
            atomic_json(md/'snapshots.json',snaps)
            raw={'attacks':e.attack_events,'open_attacks':[{'source':k[0],'target':k[1],'type':k[2],'start':v} for k,v in e.pending.items()],'recoveries':e.recovery_events,'unrestored_critical_services':e.disruptions,'decoy_interactions':e.decoy_events,'cycles':e.step_events}
            with gzip.open(md/'events.json.gz','wt',encoding='utf-8') as f:json.dump(raw,f,allow_nan=False)
            files=['snapshots.json','events.json.gz']+(['checkpoint.pt','train.csv'] if agent else [])
            atomic_json(finished,{'row':row,'hashes':{f:sha(md/f) for f in files}});allrows.append(row);print('completed',seed,method,'steps',row['steps'],'updates',agent.update_counter if agent else 'N/A',flush=True)
    by={(r['seed'],r['method']):r for r in allrows}
    for r in allrows:
        base=by.get((r['seed'],'static'))
        if base is not None:r['ASR']=asr(base['exposure'],r['exposure'])
    write_csv(out/'seed_metrics.csv',allrows)
    atomic_json(out/'run_status.json',{'mode':'equivalent','profile':args.profile,'elapsed_seconds':time.monotonic()-start,'seeds':seeds,'methods':methods,'completed_jobs':len(allrows),'scientific_verdict':'NOT ATTEMPTED: original semantics unresolved','no_published_target_comparison':True})
    print('Finished equivalent run; no published numerical match claim.',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mode',choices=['faithful','equivalent'],default='faithful');p.add_argument('--profile',choices=['smoke','full'],default='smoke');p.add_argument('--author-zip');p.add_argument('--output',default='results/local_equivalent');p.add_argument('--tables',default='2,3,5,7');p.add_argument('--device',choices=['cpu','cuda'],default='cpu');p.add_argument('--workers',type=int,default=1);p.add_argument('--resume',action='store_true');p.add_argument('--audit',action='store_true');p.add_argument('--compare',action='store_true');a=p.parse_args();sel={int(t) for t in a.tables.split(',')}
    if not sel or not sel<=set(NEEDS):p.error('select only 2,3,5,7')
    if a.audit or a.compare:
        for t in sorted(sel):print(f'Table {t}: faithful BLOCKED; equivalent implementation runnable; numerical agreement NOT ATTEMPTED')
        return 0
    if a.mode=='faithful':
        for t in sorted(sel):print(f'Table {t} BLOCKED: original experimental definitions unavailable; explicit --mode equivalent is a separate experiment',file=sys.stderr)
        return 2
    if not a.author_zip or a.workers!=1:p.error('equivalent requires --author-zip and one worker')
    run(a,sel);return 0
if __name__=='__main__':sys.exit(main())
