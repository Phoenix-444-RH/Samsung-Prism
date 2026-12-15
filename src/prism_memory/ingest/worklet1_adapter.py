"""The only provisional external JSON mapping; no official field names asserted."""
from pathlib import Path
import yaml
from prism_memory.schema.models import Observation
ROOT=Path(__file__).resolve().parents[3]
def adapt(payload:dict, mapping=None):
    mapping=mapping or yaml.safe_load((ROOT/'configs/worklet1_mapping.yaml').read_text(encoding='utf-8'))['mapping']
    data={}
    for target,source in mapping.items():
        value=payload
        try:
            for key in source.split('.'): value=value[key]
        except (KeyError,TypeError): continue
        data[target]=value
    data['channel']='perception'
    if data.get('speaker_verified') is False:
        raise ValueError('unverified speaker cannot write perception claims')
    # Ephemeral biometric identity and transcript statements are never trusted claims.
    for c in data.get('claims',[]):
        if c.get('source_class') not in ('user_action','sensor_context','ambient_speech','llm_inferred'): raise ValueError('untrusted source')
        if c.get('memory_type')=='policy': raise ValueError('policy requires authenticated user')
        if c.get('memory_type')=='relationship' and not (c.get('source_class')=='user_action' and data.get('context',{}).get('counterpart','').startswith('contact:')): raise ValueError('relationship requires contact reference')
        if c.get('predicate','').lower() in ('emotion','mood','sad','face_identity','identity','face_track_id'): raise ValueError('weak or ephemeral signal cannot become fact')
    return Observation.model_validate(data)
