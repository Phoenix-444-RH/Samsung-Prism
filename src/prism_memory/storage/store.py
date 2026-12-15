from __future__ import annotations
import sqlite3,json,threading
from datetime import datetime,timezone
from pathlib import Path
from prism_memory.schema.models import Observation
from prism_memory.ledger.episodes import episodes,canonical,digest
from prism_memory.beliefs.engine import project

def now():return datetime.now(timezone.utc).isoformat()
def encode(x):return canonical(x)
class Store:
    def __init__(self,path):
        self.path=str(path);self.lock=threading.RLock();self.db=sqlite3.connect(self.path,check_same_thread=False);self.db.row_factory=sqlite3.Row
        self.db.executescript('''PRAGMA journal_mode=WAL; PRAGMA foreign_keys=ON; PRAGMA secure_delete=ON;
        CREATE TABLE IF NOT EXISTS events(user_id TEXT,event_id TEXT,scope TEXT,sensitivity TEXT,recorded_at TEXT,payload TEXT,PRIMARY KEY(user_id,event_id));
        CREATE TABLE IF NOT EXISTS idempotency(user_id TEXT,key TEXT,hash TEXT,PRIMARY KEY(user_id,key));
        CREATE TABLE IF NOT EXISTS episodes(id TEXT PRIMARY KEY,user_id TEXT,scope TEXT,sensitivity TEXT,payload TEXT);
        CREATE TABLE IF NOT EXISTS evidence(id TEXT PRIMARY KEY,user_id TEXT,scope TEXT,sensitivity TEXT,payload TEXT);
        CREATE TABLE IF NOT EXISTS beliefs(id TEXT PRIMARY KEY,user_id TEXT,scope TEXT,sensitivity TEXT,status TEXT,approval TEXT,payload TEXT);
        CREATE VIRTUAL TABLE IF NOT EXISTS search USING fts5(id UNINDEXED,user_id UNINDEXED,scope UNINDEXED,sensitivity UNINDEXED,text);
        CREATE TABLE IF NOT EXISTS approvals(user_id TEXT,id TEXT,approved INTEGER,PRIMARY KEY(user_id,id));
        CREATE TABLE IF NOT EXISTS policies(user_id TEXT,id TEXT,scope TEXT,text TEXT,PRIMARY KEY(user_id,id));
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,user_id TEXT,correlation TEXT,at TEXT,action TEXT,payload TEXT);
        CREATE TABLE IF NOT EXISTS questions(user_id TEXT,scope TEXT,sensitivity TEXT,payload TEXT);
        CREATE TABLE IF NOT EXISTS erased_events(user_id TEXT,event_hash TEXT,PRIMARY KEY(user_id,event_hash));
        CREATE TABLE IF NOT EXISTS tombstones(user_id TEXT,id TEXT,erased_at TEXT,PRIMARY KEY(user_id,id));
        CREATE TABLE IF NOT EXISTS outbox(id TEXT PRIMARY KEY,user_id TEXT,action TEXT);
        CREATE TABLE IF NOT EXISTS quarantine(id TEXT PRIMARY KEY,user_id TEXT,scope TEXT,reason TEXT);
        CREATE INDEX IF NOT EXISTS events_user ON events(user_id,scope,sensitivity);
        CREATE INDEX IF NOT EXISTS beliefs_user ON beliefs(user_id,scope,sensitivity,status,approval);''')
        self.db.commit()
    def close(self):self.db.close()
    def log(self,user,correlation,action,payload):self.db.execute('INSERT INTO audit(user_id,correlation,at,action,payload) VALUES(?,?,?,?,?)',(user,correlation,now(),action,encode(payload)))
    def _write(self,o,key):
        payload=encode(o.model_dump(mode='json')); h=digest(payload)
        if self.db.execute('SELECT 1 FROM erased_events WHERE user_id=? AND event_hash=?',(o.user_id,digest(o.event_id))).fetchone():raise PermissionError('erased event cannot be replayed')
        old=self.db.execute('SELECT hash FROM idempotency WHERE user_id=? AND key=?',(o.user_id,key)).fetchone()
        if old:
            if old[0]!=h:raise ValueError('idempotency key reused with different payload')
            return False
        existing=self.db.execute('SELECT payload FROM events WHERE user_id=? AND event_id=?',(o.user_id,o.event_id)).fetchone()
        if existing and existing[0]!=payload:raise ValueError('event ID reused with different payload')
        self.db.execute('INSERT INTO idempotency VALUES(?,?,?)',(o.user_id,key,h))
        if existing:return False
        self.db.execute('INSERT INTO events VALUES(?,?,?,?,?,?)',(o.user_id,o.event_id,o.consent_scope,o.sensitivity,now(),payload));return True
    def ingest(self,obs,key,correlation='local'):
        if not obs.consent:raise PermissionError('consent required')
        with self.lock,self.db:
            changed=self._write(obs,key)
            if changed:
                preds={c.predicate for c in obs.claims}
                if preds and not any(c.supersede or (c.source_class=='user_correction') for c in obs.claims):
                    self.rebuild_predicates(obs.user_id,preds)
                else:
                    self.rebuild(obs.user_id)
                self.log(obs.user_id,correlation,'INGEST',{'event_id':obs.event_id})
        return changed
    def batch(self,observations):
        users=set()
        with self.lock,self.db:
            for o in observations:
                if not o.consent:continue
                if self._write(o,o.event_id):users.add(o.user_id)
            for u in sorted(users):self.rebuild(u)
    def get_events(self,user,scopes=None,sensitivities=None,recorded_as_of=None):
        cond=['user_id=?'];args=[user]
        for col,vals in [('scope',scopes),('sensitivity',sensitivities)]:
            if vals is not None:
                if not vals:return []
                cond.append(col+' IN ('+','.join('?' for _ in vals)+')');args.extend(vals)
        if recorded_as_of:cond.append('recorded_at<=?');args.append(recorded_as_of.isoformat())
        return [Observation.model_validate_json(r[0]) for r in self.db.execute('SELECT payload FROM events WHERE '+' AND '.join(cond),args)]
    def rebuild(self,user):
        eps=episodes(self.get_events(user));bs,qs,au=project(eps)
        for table in ('episodes','evidence','beliefs','search','questions','outbox'):self.db.execute(f'DELETE FROM {table} WHERE user_id=?',(user,))
        for ep in eps:
            self.db.execute('INSERT INTO episodes VALUES(?,?,?,?,?)',(ep['id'],user,ep['scope'],ep['sensitivity'],encode(ep)))
            for e in ep['evidence']:self.db.execute('INSERT INTO evidence VALUES(?,?,?,?,?)',(e['id'],user,ep['scope'],ep['sensitivity'],encode(e)))
        timestamps={r['event_id']:r['recorded_at'] for r in self.db.execute('SELECT event_id,recorded_at FROM events WHERE user_id=?',(user,))}
        evmap={e['id']:e for ep in eps for e in ep['evidence']}
        for b in bs:
            times=[timestamps[eid] for e in b['evidence_ids'] for eid in evmap[e]['source_event_ids'] if eid in timestamps];b['recorded_at']=max(times,default=None)
            appr=self.db.execute('SELECT approved FROM approvals WHERE user_id=? AND id=?',(user,b['id'])).fetchone()
            if appr and b['epistemic_status'] not in ('retracted','expired','superseded'):
                b['approval_status']='approved' if appr[0] else 'rejected'
                if appr[0] and b['epistemic_status']=='candidate':b['epistemic_status']='active'
            self.db.execute('INSERT INTO beliefs VALUES(?,?,?,?,?,?,?)',(b['id'],user,b['scope'],b['sensitivity'],b['epistemic_status'],b['approval_status'],encode(b)))
            self.db.execute('INSERT INTO search VALUES(?,?,?,?,?)',(b['id'],user,b['scope'],b['sensitivity'],b['statement']+' '+encode(b['context_scope'])))
            self.db.execute('INSERT INTO outbox VALUES(?,?,?)',(b['id'],user,'upsert'))
        for q in qs:self.db.execute('INSERT INTO questions VALUES(?,?,?,?)',(user,q['scope'],q['sensitivity'],encode(q)))
        for a in au:self.log(user,'projection','DECIDE',a)
    def rebuild_predicates(self,user,predicates):
        """Incrementally rebuild only the affected predicates while leaving raw events and other topics untouched."""
        all_events=self.get_events(user)
        affected_events=[o for o in all_events if any(c.predicate in predicates for c in o.claims)]
        if not affected_events:return
        eps=episodes(affected_events);bs,qs,au=project(eps)
        bs=[b for b in bs if b['predicate'] in predicates]
        old_ids=[r[0] for r in self.db.execute('SELECT id,payload FROM beliefs WHERE user_id=?',(user,)) if json.loads(r[1]).get('predicate') in predicates]
        for bid in old_ids:
            self.db.execute('DELETE FROM beliefs WHERE user_id=? AND id=?',(user,bid))
            self.db.execute('DELETE FROM search WHERE user_id=? AND id=?',(user,bid))
            self.db.execute('DELETE FROM outbox WHERE user_id=? AND id=?',(user,bid))
        timestamps={r['event_id']:r['recorded_at'] for r in self.db.execute('SELECT event_id,recorded_at FROM events WHERE user_id=?',(user,))}
        evmap={e['id']:e for ep in eps for e in ep['evidence']}
        for ep in eps:
            self.db.execute('INSERT OR REPLACE INTO episodes VALUES(?,?,?,?,?)',(ep['id'],user,ep['scope'],ep['sensitivity'],encode(ep)))
            for e in ep['evidence']:
                if e['predicate'] in predicates:
                    self.db.execute('INSERT OR REPLACE INTO evidence VALUES(?,?,?,?,?)',(e['id'],user,ep['scope'],ep['sensitivity'],encode(e)))
        for b in bs:
            times=[timestamps[eid] for e in b['evidence_ids'] for eid in evmap[e]['source_event_ids'] if eid in timestamps];b['recorded_at']=max(times,default=None)
            appr=self.db.execute('SELECT approved FROM approvals WHERE user_id=? AND id=?',(user,b['id'])).fetchone()
            if appr and b['epistemic_status'] not in ('retracted','expired','superseded'):
                b['approval_status']='approved' if appr[0] else 'rejected'
                if appr[0] and b['epistemic_status']=='candidate':b['epistemic_status']='active'
            self.db.execute('INSERT OR REPLACE INTO beliefs VALUES(?,?,?,?,?,?,?)',(b['id'],user,b['scope'],b['sensitivity'],b['epistemic_status'],b['approval_status'],encode(b)))
            self.db.execute('INSERT OR REPLACE INTO search VALUES(?,?,?,?,?)',(b['id'],user,b['scope'],b['sensitivity'],b['statement']+' '+encode(b['context_scope'])))
            self.db.execute('INSERT OR REPLACE INTO outbox VALUES(?,?,?)',(b['id'],user,'upsert'))
        for q in qs:
            if q.get('memory_id') in {b['id'] for b in bs}:
                self.db.execute('INSERT INTO questions VALUES(?,?,?,?)',(user,q['scope'],q['sensitivity'],encode(q)))
        for a in au:
            if a.get('memory_id') in {b['id'] for b in bs}:
                self.log(user,'projection','DECIDE',a)
    def scoped(self,table,user,scopes,sensitivities,extra='',args=()):
        if table not in ('beliefs','episodes','evidence','questions'):raise ValueError('invalid table')
        if not scopes or not sensitivities:return []
        where='user_id=? AND scope IN ('+','.join('?' for _ in scopes)+') AND sensitivity IN ('+','.join('?' for _ in sensitivities)+')'
        return [json.loads(r[0]) for r in self.db.execute(f'SELECT payload FROM {table} WHERE {where} '+extra,[user,*scopes,*sensitivities,*args])]
    def lookup(self,table,id,user,scopes,sensitivities):
        rows=self.scoped(table,user,scopes,sensitivities,'AND id=?',(id,));return rows[0] if rows else None
    def approve(self,user,id,approved):
        with self.lock,self.db:
            self.db.execute('INSERT OR REPLACE INTO approvals VALUES(?,?,?)',(user,id,int(approved)));self.rebuild(user)
    def erase(self,user,b):
        # Erase the original supporting event content as well as derived projection, indexes and audit payloads.
        # Entire source events are removed conservatively; this may remove other facts from those events.
        with self.lock,self.db:
            evidence=self.scoped('evidence',user,[b['scope']],[b['sensitivity']]);ids=set(b['evidence_ids']);events={eid for e in evidence if e['id'] in ids for eid in e['source_event_ids']}
            for eid in events:
                self.db.execute('INSERT OR IGNORE INTO erased_events VALUES(?,?)',(user,digest(eid)))
                self.db.execute('DELETE FROM events WHERE user_id=? AND event_id=?',(user,eid))
            # Hash-only idempotency records are intentionally retained to block replays. No content is stored there.
            # Scrub only audit entries tied to the erased memory or its source events; preserve unrelated audit history.
            targets={b['id'],*events,*ids}
            audit_rows=self.db.execute('SELECT id,payload FROM audit WHERE user_id=?',(user,)).fetchall()
            for row in audit_rows:
                if any(t in row['payload'] for t in targets):
                    self.db.execute('DELETE FROM audit WHERE id=?',(row['id'],))
            self.db.execute('DELETE FROM approvals WHERE user_id=? AND id=?',(user,b['id']));self.db.execute('INSERT OR IGNORE INTO tombstones VALUES(?,?,?)',(user,b['id'],now()));self.rebuild(user)
        self.db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    def policy_put(self,p):
        with self.lock,self.db:self.db.execute('INSERT OR REPLACE INTO policies VALUES(?,?,?,?)',(p.user_id,p.policy_id,p.scope,p.text))
    def policies(self,user,scopes):
        if not scopes:return []
        return [dict(r) for r in self.db.execute('SELECT id,scope,text FROM policies WHERE user_id=? AND scope IN ('+','.join('?' for _ in scopes)+')',[user,*scopes])]
