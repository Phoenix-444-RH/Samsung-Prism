import json
import pytest
from fastapi.testclient import TestClient
from prism_memory.api.app import create_app
from prism_memory.storage.store import Store
from prism_memory import workbench as wb

@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("PRISM_CLIENT_TOKENS",json.dumps({
        "owner":{"user_id":"demo-persona","role":"owner","scopes":["general","private"],"sensitivities":["general","private","sensitive"]},
        "reader":{"user_id":"demo-persona","role":"reader","scopes":["general"],"sensitivities":["general"]}}))
    monkeypatch.delenv("GEMINI_API_KEY",raising=False)
    monkeypatch.delenv("PRISM_GEMINI_ENABLED",raising=False)
    store=Store(":memory:")
    with TestClient(create_app(store)) as c:
        yield c
    store.close()

def h(token="owner", key="snapshot"):
    return {"Authorization":"Bearer "+token,"Idempotency-Key":key}

def snapshot(**changes):
    o={"event_id":"edit-1","user_id":"demo-persona","recording_id":"edit-1","media_start_s":0,
       "duration_s":30,"recording_start":"2026-12-15T10:00:00Z","activity":"meeting","place":"office",
       "quality":0.95,"consent":True,"signals":{"audio":"speech"},"unavailable":{"audio":"denied"},
       "claims":[{"predicate":"decline_meeting_calls","value":"yes","source_class":"user_action","quality":0.9}]}
    o.update(changes)
    return o

def test_preview_no_write_and_commit(client):
    body={"snapshot":snapshot(),"question":"decline_meeting_calls","include_candidates":True}
    r=client.post("/v1/workbench/validate",json=body,headers=h())
    assert r.status_code==200,r.text
    assert r.json()["normalized_snapshot"]["quality"]==0.67
    assert r.json()["normalized_snapshot"]["signals"]["audio"] is None
    assert not client.get("/v1/beliefs",headers=h()).json()["memories"]
    r=client.post("/v1/workbench/run",json=body,headers=h())
    assert r.status_code==200,r.text
    j=r.json()
    assert j["ingested"] and j["context"]["memories"]
    assert j["assessment"]["review_state"]=="review_candidates"
    assert j["authorization"]==wb.AUTHORIZATION
    assert j["model_assistance"]["state"]=="not_requested"
    r=client.post("/v1/workbench/run",json=body,headers=h())
    assert r.status_code==200 and not r.json()["ingested"]
    assert r.json()["model_assistance"]["state"]=="skipped_duplicate"
    changed={"snapshot":snapshot(place="home")}
    assert client.post("/v1/workbench/run",json=changed,headers=h()).status_code==422

@pytest.mark.parametrize("changes,code",[
    ({"user_id":"other"},403),({"consent":False},403),({"duration_s":31},422),
    ({"channel":"authenticated_user"},422),({"unknown_field":1},422),
    ({"claims":[{"predicate":"bad","value":True,"source_class":"explicit_user"}]},422),
    ({"claims":[{"predicate":"bad","value":True,"memory_type":"policy","source_class":"ambient_speech"}]},422),
    ({"claims":[None]},422)])
def test_invalid(client,changes,code):
    assert client.post("/v1/workbench/run",json={"snapshot":snapshot(**changes)},headers=h()).status_code==code

def test_auth(client):
    assert client.get("/v1/workbench/status").status_code==401
    assert client.get("/v1/workbench/status",headers=h("reader")).status_code==403
    assert not client.get("/v1/workbench/status",headers=h()).json()["gemini"]["enabled"]

def test_no_key_falls_back(client):
    r=client.post("/v1/workbench/reason",json={"user_id":"demo-persona","question":"meeting","allow_external":True},headers=h())
    assert r.status_code==200,r.text
    assert r.json()["model_assistance"]["state"]=="unavailable"
    assert r.json()["assessment"]["review_state"]=="insufficient_evidence"

def test_provider_evidence_validation(client,monkeypatch):
    monkeypatch.setattr(wb,"gemini_json",lambda *a:{"summary":"Unverified","cited_memory_ids":["fake"],"uncertainties":[],"review_questions":[]})
    r=client.post("/v1/workbench/reason",json={"user_id":"demo-persona","question":"meeting","allow_external":True},headers=h())
    assert r.status_code==200 and r.json()["model_assistance"]["state"]=="invalid_output"
    monkeypatch.setattr(wb,"gemini_json",lambda *a:{"summary":"No evidence","cited_memory_ids":[],"uncertainties":["No evidence"],"review_questions":[]})
    r=client.post("/v1/workbench/reason",json={"user_id":"demo-persona","question":"meeting","allow_external":True},headers=h())
    assert r.json()["model_assistance"]["state"]=="completed"

def test_extraction_review_only(client,monkeypatch):
    source="I prefer tea."
    monkeypatch.setattr(wb,"gemini_json",lambda *a:{"claims":[{"predicate":"drink","value":"tea","memory_type":"preference","quote":source}]})
    payload={"user_id":"demo-persona","text":source,"allow_external":True}
    r=client.post("/v1/workbench/extract",json=payload,headers=h())
    assert r.status_code==200 and r.json()["requires_user_review"]
    assert not client.get("/v1/beliefs",headers=h()).json()["memories"]
    assert client.post("/v1/workbench/extract",json={**payload,"allow_external":False},headers=h()).status_code==403

def test_no_private_memory_sent(client,monkeypatch):
    for scope in ["general","private"]:
        text="I prefer tea."
        r=client.post("/v1/ingest/message",headers=h(key=scope),json={"user_id":"demo-persona","event_id":scope,"text":text,"occurred_at":"2026-12-15T10:00:00Z","consent":True,"consent_scope":scope,"claims":[{"predicate":"drink","value":"tea","quote":text,"memory_type":"preference"}]})
        assert r.status_code==200,r.text
    def model(instruction,data,schema):
        assert data["memories"]
        assert len(data["memories"])==1
        return {"summary":"Evidence exists","cited_memory_ids":[data["memories"][0]["id"]]}
    monkeypatch.setattr(wb,"gemini_json",model)
    r=client.post("/v1/workbench/reason",json={"user_id":"demo-persona","question":"drink tea","allow_external":True},headers=h())
    assert r.status_code==200 and r.json()["model_assistance"]["state"]=="completed"
