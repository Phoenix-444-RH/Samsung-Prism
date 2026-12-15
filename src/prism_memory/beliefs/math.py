from math import exp,log,log2
from scipy.special import betaln,logsumexp
import numpy as np
RELIABILITY={'user_correction':10.,'explicit_user':8.,'user_action':1.,'sensor_context':.5,'ambient_speech':.3,'llm_inferred':0.}
HALF_LIFE={'preference':180,'behavioural':60,'routine':45}
ATTRIBUTES=('place','activity','counterpart','part_of_day','weekday')
def weight(source,q,coverage=1,age_days=0,memory_type='semantic',decay=True):
    hl=HALF_LIFE.get(memory_type) if decay else None
    return RELIABILITY[source]*(.5 if q is None else q)*coverage*(.5**(max(0,age_days)/hl) if hl else 1)
def confidence(evidence,decay=True,at=None):
    a=b=1.
    for e in evidence:
        age=(at-e['observed_at']).total_seconds()/86400 if at and e.get('observed_at') else 0
        w=weight(e['source_class'],e.get('quality'),e.get('coverage',1),age,e.get('memory_type','semantic'),decay)
        if e['polarity']==1:a+=w
        else:b+=w
    return a,b,a/(a+b)
def marginal(y): return float(betaln(1+sum(y),1+len(y)-sum(y)))
def lme(scores): return float(logsumexp(scores)-log(len(scores))) if scores else -np.inf
def _is_interleaved(vals):
    """O(n) check that every level in vals recurs after an intervening different level."""
    if not vals:return False
    levels=set(vals)
    if len(levels)<2:return False
    seen=set(); left_other=set(); recurred=set()
    for v in vals:
        for s in seen:
            if s!=v:left_other.add(s)
        if v in left_other:recurred.add(v)
        seen.add(v)
    return recurred==levels
def compare(y,contexts,attributes=ATTRIBUTES):
    y=list(y); n=len(y)
    stable=marginal(y); splits=list(range(2,n-1))
    change_scores=[marginal(y[:i])+marginal(y[i:]) for i in splits]
    groups={}; scores=[]
    for attr in attributes:
        pairs=[(yi,c.get(attr)) for yi,c in zip(y,contexts) if c.get(attr) is not None]
        if len(pairs)<4: continue
        vals=[v for _,v in pairs]
        if len(set(vals))<2: continue
        by={v:[yi for yi,vi in pairs if vi==v] for v in set(vals)}
        score=sum(marginal(a) for a in by.values()); scores.append(score); groups[attr]=(score,vals,by)
    raw=[stable,lme(change_scores),lme(scores)]
    p=np.exp(np.array(raw)-logsumexp(raw)).tolist()
    attr=max(groups,key=lambda k:groups[k][0]) if groups else None
    vals=groups[attr][1] if attr else []
    interleaved=_is_interleaved(vals)
    decision='keep'
    if p[1]>=.8: decision='changed'
    elif p[2]>=.8: decision='conditional' if interleaved else 'contested'
    return {'posterior':dict(zip(('stable','changed','conditional'),p)),'decision':decision,'attribute':attr,'split':splits[int(np.argmax(change_scores))] if splits else None,'interleaved':interleaved}
