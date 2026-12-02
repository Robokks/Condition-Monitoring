"""Local role-based accounts, migration and audit. Runtime lock protects mutations."""
import hashlib,hmac,json,re,secrets,time
from pathlib import Path
ROLES=('Administrator','Engineer','Operator','Viewer')
PERMISSIONS={'Administrator':{'config','start','stop','viewprefs','history','simulator','users','ack'},
             'Engineer':{'config','start','stop','viewprefs','history','simulator','ack'},
             'Operator':{'start','stop','history','ack'},'Viewer':{'history'}}
def password_record(p):
    if not isinstance(p,str) or not 10<=len(p)<=128:raise ValueError('Password must contain 10–128 characters')
    salt=secrets.token_bytes(16)
    return {'salt':salt.hex(),'hash':hashlib.pbkdf2_hmac('sha256',p.encode(),salt,600000).hex()}
def valid_name(u):
    if not isinstance(u,str) or not re.fullmatch(r'[\w.-]{3,40}',u):raise ValueError('Username must contain 3–40 letters, digits, dots or hyphens')
    return u.casefold()
def verify(a,p):
    if not isinstance(p,str) or not 10<=len(p)<=128:return False
    return hmac.compare_digest(a['hash'],hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(a['salt']),600000).hex())
class Accounts:
    def __init__(self,rt,write):
        self.rt=rt;self.write=write;self.sessions={};self.path=rt.auth;self.audit_path=rt.root/'user_audit.jsonl'
        self.data={}
        if self.path.exists():
            obj=json.loads(self.path.read_text(encoding='utf-8'))
            if 'users' in obj:self.data=obj['users']
            else:
                self.data={valid_name(obj['username']):dict(obj,role='Administrator',enabled=True,must_change=False)}
                self.save()
    def save(self):self.write(self.path,{'schema':2,'users':self.data})
    def audit(self,actor,event,target=''):
        # Bounded rotating local history; no passwords or tokens are recorded.
        if self.audit_path.exists() and self.audit_path.stat().st_size>4*1024**2:
            self.audit_path.replace(self.audit_path.with_suffix('.previous.jsonl'))
        with self.audit_path.open('a',encoding='utf-8') as f:
            f.write(json.dumps({'timestamp':time.time(),'actor':actor,'event':event,'target':target},ensure_ascii=True)+'\n')
    def login(self,u,p):
        key=valid_name(u)
        if not isinstance(p,str) or not 10<=len(p)<=128:raise ValueError('Invalid username or password format')
        rt=self.rt
        with rt.lock:
            if time.monotonic()-rt.last_attempt<.5:raise ValueError('Try again in a moment')
            rt.last_attempt=time.monotonic()
            if not self.data:
                self.data[key]={'username':u,**password_record(p),'role':'Administrator','enabled':True,'must_change':False}
                self.save();self.audit(u,'initial enrollment')
            a=self.data.get(key)
            if not a or not a['enabled'] or not verify(a,p):
                # Equalize the expensive password derivation for nonexistent/disabled users.
                if not a or not a['enabled']:hashlib.pbkdf2_hmac('sha256',p.encode(),b'\0'*16,600000)
                self.audit(u,'failed login');raise ValueError('Invalid username or password')
            now=time.monotonic()
            for token in list(rt.tokens):
                if rt.tokens[token]<=now:self.revoke(token)
            if len(rt.tokens)>=8:self.revoke(min(rt.tokens,key=rt.tokens.get))
            token=secrets.token_urlsafe(32);rt.tokens[token]=now+24*3600;self.sessions[token]=key
            self.audit(u,'login');return token
    def revoke(self,token):
        self.rt.tokens.pop(token,None);self.sessions.pop(token,None)
    def principal(self,token):
        with self.rt.lock:
            key=self.sessions.get(token);a=self.data.get(key)
            if not token or self.rt.tokens.get(token,0)<=time.monotonic() or not a or not a['enabled']:
                self.revoke(token);return None
            return {'username':a['username'],'role':a['role'],'must_change':a['must_change']}
    def allowed(self,token,action):
        p=self.principal(token)
        return bool(p and not p['must_change'] and action in PERMISSIONS[p['role']])
    def list(self):
        return [{k:a[k] for k in ('username','role','enabled','must_change')} for a in self.data.values()]
    def history(self):
        if not self.audit_path.exists():return []
        from collections import deque
        with self.audit_path.open(encoding='utf-8') as f:return [json.loads(x) for x in deque(f,maxlen=200)]
    def manage(self,token,d):
        rt=self.rt
        with rt.lock:
            actor=self.principal(token)
            if not self.allowed(token,'users'):raise PermissionError('Administrator required')
            action=d.get('action');u=d.get('username');key=valid_name(u)
            old=self.data.get(key);new=dict(self.data)
            if action=='create':
                if old or len(new)>=100:raise ValueError('User already exists or account limit reached')
                role=d.get('role')
                if role not in ROLES:raise ValueError('Invalid role')
                new[key]={'username':u,**password_record(d.get('password')),'role':role,'enabled':True,'must_change':True}
            elif action in ('update','reset','delete'):
                if not old:raise ValueError('Unknown user')
                if key==self.sessions[token]:raise ValueError('Use Change password for your own account; cannot modify or delete own role')
                if action=='delete':del new[key]
                elif action=='reset':new[key]=dict(old,**password_record(d.get('password')),must_change=True)
                else:
                    role=d.get('role');enabled=d.get('enabled')
                    if role not in ROLES or type(enabled) is not bool:raise ValueError('Invalid account settings')
                    new[key]=dict(old,role=role,enabled=enabled)
            else:raise ValueError('Unknown user action')
            if not any(a['enabled'] and a['role']=='Administrator' for a in new.values()):raise ValueError('At least one active administrator required')
            previous=self.data;self.data=new
            try:self.save()
            except Exception:self.data=previous;raise
            for t,k in list(self.sessions.items()):
                if k==key:self.revoke(t)
            self.audit(actor['username'],action,u);return self.list()
    def change_password(self,token,d):
        with self.rt.lock:
            p=self.principal(token)
            if not p:raise PermissionError('Sign in required')
            key=self.sessions[token];a=self.data[key]
            if not verify(a,d.get('old_password')):raise ValueError('Incorrect current password')
            if d.get('old_password')==d.get('new_password'):raise ValueError('Choose a different password')
            new=dict(a,**password_record(d.get('new_password')),must_change=False)
            self.data[key]=new
            try:self.save()
            except Exception:self.data[key]=a;raise
            for t,k in list(self.sessions.items()):
                if k==key and t!=token:self.revoke(t)
            self.audit(p['username'],'password changed');return self.principal(token)
