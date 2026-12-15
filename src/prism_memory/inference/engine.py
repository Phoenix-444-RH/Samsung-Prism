from __future__ import annotations
import json
from prism_memory.llm.client import Client, RealLLMUnavailable

_INFER_TYPES = ('behavioural', 'routine', 'preference', 'spatial', 'relationship')

def _deterministic_explanation(b):
    return (
        f"{len(b['supporting_evidence_ids'])} supporting and "
        f"{len(b['contradicting_evidence_ids'])} contradicting episodes; "
        f"confidence from ledger, not LLM."
    )

def infer(beliefs, query=None, context=None, use_llm=False):
    items = [
        {
            'memory_id': b['id'],
            'kind': b['memory_type'],
            'statement': b['statement'],
            'supporting_evidence_ids': b['supporting_evidence_ids'],
            'contradicting_evidence_ids': b['contradicting_evidence_ids'],
            'confidence': b['confidence'],
            'exceptions': b['exceptions'],
            'explanation': _deterministic_explanation(b),
            'reasoning_source': 'ledger',
        }
        for b in beliefs
        if b['memory_type'] in _INFER_TYPES
    ]
    if not use_llm or not items:
        return items
    try:
        prompt = (
            'You are Team 2 Persona Memory reasoning. Explain why the retrieved memories matter '
            'for the query and context using ONLY the provided statements and evidence counts. '
            'Never grant authorization or invent facts. Return JSON {"explanations": {"<memory_id>": "..."}}.'
        )
        payload = {
            'query': query or '',
            'context': context or {},
            'memories': [
                {
                    'memory_id': it['memory_id'],
                    'statement': it['statement'],
                    'confidence': round(it['confidence'], 3),
                    'supporting': len(it['supporting_evidence_ids']),
                    'contradicting': len(it['contradicting_evidence_ids']),
                    'exceptions': it['exceptions'],
                }
                for it in items
            ],
        }
        out = Client().chat([{'role': 'system', 'content': prompt}, {'role': 'user', 'content': json.dumps(payload)}])
        exps = out.get('explanations', {}) if isinstance(out, dict) else {}
        for it in items:
            text = exps.get(it['memory_id'])
            if isinstance(text, str) and text.strip():
                it['explanation'] = text.strip()
                it['reasoning_source'] = 'gemini'
    except RealLLMUnavailable:
        pass
    return items
