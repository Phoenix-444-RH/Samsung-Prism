from collections import defaultdict
from datetime import datetime,timezone
from prism_memory.ledger.episodes import canonical,digest
from prism_memory.beliefs.math import confidence,compare
SENSITIVE_TYPES={'relationship','value','policy'}
def date(e):return e['observed_at'].date().isoformat() if e['observed_at'] else None
def project(episodes,at=None):
    series=defaultdict(list); registry=defaultdict(set); questions=[]; audit=[]; beliefs=[]
    for ep in episodes:
        for e in ep['evidence']:
            if at and e['observed_at'] and e['observed_at']>at:continue
            if e['source_class']=='llm_inferred':continue
            key=(e['user_id'],e['consent_scope'],e['sensitivity'],e['predicate'],canonical(e['value']),e['memory_type'])
            series[key].append(e); registry[(e['user_id'],e['predicate'])].add(e['episode_id'])
    for key,es in sorted(series.items()):
        user,scope,sensitivity,predicate,value,typ=key
        es=sorted(es,key=lambda e:e['observed_at'] or datetime.min.replace(tzinfo=timezone.utc))
        asof=at or max((e['observed_at'] for e in es if e['observed_at']),default=None)
        def make(items,ctx=None,status=None,until=None):
            a,b,c=confidence(items,at=asof); sources={e['source_class'] for e in items}; assertion=1 if c>=.5 else -1; supports=[e for e in items if e['polarity']==assertion]; correction=any(e['source_class']=='user_correction' and e['polarity']==-1 for e in items)
            explicit=any(e['source_class'] in ('explicit_user','user_correction') and e['polarity']==assertion for e in items)
            eligible=len({e['episode_id'] for e in supports})>=3 and len({date(e) for e in supports if date(e)})>=2 and max(c,1-c)>=.70 and any(e['source_class']=='user_action' for e in supports)
            sensitive=typ in SENSITIVE_TYPES or predicate.startswith(('health.','health_','medical.'))
            if correction: st='retracted'
            elif status:st=status
            elif explicit or (eligible and not sensitive):st='active'
            elif .35<=c<=.65 and any(e['polarity']==-1 for e in items):st='contested'
            else:st='candidate'
            times=[e['observed_at'] for e in items if e['observed_at']]
            if typ=='working' and times and asof and (asof-max(times)).total_seconds()>7200:st='expired'
            mid=digest('belief',key,items[0]['id'],ctx or {})
            approval='approved' if st in ('active','superseded','expired') and (explicit or eligible) else ('rejected' if st=='retracted' else 'pending')
            return dict(id=mid,user_id=user,subject=user,predicate=predicate,value=items[0]['value'],memory_type=typ,context_scope=ctx or {},alpha=a,beta=b,confidence=c,asserted_polarity=assertion,assertion_confidence=max(c,1-c),epistemic_status=st,approval_status=approval,valid_from=min(times).isoformat() if times else None,valid_to=until.isoformat() if until else None,recorded_at=None,superseded_by=None,evidence_ids=[e['id'] for e in items],supporting_evidence_ids=[e['id'] for e in supports],contradicting_evidence_ids=[e['id'] for e in items if e['polarity']!=assertion],exceptions=[],sensitivity=sensitivity,access_scopes=[scope],scope=scope,schema_version='1.0',statement=f'{predicate}: {"not " if assertion==-1 else ""}{items[0]["value"]}',registry_status='active' if len(registry[(user,predicate)])>=3 or explicit else 'proposed')
        # Explicit retraction remains terminal for that value until another authenticated positive correction/statement.
        last_retract=max((i for i,e in enumerate(es) if e['source_class']=='user_correction' and e['polarity']==-1),default=-1)
        last_confirm=max((i for i,e in enumerate(es) if e['source_class'] in ('explicit_user','user_correction') and e['polarity']==1),default=-1)
        if last_retract>=0 and last_confirm<=last_retract:
            b=make(es[:last_retract+1],status='retracted'); beliefs.append(b)
            if len(es)>last_retract+1:
                candidate=make(es[last_retract+1:],status='candidate');candidate['approval_status']='pending';beliefs.append(candidate)
                questions.append({'user_id':user,'scope':scope,'sensitivity':sensitivity,'memory_id':candidate['id'],'question':f'Confirm renewed evidence for {predicate}?'})
            audit.append({'memory_id':b['id'],'decision':'RETRACT','evidence_ids':b['evidence_ids']});continue
        if last_retract>=0 and last_confirm>last_retract:
            beliefs.append(make(es[:last_retract+1],status='retracted'));es=es[last_confirm:]
        supersede=max((i for i,e in enumerate(es) if e['supersede'] and e['source_class']=='explicit_user'),default=-1)
        if supersede>0:
            old=make(es[:supersede],status='superseded',until=es[supersede]['observed_at']); beliefs.append(old);es=es[supersede:]
        comparison=compare([int(e['polarity']==1) for e in es],[e['context'] for e in es])
        decision=comparison['decision']; out=[]
        if decision=='changed' and comparison['split']:
            i=comparison['split']; old=make(es[:i],status='superseded',until=es[i]['observed_at']); new=make(es[i:]);old['superseded_by']=new['id'];out=[old,new]
        elif decision=='conditional':
            attr=comparison['attribute']; levels=sorted({e['context'][attr] for e in es});out=[make([e for e in es if e['context'][attr]==v],{attr:v}) for v in levels]
            for b in out:b['exceptions']=[{'memory_id':other['id'],'context':other['context_scope']} for other in out if other!=b]
        else:
            out=[make(es,status='contested' if decision=='contested' else None)]
            if decision=='contested':questions.append({'user_id':user,'scope':scope,'sensitivity':sensitivity,'memory_id':out[0]['id'],'question':f'Did {predicate} change, or does it depend on context?'})
        beliefs.extend(out)
        for b in out:audit.append({'memory_id':b['id'],'decision':{'changed':'SUPERSEDE','conditional':'SPLIT_CONTEXT','contested':'ASK_USER','keep':'REINFORCE' if len(es)>1 else 'ADD'}[decision],'test':comparison,'evidence_ids':b['evidence_ids']})
    return beliefs,questions,audit
