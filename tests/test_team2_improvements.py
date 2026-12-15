from datetime import datetime, timezone, timedelta
import pytest
from prism_memory.beliefs.math import _is_interleaved, compare
from prism_memory.ingest.worklet1_adapter import adapt
from prism_memory.inference.engine import infer
from prism_memory.schema.models import Observation, Claim
from prism_memory.storage.store import Store

D = datetime(2026, 12, 1, 9, tzinfo=timezone.utc)


def _obs(i, pred="meeting_calls", val="decline", **kw):
    v = dict(
        event_id=f"e{i}",
        user_id="u",
        recording_id=f"r{i}",
        media_start_s=0,
        duration_s=30,
        recording_start=D + timedelta(days=i),
        activity="meeting",
        place="office",
        quality=0.8,
        consent=True,
        claims=[Claim(predicate=pred, value=val, source_class="user_action", quality=0.8)],
    )
    v.update(kw)
    return Observation(**v)


def test_erase_preserves_unrelated_audit(tmp_path):
    s = Store(tmp_path / "t.sqlite")
    s.ingest(_obs(1, pred="keep_me", val="yes"), "k1")
    s.ingest(_obs(2, pred="secret_del", val="secret_val"), "k2")
    bs = s.scoped("beliefs", "u", ["general"], ["general"])
    target = next(b for b in bs if b["predicate"] == "secret_del")
    s.erase("u", target)
    audit_text = str([tuple(r) for r in s.db.execute("SELECT * FROM audit").fetchall()])
    assert "secret_val" not in audit_text
    assert "e1" in audit_text
    s.close()


def test_incremental_rebuild_preserves_other_predicates(tmp_path):
    s = Store(tmp_path / "inc.sqlite")
    s.ingest(_obs(1, pred="pred_a", val="v1"), "k1")
    s.ingest(_obs(2, pred="pred_b", val="v2"), "k2")
    preds = {b["predicate"] for b in s.scoped("beliefs", "u", ["general"], ["general"])}
    assert preds == {"pred_a", "pred_b"}
    s.close()


def test_interleaved_linear_matches_definition():
    assert _is_interleaved(["0", "1", "0", "1"]) is True
    assert _is_interleaved(["0", "0", "1", "1"]) is False
    assert _is_interleaved(["0", "0", "0"]) is False
    assert _is_interleaved([]) is False


def test_compare_tolerates_missing_context_values():
    y = [1, 0, 1, 0, 1, 0, 1, 0]
    ctx = [{"place": p} if p is not None else {} for p in ["0", "1", "0", "1", None, "1", "0", "1"]]
    got = compare(y, ctx, ["place"])
    assert got["attribute"] == "place"


def test_speaker_unverified_rejected_by_adapter():
    payload = _obs(1).model_dump(mode="json")
    payload["speaker_verified"] = False
    with pytest.raises(ValueError, match="unverified speaker"):
        adapt(payload)


def test_infer_deterministic_fallback_when_offline(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    beliefs = [
        {
            "id": "b1",
            "memory_type": "preference",
            "statement": "decline_meeting_calls: yes",
            "supporting_evidence_ids": ["e1", "e2"],
            "contradicting_evidence_ids": [],
            "confidence": 0.9,
            "exceptions": [],
        }
    ]
    out = infer(beliefs, query="calls in meeting", use_llm=True)
    assert out[0]["reasoning_source"] == "ledger"
    assert "2 supporting" in out[0]["explanation"]
