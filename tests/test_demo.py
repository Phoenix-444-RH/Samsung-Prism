from prism_memory.demo import replay,demo_tokens
from prism_memory.storage.store import Store
from prism_memory.api.app import create_app,parse_proto
from google.protobuf.struct_pb2 import Struct
from google.protobuf.internal.encoder import _VarintBytes

def test_replay_story_twice(monkeypatch):
    results=[]
    for _ in range(2):
        token,_=demo_tokens();s=Store(':memory:');results.append(replay(s,create_app(s),token));s.close()
    assert results[0]==results[1]

def test_provisional_protobuf():
    x=Struct();x.update({'event_id':'x','user_id':'u','duration_s':30,'signals':{'audio':None}});v=x.SerializeToString();data=b'\x0a'+_VarintBytes(len(v))+v;assert parse_proto(data)['signals']['audio'] is None
