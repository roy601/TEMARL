"""Discrete action-search analogues, NOT original authors' tuned optimizers."""
import numpy as np

def select(name,env,rng,full=False,cost=True,budget=40):
    actions=env.actions(full); n=len(actions)
    def f(i): return env.score(env.propose(actions[int(i)]),cost)
    def best(xs): return max(xs,key=f)
    if name in ('Random','random_switch'): return actions[int(rng.integers(n))]
    if name=='Greedy': return actions[best(range(n))]
    if name=='SA':
        x=int(rng.integers(n)); b=x
        for t in range(budget-1):
            y=int(rng.integers(n)); delta=f(y)-f(x)
            if delta>=0 or rng.random()<np.exp(delta/max(.05,1-t/budget)): x=y
            if f(x)>f(b): b=x
        return actions[b]
    if name=='TS':
        x=int(rng.integers(n)); b=x; tabu=[]
        for _ in range(max(1,budget//4)):
            choices=[int(i) for i in rng.integers(n,size=4) if i not in tabu]
            if not choices: choices=[int(rng.integers(n))]
            x=best(choices); tabu=(tabu+[x])[-3:]
            if f(x)>f(b): b=x
        return actions[b]
    p=rng.integers(n,size=5); b=best(p)
    if name=='PSO':
        x=p.astype(float); v=np.zeros(5); pb=x.copy(); gb=float(b)
        for _ in range(max(1,budget//5-1)):
            v=.5*v+1.2*rng.random(5)*(pb-x)+1.2*rng.random(5)*(gb-x); x=np.clip(x+v,0,n-1); xi=np.rint(x).astype(int)
            for i in range(5):
                if f(xi[i])>f(round(pb[i])): pb[i]=x[i]
            gb=float(best([round(gb),*np.rint(pb).astype(int)]))
        return actions[int(gb)]
    for t in range(max(1,budget//5-1)):
        if name=='GA':
            elite=sorted(p,key=f,reverse=True)[:2]; children=[*elite]
            while len(children)<5:
                z=int(round(np.mean(rng.choice(elite,2)))) if rng.random()<.7 else int(rng.integers(n)); children.append(z)
            p=np.array(children)
        elif name=='ADE':
            for i in range(5):
                a,b1,c=rng.choice([j for j in range(5) if j!=i],3,replace=False)
                scale=.4+.4*(1-t/max(1,budget//5)); z=int(np.clip(round(p[a]+scale*(p[b1]-p[c])),0,n-1))
                if rng.random()<.8 and f(z)>=f(p[i]): p[i]=z
        else: raise ValueError(name)
        b=best([b,*p])
    return actions[int(b)]
