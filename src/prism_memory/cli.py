from __future__ import annotations
import json,os,sys,sqlite3,platform,subprocess,shutil,importlib.metadata as metadata
from pathlib import Path
from datetime import datetime,timezone
import typer
app=typer.Typer(no_args_is_help=True)
ROOT=Path(__file__).resolve().parents[2]
@app.command()
def doctor():
    from prism_memory.llm.client import Client
    d={'python':sys.version,'platform':platform.platform(),'sqlite':sqlite3.sqlite_version,'disk_free':shutil.disk_usage(ROOT).free,'cpu_count':os.cpu_count(),'packages':{}}
    try:
        db=sqlite3.connect(':memory:');db.execute('CREATE VIRTUAL TABLE f USING fts5(t)');d['fts5']=True;db.close()
    except sqlite3.Error:d['fts5']=False
    for p in ['fastapi','pydantic','protobuf','langgraph','qdrant-client','sentence-transformers','streamlit','hypothesis','torch']:
        try:d['packages'][p]=metadata.version(p)
        except metadata.PackageNotFoundError:d['packages'][p]=None
    try:
        import torch;d['gpu']=torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU only'
    except ImportError:d['gpu']='unknown'
    try:d['ram_bytes']=os.sysconf('SC_PAGE_SIZE')*os.sysconf('SC_PHYS_PAGES')
    except (AttributeError,ValueError):d['ram_bytes']='not detected'
    try:d['llm_json']=Client().chat([{'role':'user','content':'Return JSON {"ok":true}'}]);d['llm']='reachable'
    except Exception as e:d['llm']='WARNING: '+str(e)
    typer.echo(json.dumps(d,indent=2));return
@app.command()
def serve(port:int=8000,db:Path=Path('runtime/prism.sqlite')):
    import uvicorn
    from prism_memory.api.app import create_app
    os.environ['PRISM_DB']=str(db)
    if not os.environ.get('PRISM_CLIENT_TOKENS'):typer.echo('WARNING: set PRISM_CLIENT_TOKENS to authenticate; no default production tokens')
    uvicorn.run(create_app(),host='127.0.0.1',port=port,workers=1)
@app.command()
def demo(check:bool=typer.Option(False,'--check'),port:int=8000):
    import uvicorn
    from prism_memory.demo import replay,demo_tokens
    from prism_memory.storage.store import Store
    from prism_memory.api.app import create_app
    token,reader=demo_tokens();store=Store(':memory:');api=create_app(store);story=replay(store,api,token)
    if check:typer.echo(json.dumps(story,indent=2));store.close();return
    # Fresh ephemeral demo store; never modifies the production database.
    api.state.demo_story=story
    typer.echo(f'Demo replay passed ({len(story)} stages). Dashboard: http://127.0.0.1:{port}/demo\nOwner token (local demo only): {token}\nReader token: {reader}')
    uvicorn.run(api,host='127.0.0.1',port=port,workers=1)
@app.command()
def seed(db:Path=Path('runtime/prism.sqlite')):
    from prism_memory.storage.store import Store
    from prism_memory.schema.models import Observation
    db.parent.mkdir(parents=True,exist_ok=True);s=Store(db);data=json.loads((ROOT/'data/dev.json').read_text(encoding='utf-8'))
    for p in data['personas']:s.batch([Observation.model_validate(e) for e in p['events']])
    s.close();typer.echo('Seeded synthetic development personas only')
@app.command()
def reindex(db:Path=Path('runtime/prism.sqlite')):
    from prism_memory.storage.store import Store
    s=Store(db)
    with s.lock,s.db:
        for u in list(s.db.execute('SELECT DISTINCT user_id FROM events')):s.rebuild(u[0])
    s.close();typer.echo('SQLite projection and FTS rebuilt; Qdrant not available in offline build')
@app.command('make-dataset')
def make_dataset():
    from prism_memory.eval.dataset import write
    typer.echo(json.dumps(write(),indent=2))
@app.command()
def bench(tier:str='offline',split:str='test'):
    from prism_memory.eval.runner import run
    if split not in ('dev','test'):raise typer.BadParameter('dev or test')
    try:
        p,o=run(split,tier);typer.echo(str(p));typer.echo(json.dumps(o['comparison'],indent=2))
    except Exception as e:typer.echo(f'NOT RUN: {e}',err=True);raise typer.Exit(2)
@app.command()
def report():
    from prism_memory.eval.report import generate
    typer.echo(str(generate()))
@app.command()
def test():
    raise typer.Exit(subprocess.call([sys.executable,'-m','pytest','-q',str(ROOT/'tests')],cwd=ROOT))
if __name__=='__main__':app()
