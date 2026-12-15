"""Optional Streamlit HTTP client. No SQLite/Qdrant opens here."""
import os,json,httpx
import streamlit as st
os.environ['STREAMLIT_BROWSER_GATHER_USAGE_STATS']='false'
st.set_page_config(page_title='PRISM Memory',layout='wide')
st.title('PRISM Memory — Worklet 2')
st.caption('Offline prototype; memory does not authorize actions.')
base=st.sidebar.text_input('API','http://127.0.0.1:8000');token=st.sidebar.text_input('Local access token',type='password');user=st.sidebar.text_input('User','demo-persona');page=st.sidebar.radio('View',['Live ingest','Memory explorer','Timeline & evidence','Retrieval trace','Feedback & questions','Benchmarks'])
def api(path,method='GET',data=None):
    import uuid
    r=httpx.request(method,base+path,headers={'Authorization':'Bearer '+token,'Idempotency-Key':str(uuid.uuid4())},json=data,timeout=30);r.raise_for_status();return r.json()
if not token:st.info('Paste the demo token printed by prism demo.');st.stop()
try:
    if page=='Live ingest':st.json(api('/v1/demo/story'))
    elif page in ('Memory explorer','Timeline & evidence'):
        bs=api('/v1/beliefs')['memories'];st.dataframe(bs,use_container_width=True)
        if bs:
            id=st.selectbox('Memory reference',[b['id'] for b in bs]);st.json(api('/v1/memories/'+id+'/why'))
    elif page=='Retrieval trace':
        q=st.text_input('Query','decline_meeting_calls');ctx=st.text_input('Context JSON','{"place":"office"}')
        if st.button('Retrieve'):st.json(api('/v1/context/query','POST',{'user_id':user,'query':q,'context':json.loads(ctx),'k':5}))
    elif page=='Feedback & questions':st.json(api('/v1/questions'))
    else:
        for run in api('/v1/demo/benchmarks')['runs']:
            st.subheader(run['run_id']);st.caption(run['scope']);st.dataframe(run['metrics']);st.json(run['comparison']);st.json(run['not_run'])
except Exception as e:st.error(str(e))
