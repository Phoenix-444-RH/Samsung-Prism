from prism_memory.schema.models import Observation
from prism_memory.ingest.worklet1_adapter import adapt
NODES=('consent_gate','normalise','episode','extract','validate','resolve','compare','decide','commit','audit')
def write_handoff(store,payload,principal,key,correlation):
    o=adapt(payload)
    if not principal.can_user(o.user_id) or not principal.can_write(o.consent_scope,o.sensitivity):raise PermissionError('scope denied')
    if principal.role not in ('owner','perception'):raise PermissionError('write role denied')
    return store.ingest(o,key,correlation)
