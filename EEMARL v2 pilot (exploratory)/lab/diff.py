import json,glob,os,numpy as np
S=os.path.dirname(os.path.abspath(__file__))+"/out/"
d={}
for f in glob.glob(S+"*.json"):
    r=json.load(open(f))
    if r["steps"]<500000: continue
    d[(r["variant"],r["arm"],r["fold"],r["seed"])]=(r["val"]["E1"],r["val"]["P1"],r["val"]["reward"],r["val"]["cost"],r["val"]["depth"])
def cmp(A,B):
    ks=[(f,s) for (v,a,f,s) in d if (v,a)==A and (B[0],B[1],f,s) in d]
    if not ks: return
    x=np.array([np.subtract(d[(*A,*k)],d[(*B,*k)]) for k in ks]); ma=np.mean([d[(*A,*k)] for k in ks],0); mb=np.mean([d[(*B,*k)] for k in ks],0)
    print("%-28s vs %-28s cells %2d | E1 %5.2f vs %5.2f (%+.2f, better %d/%d) | P1 %.3f vs %.3f (%+.3f, better %d/%d) | reward %.2f vs %.2f"%("/".join(A),"/".join(B),len(ks),ma[0],mb[0],x[:,0].mean(),(x[:,0]>0).sum(),len(ks),ma[1],mb[1],x[:,1].mean(),(x[:,1]>0).sum(),len(ks),ma[2],mb[2]))
T,I="allpos_MAPPO","allpos_IPPO"; N,NI="NoHistory_MAPPO","NoHistory_IPPO"; C="allpos_concat_MAPPO"
for A,B in((("warm",T),("base",T)),(("pen10",T),("base",T)),(("curr",T),("base",T)),(("ent",T),("base",T)),(("warm",T),("warm",I)),(("warm",T),("warm",N)),(("warm",I),("warm",NI)),(("warm",N),("warm",NI)),(("warm",C),("warm",T)),(("curr",T),("curr",N)),(("curr",T),("curr",I)),(("curr",T),("warm",T)),(("curr",N),("warm",N)),(("warmL20",T),("warm",T)),(("warmL50",T),("warm",T))): cmp(A,B)
