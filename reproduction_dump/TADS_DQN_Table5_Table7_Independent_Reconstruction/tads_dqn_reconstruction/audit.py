"""Check generated raw files without importing the simulator or learning code."""
import argparse,csv,json,math
from pathlib import Path

def read(path):
    with path.open(newline='') as f: return list(csv.DictReader(f))
def audit(p):
    manifest=json.loads((p/'manifest.json').read_text()); assert manifest['status']=='COMPLETED_SYNTHETIC_RUN'
    files=sorted((p/'raw').glob('*_cycles.csv')); assert files
    expected={'5':8,'7':21,'both':28}[manifest['table']]; assert len(files)==expected
    count=0
    for f in files:
        rows=read(f); assert len(rows)==20
        steps=read(f.with_name(f.name.replace('_cycles.csv','_steps.csv')))
        assert len(steps)==20*manifest['cycle_steps']; count+=len(steps)
        for row in rows:
            i=int(row['cycle']); ss=[x for x in steps if int(x['cycle'])==i]; assert len(ss)==manifest['cycle_steps']
            for k in ('real','decoy','closed','total','switches','active_added'):
                assert int(row[k])==sum(int(x[k]) for x in ss)
            assert int(row['total'])==sum(int(row[k]) for k in ('real','decoy','closed'))
            assert math.isclose(float(row['asr']),100*int(row['real'])/int(row['total']))
            assert math.isclose(float(row['decoy_rate']),100*int(row['decoy'])/int(row['total']))
    return {'cycle_files':len(files),'cycle_rows':len(files)*20,'step_rows':count,'status':'PASS: synthetic count conservation, raw aggregation and ASR recomputation'}
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('directory',type=Path); args=parser.parse_args(); print(json.dumps(audit(args.directory),indent=2))
