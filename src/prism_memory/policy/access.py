from dataclasses import dataclass
import os,json,hmac
@dataclass(frozen=True)
class Principal:
    user_id:str
    scopes:tuple[str,...]
    sensitivities:tuple[str,...]
    role:str
    def can_user(self,user):return hmac.compare_digest(self.user_id,user)
    def can_write(self,scope,sensitivity):return scope in self.scopes and sensitivity in self.sensitivities
    @property
    def owner(self):return self.role=='owner'
def authenticate(token):
    # JSON maps token -> principal. Never print or commit this environment variable.
    config=json.loads(os.environ.get('PRISM_CLIENT_TOKENS','{}'))
    for key,val in config.items():
        if hmac.compare_digest(key,token):return Principal(val['user_id'],tuple(val['scopes']),tuple(val['sensitivities']),val['role'])
    return None
