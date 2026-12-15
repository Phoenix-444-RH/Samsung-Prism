from datetime import datetime,timezone,timedelta
import random
import numpy as np
import pytest
from prism_memory.beliefs.math import confidence,compare
from prism_memory.ledger.episodes import episodes
from prism_memory.schema.models import Observation,Claim
from prism_memory.ingest.worklet1_adapter import adapt
from prism_memory.storage.store import Store
D=datetime(2026,12,1,9,tzinfo=timezone.utc)
def obs(i=0,**kw):
    v=dict(event_id=f'e{i}',user_id='u',recording_id='r',media_start_s=i*30,duration_s=30,recording_start=D,activity='meeting',place='office',quality=.67,consent=True,claims=[Claim(predicate='meeting_calls',value='decline',source_class='user_action',quality=.67)])
    v.update(kw);return Observation(**v)
def evidence(source,quality,polarity=1):return dict(source_class=source,quality=quality,coverage=1,polarity=polarity)
def test_exact_confidence():
    assert confidence([evidence('user_action',.9)]*3+[evidence('explicit_user',1)],False)==pytest.approx((11.7,1,.92125984))
    assert confidence([evidence('user_action',.67)],False)==pytest.approx((1.67,1,.62546816))
    assert confidence([evidence('user_action',.9)]*4+[evidence('user_correction',1,-1)],False)==pytest.approx((4.6,11,.29487179))
@pytest.mark.parametrize('y,place,want,decision',[
('111111000000','010101010101',[.025,.960,.015],'changed'),('101010101010','010101010101',[.004,.003,.993],'conditional'),('111111111111','010101010101',[.633,.199,.168],'keep'),('111111110111','010101010101',[.486,.257,.258],'keep'),('111111000000','000000111111',[.004,.135,.861],'contested')])
def test_vectors(y,place,want,decision):
    got=compare(list(map(int,y)),[{'place':p} for p in place],['place']);assert list(got['posterior'].values())==pytest.approx(want,abs=.001);assert got['decision']==decision

def test_episode_120():
    ep=episodes([obs(i) for i in range(120)]);assert len(ep)==1 and ep[0]['window_count']==120;assert len(ep[0]['evidence'])==1
    assert confidence(ep[0]['evidence'],False)==pytest.approx((1.67,1,.62546816))
def test_media_time():
    ep=episodes([obs(recording_start=None,context={'weekday':'weekday','part_of_day':'morning'})])[0];assert ep['observed_at'] is None;assert 'part_of_day' not in ep['evidence'][0]['context']
def test_face_identity():
    with pytest.raises(ValueError):adapt(obs().model_dump(mode='json')|{'claims':[{'predicate':'face_identity','value':'Alice'}]})
def test_bystander():
    with pytest.raises(ValueError):adapt(obs().model_dump(mode='json')|{'claims':[{'predicate':'permission','value':'send','memory_type':'policy','source_class':'ambient_speech'}]})
def test_missing():
    o=obs(quality=.95,unavailable={'mic':'denied'},signals={'mic':1});assert o.signals['mic'] is None and o.quality==.67
    assert episodes([o])[0]['evidence'][0]['missing_signals']==['mic']
def test_partial():assert episodes([obs(duration_s=8.41)])[0]['evidence'][0]['coverage']==pytest.approx(8.41/30)
def test_expression():
    with pytest.raises(ValueError):adapt(obs().model_dump(mode='json')|{'claims':[{'predicate':'emotion','value':'sad'}]})
def test_replay(tmp_path):
    a=Store(tmp_path/'a.sqlite');b=Store(tmp_path/'b.sqlite');events=[obs(i) for i in range(5)];a.batch(events);b.batch(events[::-1]+[events[0]]);get=lambda s: [{k:v for k,v in x.items() if k!='recorded_at'} for x in s.scoped('beliefs','u',['general'],['general'])];assert get(a)==get(b);assert len(a.get_events('u'))==len(b.get_events('u'))==5;a.close();b.close()
def test_conflicting_idempotency(tmp_path):
    s=Store(tmp_path/'a.sqlite');assert s.ingest(obs(),'x');assert not s.ingest(obs(),'x');
    with pytest.raises(ValueError):s.ingest(obs(1),'x')
    s.close()
def test_property_simulation():
    rng=np.random.default_rng(7301);correct={};confident={}
    for cls in ('stable','changed','conditional'):
        hits=errs=0
        for _ in range(1000):
            attrs=rng.integers(0,2,12); other=rng.integers(0,3,(2,12));ctx=[{'place':str(a),'activity':str(b),'counterpart':str(c)} for a,b,c in zip(attrs,*other)]
            if cls=='stable':y=np.ones(12,dtype=int)
            elif cls=='changed':y=np.array([1]*6+[0]*6)
            else:y=attrs.copy()
            y=np.where(rng.random(12)<.1,1-y,y);p=compare(y.tolist(),ctx)['posterior'];top=max(p,key=p.get);hits+=top==cls;errs+=top!=cls and p[top]>=.8
        correct[cls]=hits/1000;confident[cls]=errs/1000
    print('Simulation',correct,confident)
    assert min(correct.values())>=.75 and max(confident.values())<=.02
