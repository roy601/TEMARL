"""Fail-closed faithful audit; optional unmodified-source diagnostic. Python 3.13."""
from pathlib import Path
import argparse, csv, hashlib, json, os, subprocess, sys, time, zipfile, shutil
ROOT=Path(__file__).resolve().parent
ARCHIVE_SHA='e5520fa141e944e2241393319c70b26dccfc18af54b5b9a5ff02439977feee58'
TABLES=(2,3,5,7)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def verify_frozen():
 for line in (ROOT/'reference/FROZEN_SHA256.txt').read_text().splitlines():
  digest, name=line.split('  ',1)
  if sha(ROOT/name)!=digest: raise RuntimeError('Frozen file changed: '+name)
def load_status(): return json.loads((ROOT/'legacy_results/status.json').read_text())
def diagnostic(args):
 import yaml
 archive=Path(args.author_zip).resolve()
 if sha(archive)!=ARCHIVE_SHA: raise RuntimeError('Author archive SHA-256 mismatch')
 out=Path(args.output).resolve() if args.output else ROOT/'results/author_original_smoke_local'
 if out.exists(): raise RuntimeError('Output exists; choose a new --output (no silent overwrite)')
 out.mkdir(parents=True)
 with zipfile.ZipFile(archive) as a:
  for i in a.infolist():
   dest=(out/'source'/i.filename).resolve()
   if not dest.is_relative_to((out/'source').resolve()): raise RuntimeError('Unsafe archive path')
  a.extractall(out/'source')
 src=next((out/'source').iterdir())
 config=yaml.safe_load((src/'config.yaml').read_text())
 for section, values in json.loads((ROOT/'configs/author_smoke_overrides.json').read_text()).items():config[section].update(values)
 # References are not provided to training or evaluation. Original comparison routine receives empty map.
 config.pop('expected_reference_outputs',None)
 conf=out/'diagnostic_config.yaml';conf.write_text(yaml.safe_dump(config,sort_keys=False),encoding='utf-8')
 env=os.environ.copy();env.update(OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',CUDA_VISIBLE_DEVICES='',PYTHONHASHSEED='42')
 records=[]
 for name in ('data_pipeline','train','evaluate'):
  cmd=[sys.executable,str(src/'SRC'/f'{name}.py'),'--config',str(conf)]
  start=time.monotonic()
  with (out/f'{name}.log').open('w',encoding='utf-8') as log:
   result=subprocess.run(cmd,cwd=out,env=env,stdout=log,stderr=subprocess.STDOUT)
  records.append({'stage':name,'command':cmd,'exit_code':result.returncode,'seconds':round(time.monotonic()-start,3)})
  (out/'execution.json').write_text(json.dumps(records,indent=2))
  print(records[-1],flush=True)
  if result.returncode: return result.returncode
 # Keep only targeted manuscript tables, plus underlying original diagnostic logs.
 for f in (out/'results').glob('table[46]_*.csv'): f.unlink()
 manifest={str(f.relative_to(out)):sha(f) for f in sorted(out.rglob('*')) if f.is_file() and 'source' not in f.relative_to(out).parts}
 (out/'sha256.json').write_text(json.dumps(manifest,indent=2))
 return 0

def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--audit',action='store_true');parser.add_argument('--compare',action='store_true');parser.add_argument('--tables',default='2,3,5,7');parser.add_argument('--profile',choices=['smoke','full'],default='smoke');parser.add_argument('--mode',choices=['faithful','author_original'],default='faithful');parser.add_argument('--device',choices=['cpu','cuda'],default='cpu');parser.add_argument('--workers',type=int,default=1);parser.add_argument('--resume',action='store_true');parser.add_argument('--author-zip');parser.add_argument('--output')
 args=parser.parse_args(); verify_frozen(); selected=[int(t) for t in args.tables.split(',')];
 if not selected or any(t not in TABLES for t in selected):parser.error('Only tables 2,3,5,7 are supported')
 status=load_status()['tables']
 if args.audit or args.compare:
  for t in selected: print(f'Table {t}: {status[str(t)]}')
  return 0
 if args.mode=='faithful':
  for t in selected: print(f'Table {t} BLOCKED: {status[str(t)]["reason"]}',file=sys.stderr)
  return 2
 if not args.author_zip or args.profile!='smoke' or args.device!='cpu' or args.workers!=1 or args.resume or set(selected)!=set(TABLES):parser.error('Author diagnostic supports CPU, one worker, smoke, all tables, --author-zip, new output only; not a faithful run')
 return diagnostic(args)
if __name__=='__main__':sys.exit(main())
