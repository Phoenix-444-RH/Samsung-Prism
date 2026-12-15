"""Downstream client example. Memory output never authorizes an action."""
import os,httpx,uuid
base=os.getenv('PRISM_API_URL','http://127.0.0.1:8000')
headers={'Authorization':'Bearer '+os.environ['PRISM_TOKEN'],'X-Correlation-ID':str(uuid.uuid4())}
response=httpx.post(base+'/v1/context/query',headers=headers,json={'user_id':os.getenv('PRISM_USER','demo-persona'),'query':'decline_meeting_calls','context':{'activity':'meeting','place':'office'},'k':5},timeout=10)
response.raise_for_status();data=response.json();assert data['authorization']=='not_determined_by_memory';print(data)
