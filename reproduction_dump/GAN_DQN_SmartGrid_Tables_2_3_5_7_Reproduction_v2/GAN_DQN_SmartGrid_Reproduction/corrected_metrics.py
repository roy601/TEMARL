"""Independent measurements. No published targets imported."""
import statistics

def mean_or_none(xs):
    xs=list(xs); return statistics.fmean(xs) if xs else None

def mttc(events,dt):
    if dt<=0:raise ValueError('invalid clock')
    return mean_or_none((e['end']-e['start'])*dt for e in events if e['outcome']=='compromise')

def fpr(labels,scores):
    if len(labels)!=len(scores):raise ValueError('misaligned alerts')
    negatives=[s for y,s in zip(labels,scores) if y==0]
    return 100*sum(s>=.5 for s in negatives)/len(negatives) if negatives else None

def rrl(events,dt):
    return mean_or_none((e['end']-e['start'])*dt for e in events if e['outcome']=='restored')

def dus(active,duration,confidence_sum,interactions):
    return statistics.fmean(confidence_sum[j]/duration[j] if duration[j] else 0 for j in active) if len(active) else 0.0

def asr(reference,defended):
    return 100*(reference-defended)/reference if reference>0 else None
