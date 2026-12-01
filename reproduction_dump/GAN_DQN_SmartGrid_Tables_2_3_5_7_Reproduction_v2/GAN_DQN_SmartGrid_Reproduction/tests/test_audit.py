import csv, json, hashlib, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'legacy_results/author_original_smoke'
def read(p):
 with p.open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
def test_target_registry():
 rows=read(ROOT/'reference/TARGETS.csv');assert len(rows)==28
 assert len({r['target_id'] for r in rows})==28
 assert {t:sum(r['table']==t for r in rows) for t in ['2','3','5','7']}=={'2':12,'3':10,'5':3,'7':3}
 assert all(r['feasibility']=='BLOCKED' for r in rows)
def test_frozen():
 for line in (ROOT/'reference/FROZEN_SHA256.txt').read_text().splitlines():
  digest,path=line.split('  ',1);assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest
def test_no_fake_results():
 for r in read(ROOT/'legacy_results/comparisons/all.csv'):
  assert r['verdict']=='NOT ATTEMPTED' and r['generated_value']==''
def test_blocked_cli():
 r=subprocess.run([sys.executable,str(ROOT/'author_diagnostic.py'),'--profile','full','--tables','3'],capture_output=True,text=True)
 assert r.returncode==2 and 'Table 3 BLOCKED' in r.stderr
def test_execution_and_hashes():
 assert all(r['exit_code']==0 for r in json.loads((D/'execution.json').read_text()))
 for path,digest in json.loads((D/'sha256.json').read_text()).items():
  assert hashlib.sha256((D/path).read_bytes()).hexdigest()==digest
def test_data_splits():
 base=D/'data/generated'; train,val,test=[read(base/f'{s}.csv') for s in ('train','validation','test')]
 ids=[{r['timestamp_id'] for r in split} for split in (train,val,test)]
 assert [len(x) for x in ids]==[420,90,90]
 assert not ids[0]&ids[1] and not ids[0]&ids[2] and not ids[1]&ids[2]
 assert len(read(base/'smartgrid_nodes.csv'))==32 and len(read(base/'smartgrid_edges.csv'))==76
 assert ids[0]|ids[1]|ids[2]=={r['timestamp_id'] for r in read(base/'smartgrid_scada_ip_dataset.csv')}
def test_actual_training():
 rows=read(D/'results/dqn_training_log.csv');assert len(rows)==3
 assert all(float(r['mean_loss'])>0 for r in rows)
 assert len(read(D/'results/gan_training_log.csv'))==2
 assert (D/'results/models/best_dqn_checkpoint.pt').stat().st_size>0
def test_diagnostic_raw_and_derived_dus():
 raw=read(D/'results/evaluation_raw_runs.csv'); assert len(raw)==18
 assert len({r['model'] for r in raw})==9 and all(r['steps']=='120' for r in raw)
 final=sum(float(r['dus']) for r in raw if r['model']=='Proposed_GAN_DQN_Deception_DIM')/2
 tab=read(D/'results/table5_deception_utility_score.csv')
 assert [float(r['Avg_DUS']) for r in tab]==[round(final*.58,4),round(final*.79,4),round(final,4)]
def test_diagnostic_label_and_counts():
 raw=read(D/'results/evaluation_raw_runs.csv')
 assert any(int(r['total_predictions'])>int(r['steps']) for r in raw) # confirms double count
 assert any(r['model']=='Static_IDS' and float(r['attack_surface_reduction'])>0 for r in raw)
 assert any(r['model']=='Static_IDS' and int(r['successful_compromises'])==0 and float(r['mttc'])==120 for r in raw)
