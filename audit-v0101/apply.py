"""Apply V0.10.1 audited changes to verified V0.10 archive."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def change(file,pairs):
    p=root/file;s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        if s.count(a)!=1:raise RuntimeError(f'{file}: expected unique anchor {a[:80]!r}; found {s.count(a)}')
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
change('session.py',[
('import time, queue, threading\n','import time, queue, threading\nimport numpy as np\n'),
('self.history_view=(); self.controls','self.rx_done=threading.Event(); self.history_view=(); self.controls'),
("except Exception as e: self.last_error=f'Source error: {e}'; self.stop.set()","except Exception as e: self.last_error=f'Source error: {e}'\n        finally:\n            self.stop.set(); self.rx_done.set()"),
('while not self.stop.is_set():','while not self.rx_done.is_set() or not self.inbox.empty() or self.pending:'),
("self.recorder.offer('telegram',value.copy())","self.recorder.offer('telegram',np.asarray(value,dtype=np.float64).copy())"),
('while self.pending and time.monotonic()-self.pending[0][0]>=.2:', 'while self.pending and (time.monotonic()-self.pending[0][0]>=.2 or (self.rx_done.is_set() and self.inbox.empty())):'),
('        self.recorder.close()', "        # Publish final accepted samples and drain recording queue.\n        rows,rel,usage=self.proc.report(); self.publish((result,rows,rel,usage))\n        self.recorder.offer('prognosis',(time.time(),rows,rel,usage)); self.recorder.close()")
])
change('recording.py',[
('        if not self.active or self.closed:return',"""        if not self.active:return
        enabled=(self.cfg.get(kind) if kind in ('telegram','prognosis') else any(self.cfg.get(k) for k in ('raw','fft','power','envelope','features')) if kind=='frame' else False)
        if not enabled:return
        if self.closed:self.dropped+=1;return"""),
('        if self.thread:self.thread.join(timeout=10)',"""        if self.thread:
            self.thread.join(timeout=10)
            if self.thread.is_alive(): self.error='Recording shutdown timed out; writer still closing'"""),
('except Exception as e:self.error=str(e);self.closed=True','except Exception as e:\n            self.error=str(e);self.closed=True;self.dropped+=self.q.qsize()+1')
])
change('engine.py',[
("not 1<=m['harmonics']<=20 or not 0<m['tolerance']<=100 or not 0<=m['rpm_span_max']","type(m['harmonics']) is not int or not 1<=m['harmonics']<=20 or not np.isfinite(m['tolerance']) or not 0<m['tolerance']<=100 or not np.isfinite(m['rpm_span_max']) or not 0<=m['rpm_span_max']"),
("if not 0<=m['sidebands']<=10:", "if type(m['sidebands']) is not int or not 0<=m['sidebands']<=10:"),
("if k not in c['tags'] or ('low' in v", "if k not in c['tags'] or any(not isinstance(n,(int,float)) or isinstance(n,bool) or not np.isfinite(n) for n in v.values()) or ('low' in v")
])
change('extensions.py',[
("            if not header:raise ValueError('Empty CSV')","            if not header:raise ValueError('Empty CSV')\n            if len(set(header))!=len(header):raise ValueError('Duplicate CSV column names')"),
("    for t in new['trends']:t['channels']=[resolve(i) for i in t['channels']]", """    # Preserve limits on a rename using the stable parameter ID.
    for name in list(new['limits']):
        if name not in index and name in old_tags:
            target=new_tags[resolve(old_tags.index(name))]
            new['limits'].setdefault(target,new['limits'].pop(name))
    for t in new['trends']:t['channels']=[resolve(i) for i in t['channels']]""")
])
change('web_desktop.py',[
("    meta=c.get('tag_meta',{});c['tag_meta']=", "    if any(t.strip().casefold() in ('sequence','timestamp') for t in c['tags']): raise ValueError('Telegram name reserved for recording header: sequence or timestamp')\n    meta=c.get('tag_meta',{});c['tag_meta']="),
("if not 1<=a['harmonics']<=4:", "if type(a['harmonics']) is not int or not 1<=a['harmonics']<=4:"),
("""            if self.session or (self.retired and self.retired.work.is_alive()):
                if {k:v for k,v in c.items() if k not in ('trends','view_preferences')}!={k:v for k,v in self.c.items() if k not in ('trends','view_preferences')}: raise ValueError('Stop acquisition before saving acquisition configuration')
            write_json(self.path,c);self.c=c;return c""","""            changed={k:v for k,v in c.items() if k not in ('trends','view_preferences')}!={k:v for k,v in self.c.items() if k not in ('trends','view_preferences')}
            self._retire_failed()
            if changed and (self.session or (self.retired and (self.retired.work.is_alive() or self.retired.rx.is_alive()))): raise ValueError('Stop acquisition before saving acquisition configuration')
            write_json(self.path,c)
            if changed:
                self.retired=None; self.result=None; self.rows=[]; self.rel=[]; self.usage={}
            self.c=c;return c"""),
('    def start(self,mode):','    def _retire_failed(self):\n        if self.session and self.session.stop.is_set():\n            self.retired=self.session; self.session=None\n    def start(self,mode):'),
("            if self.session: raise ValueError('Already running')","            self._retire_failed()\n            if self.session: raise ValueError('Already running')"),
("            s=self.session or self.retired","            self._retire_failed()\n            s=self.session or self.retired"),
("            live=bool(self.session and not s.stop.is_set());","            last=s.proc.last if s else None\n            live=bool(self.session and not s.stop.is_set());"),
("and h and abs(time.time()-h[-1][1])<.6","and last is not None and abs(time.time()-last[1])<.6"),
("'latest':h[-1][2] if h else []","'latest':last[2] if last is not None else []")
])
change('ui/app.js',[
("on('workspace-save','click',()=>action(wsSave));","$('workspace-save').setAttribute('aria-label','Save layout');on('workspace-save','click',()=>action(wsSave));")
])
change('tests/browser_smoke.py',[
("click('Save layout');expect(page.locator('#toast'))","expect(page.locator('#workspace-save')).to_contain_text('Save layout •');click('Save layout');expect(page.locator('#workspace-save')).to_have_text('Save layout');expect(page.locator('#toast'))")
])
(root/'tests/test_bug_hunt.py').write_bytes(Path(__file__).with_name('test_bug_hunt.py').read_bytes())
(root/'docs/BUG_HUNT.md').write_bytes(Path(__file__).with_name('BUG_HUNT.md').read_bytes())
print('V0.10.1 audit patch applied')
