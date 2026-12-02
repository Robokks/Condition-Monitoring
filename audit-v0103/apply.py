"""Apply V0.10.3 hardening after the V0.10.1 and V0.10.2 patches."""
from pathlib import Path
import sys
root=Path(sys.argv[1])

def change(file, pairs):
    p=root/file
    s=p.read_text(encoding='utf-8')
    for before,after,count in pairs:
        if s.count(before)!=count:
            raise RuntimeError(f'{file}: expected {count} anchors for {before[:100]!r}, found {s.count(before)}')
        s=s.replace(before,after)
    p.write_text(s,encoding='utf-8')

change('web_desktop.py', [
    ('from extensions import normalize_extensions, HistoricalReader, remap_indices',
     'from extensions import normalize_extensions, HistoricalReader, remap_indices\nfrom security_utils import reject_constant, validate_dstp_url',1),
    ('self.tokens=set();self.last_attempt=0','self.tokens={};self.last_attempt=0',1),
    ('    def login(self,u,p):\n        with self.lock:',
     '''    def valid_token(self,token):
        with self.lock:
            if not token:return False
            expires=self.tokens.get(token,0)
            if expires<=time.monotonic():
                self.tokens.pop(token,None)
                return False
            return True
    def revoke(self,token):
        with self.lock:self.tokens.pop(token,None)
    def login(self,u,p):
        if not isinstance(u,str) or not isinstance(p,str) or not re.fullmatch(r'[\w.-]{3,40}',u) or not 10<=len(p)<=128:
            raise ValueError('Invalid username or password format')
        with self.lock:''',1),
    ("hmac.compare_digest(a['username'],u)","hmac.compare_digest(a['username'].encode('utf-8'),u.encode('utf-8'))",1),
    ('token=secrets.token_urlsafe(32); self.tokens.add(token);return token',
     '''now=time.monotonic()
            self.tokens={k:v for k,v in self.tokens.items() if v>now}
            if len(self.tokens)>=8:self.tokens.pop(min(self.tokens,key=self.tokens.get))
            token=secrets.token_urlsafe(32); self.tokens[token]=now+24*3600;return token''',1),
    ("if mode not in ('Simulator','DataSocket'): raise ValueError('Invalid source')",
     """if mode not in ('Simulator','DataSocket'): raise ValueError('Invalid source')
            if mode=='DataSocket':
                validate_dstp_url(self.c['telegram_url'])
                validate_dstp_url(self.c['vibration_url'])""",1),
    ("def __init__(self,rt,port=0):self.rt=rt;super().__init__(('127.0.0.1',port),Handler)",
     """def __init__(self,rt,port=0):
        self.rt=rt;self.slots=threading.BoundedSemaphore(16)
        super().__init__(('127.0.0.1',port),Handler)
    def process_request(self,request,client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request);return
        request.settimeout(10)
        try:super().process_request(request,client_address)
        except BaseException:
            self.slots.release();raise
    def process_request_thread(self,request,client_address):
        try:super().process_request_thread(request,client_address)
        finally:self.slots.release()""",1),
    ("'logged_in':self.token() in rt.tokens","'logged_in':rt.valid_token(self.token())",1),
    ('if self.token() not in rt.tokens:','if not rt.valid_token(self.token()):',2),
    ('rt.tokens.discard(self.token())','rt.revoke(self.token())',1),
    ("""            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<2_000_000: raise ValueError('Invalid request size')
            d=json.loads(self.rfile.read(n)); p=urlparse(self.path).path""",
     """            if self.headers.get_content_type()!='application/json' or self.headers.get('Transfer-Encoding'):
                return self.send(415,{'error':'JSON requests only'})
            lengths=self.headers.get_all('Content-Length',[])
            if len(lengths)!=1:raise ValueError('Invalid request size')
            n=int(lengths[0])
            if not 0<n<2_000_000: raise ValueError('Invalid request size')
            raw=self.rfile.read(n)
            if len(raw)!=n:raise ValueError('Incomplete request')
            d=json.loads(raw,parse_constant=reject_constant)
            if not isinstance(d,dict):raise ValueError('JSON object required')
            p=urlparse(self.path).path""",1),
    ("SameSite=Strict; Path=/","SameSite=Strict; Path=/api",2),
    ("if p.path in ('/','/app.js','/extensions.js','/style.css','/plotly.min.js'):",
     """if p.path=='/dynaspede.png':
            return self.send(200,(BASE/'assets'/'dynaspede.png').read_bytes(),'image/png')
        if p.path in ('/','/app.js','/extensions.js','/style.css','/plotly.min.js'):""",1),
    ("if cookie:self.send_header('Set-Cookie',cookie)",
     """self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')
        if cookie:self.send_header('Set-Cookie',cookie)""",1)
])
change('recording.py', [
    ('import numpy as np','import numpy as np\nfrom security_utils import safe_csv_cell',1),
    ('w.writerow(header);writers[name]=(w,f)','w.writerow([safe_csv_cell(v) for v in header]);writers[name]=(w,f)',1),
    ('w.writerows(rows);f.flush()','w.writerows([safe_csv_cell(v) for v in row] for row in rows);f.flush()',1)
])
change('extensions.py', [
    ('class HistoricalReader:', 'from security_utils import safe_csv_cell\n\nclass HistoricalReader:',1),
    ("if not manifest.is_file():raise ValueError('Recorded session configuration required for GMF/BMF replay')",
     """if not manifest.is_file() or not manifest.resolve().is_relative_to(p.parent.resolve()):raise ValueError('Recorded session configuration required inside recording folder')""",1),
    ("for file in sorted(p.parent.glob('*telegram*.csv')):",
     """for file in sorted(p.parent.glob('*telegram*.csv')):
            if not file.resolve().is_relative_to(p.parent.resolve()):raise ValueError('Telegram file outside recording folder')""",1),
    ("if head!=['sequence','timestamp',*config['tags']]:continue",
     """expected=['sequence','timestamp',*config['tags']]
                if head not in (expected,[safe_csv_cell(v) for v in expected]):continue""",1),
    ("if t>=stamp:h.append(decode(np.array(row,dtype=float),len(config['tags'])))",
     """if t>=stamp:
                        if len(h)>=1000:raise ValueError('Excessive telegram records in one-second frame')
                        h.append(decode(np.array(row,dtype=float),len(config['tags'])))""",1)
])
change('simulator.py', [
    ('if not (np.isfinite(v.rpm)',"""if type(v.channel) is not int or type(v.gear) is not int or type(v.running) is not bool:
                raise ValueError('Invalid simulator channel, gear or running state')
            if not (np.isfinite(v.rpm)""",1)
])
change('ui/app.js', [
    ('if(!r.ok)throw Error(j.error||r.status);return j',
     'if(!r.ok){const e=Error(j.error||r.status);e.status=r.status;throw e}return j',1),
    ("catch(e){if(v===serial) $('diagnostics').textContent=e.message}finally{busy=false}",
     """catch(e){if(e.status===401){logged=false;$('app').hidden=true;$('login').hidden=false;$('login-title').textContent='Sign in';$('login-sub').textContent='Session expired. Acquisition is not automatically stopped.';$('login-error').textContent='Sign in again.'}else if(v===serial) $('diagnostics').textContent=e.message}finally{busy=false}""",1)
])
change('ui/extensions.js', [
    (r"if(/^[=+@\-\t\r]/.test(s))",r"if(/^[=+@\-\t\r\n]/.test(s)||/^[ \t\r\n]+[=+@\-]/.test(s))",1)
])
change('ui/index.html', [
    ('<title>Condition Monitoring</title>','<title>Condition Monitoring | Dynaspede</title><link rel="icon" type="image/png" href="/dynaspede.png">',1),
    ('<span class="logo">CM</span>','<img class="dynaspede-icon" src="/dynaspede.png" alt="Dynaspede">',2),
    ('Industrial test systems</small>','Dynaspede Integrated Systems Pvt. Ltd.</small>',1),
    ('Condition Monitoring 0.10','Condition Monitoring 0.10.3',1),
    ('CM · v0.10','CM · v0.10.3',1)
])
with (root/'ui/style.css').open('a',encoding='utf-8') as f:
    f.write('\n.dynaspede-icon{width:38px;height:38px;object-fit:contain;border-radius:6px;flex:none}.login-cover .dynaspede-icon{width:52px;height:52px}\n')
(root/'security_utils.py').write_bytes(Path(__file__).with_name('security_utils.py').read_bytes())
(root/'tests/test_security_hardening.py').write_bytes(Path(__file__).with_name('test_security_hardening.py').read_bytes())
(root/'assets').mkdir(exist_ok=True)
(root/'assets/dynaspede.png').write_bytes(Path(__file__).with_name('dynaspede.png').read_bytes())
print('V0.10.3 audit patch applied')
