"""Development check: does each arm learn at full length? Development seeds >= 100 are never used by the pilot."""
import sys, time, json; sys.path.insert(0, sys.argv[1])
import numpy as np, torch; torch.set_num_threads(int(sys.argv[5]))
import mf_train as T, mf_encoders as X, mf_evaluate as EV
from mf_common import cells
fold,arm,seed=sys.argv[2],sys.argv[3],int(sys.argv[4]); assert seed>=100
cfg,_=cells.config(); X.ensure(fold,seed,"cpu"); m,rec=X.load(fold,seed,"cpu"); t=time.time()
r=T.train(T.ARMS[arm],m,cfg,fold,seed,encoder_sha256=rec["checkpoint_sha256"])
out=dict(fold=fold,arm=arm,seed=seed,curve=r["curve"],diag=r["diagnostics"],best=r["best_update"],seconds=time.time()-t)
json.dump(out,open(f"{sys.argv[6]}/{arm}_{fold}_s{seed}.json","w"),default=float)
torch.save({"actor":r["actor"].state_dict(),"critic":r["critic"].state_dict(),"vn":vars(r["vnorm"])},f"{sys.argv[6]}/{arm}_{fold}_s{seed}.pt")
print(arm,fold,"best",r["best_update"],"%.0fs"%out["seconds"],[(c["update"],round(c["val_E1"],2),round(c["val_P1"],3)) for c in r["curve"]],flush=True)
