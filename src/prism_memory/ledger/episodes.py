from collections import defaultdict
from datetime import timedelta
from statistics import median,mean
from hashlib import sha256
import json
from prism_memory.beliefs.math import RELIABILITY

def canonical(v): return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,default=str)
def digest(*v): return sha256(canonical(v).encode()).hexdigest()[:24]
def start(o): return o.recording_start+timedelta(seconds=o.media_start_s) if o.recording_start else None

def episodes(observations):
    # Do not stitch unknown wall-clock recordings across recording boundaries.
    ordered=sorted(observations,key=lambda o:(o.user_id,o.consent_scope,o.sensitivity,o.channel,o.recording_id,o.media_start_s,o.event_id))
    groups=[]; current=[]
    for o in ordered:
        prev=current[-1] if current else None
        if prev and (o.user_id,o.recording_id,o.activity,o.place,o.consent_scope,o.sensitivity,o.channel)==(prev.user_id,prev.recording_id,prev.activity,prev.place,prev.consent_scope,prev.sensitivity,prev.channel) and o.channel=='perception' and 0<=o.media_start_s-prev.media_start_s-prev.duration_s<300:
            current.append(o)
        else:
            if current:groups.append(current)
            current=[o]
    if current:groups.append(current)
    result=[]
    for group in groups:
        first=group[0]; eid=digest('episode',first.user_id,first.recording_id,first.event_id)
        candidates=defaultdict(list)
        for o in group:
            for c in o.claims: candidates[(c.predicate,canonical(c.value),c.memory_type)].append((o,c))
        evidence=[]
        for (pred,val,typ),pairs in sorted(candidates.items()):
            # A conflict inside one episode is not independent evidence. Keep strongest source;
            # equal-strength conflicting observations yield no update.
            top=max(RELIABILITY[c.source_class] for o,c in pairs)
            pairs=[(o,c) for o,c in pairs if RELIABILITY[c.source_class]==top]
            if len({c.polarity for o,c in pairs})>1:continue
            o,c=pairs[0]
            qs=[min(c2.quality,o2.quality) if c2.quality is not None and o2.quality is not None else (c2.quality if c2.quality is not None else o2.quality) for o2,c2 in pairs]
            q=median([.5 if x is None else x for x in qs]); cov=mean(o2.duration_s/30 for o2,c2 in pairs)
            ctx={'place':first.place,'activity':first.activity,**first.context}
            ctx={k:v for k,v in ctx.items() if v!='unknown'}
            observed=start(o)
            if observed:
                ctx.setdefault('part_of_day',('night','morning','afternoon','evening')[observed.hour//6]);ctx.setdefault('weekday','weekend' if observed.weekday()>=5 else 'weekday')
            evidence.append(dict(id=digest(eid,pred,val,typ),user_id=o.user_id,episode_id=eid,predicate=pred,value=json.loads(val),memory_type=typ,source_class=c.source_class,polarity=c.polarity,quality=q,q_imputed=any(x is None for x in qs),coverage=cov,context=ctx,observed_at=observed,raw_reference=o.raw_reference or o.event_id,source_event_ids=sorted({x.event_id for x,_ in pairs}),missing_signals=sorted({k for x,_ in pairs for k in x.unavailable}),consent_scope=o.consent_scope,sensitivity=o.sensitivity,supersede=c.supersede))
        result.append(dict(id=eid,user_id=first.user_id,scope=first.consent_scope,sensitivity=first.sensitivity,observed_at=start(first),event_ids=[o.event_id for o in group],window_count=len(group),text='\n'.join(dict.fromkeys(o.text for o in group if o.text)),evidence=evidence))
    return sorted(result,key=lambda e:(e['observed_at'].isoformat() if e['observed_at'] else '',e['id']))
