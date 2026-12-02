"""Apply V0.11.0 resource monitoring, LabVIEW CSV and engineering units."""
from pathlib import Path
import re,sys
root=Path(sys.argv[1])
here=Path(__file__).parent
def change(file,pairs):
    p=root/file;s=p.read_text(encoding='utf-8')
    for a,b,n in pairs:
        if s.count(a)!=n:raise RuntimeError(f'{file}: expected {n} anchors: {a[:100]!r}; got {s.count(a)}')
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
(root/'integration.py').write_bytes((here/'integration.py').read_bytes())
(root/'tests/test_integration.py').write_bytes((here/'test_integration.py').read_bytes())
(root/'tests/test_units_browser.py').write_bytes((here/'test_units_browser.py').read_bytes())
change('web_desktop.py',[
 ('from security_utils import reject_constant, validate_dstp_url','from security_utils import reject_constant, validate_dstp_url\nfrom integration import normalize_control, CSVControl, ResourceMonitor',1),
 ('return validate(normalize_extensions(c))','return validate(normalize_extensions(normalize_control(c)))',1),
 ('self.tokens={};self.last_attempt=0','self.tokens={};self.last_attempt=0;self.csv_control=CSVControl(self);self.resources=ResourceMonitor(self)',1),
 ('    def start(self,mode):','    def start(self,mode,external=False,filename=None,test_id=None,command_id=None):',1),
 ("            if mode not in ('Simulator','DataSocket'): raise ValueError('Invalid source')","            if bool(self.c['labview_control']['enabled'])!=bool(external): raise ValueError('Acquisition is controlled by the configured LabVIEW CSV mode')\n            if mode not in ('Simulator','DataSocket'): raise ValueError('Invalid source')",1),
 ('self.session=Session(copy.deepcopy(self.c),mode,self.controls);','session_config=copy.deepcopy(self.c)\n            if external:\n                if not isinstance(filename,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",filename):raise ValueError("Invalid test file prefix")\n                session_config["recording"]["file_name"]=filename\n                session_config["test_context"]={"test_id":test_id,"command_id":command_id,"file_name":filename}\n            self.session=Session(session_config,mode,self.controls);',1),
 ('            return clean(out)','            out["system"]=self.resources.snapshot();out["labview_control"]=self.csv_control.snapshot()\n            return clean(out)',1),
 ("if p=='/api/logout':rt.stop();rt.revoke(self.token());return self.send(200,{'ok':True},cookie=","if p=='/api/logout':\n                if not rt.c['labview_control']['enabled']:rt.stop()\n                rt.revoke(self.token());return self.send(200,{'ok':True},cookie=",1),
 ("elif p=='/api/stop':rt.stop()","elif p=='/api/stop':\n                if rt.c['labview_control']['enabled']:raise ValueError('Stop command must come from LabVIEW CSV')\n                rt.stop()",1),
 ("    if sys.stdout is not None:print(url,flush=True)","    rt.resources.start();rt.csv_control.start()\n    if sys.stdout is not None:print(url,flush=True)",1),
 ("        rt.stop();server.server_close()","        rt.csv_control.close();rt.resources.close();rt.stop();server.server_close()",1)
])
change('ui/app.js',[
 ('function spectrumPage(){',(here/'integration.js').read_text(encoding='utf-8')+'\nfunction spectrumPage(){',1),
 (" on('layout','change',()=>{o.layout=$('layout').value;lastKey='';draw()});"," $('main').querySelector('.pagehead .toolbar').insertAdjacentHTML('afterbegin',sel('vibration-unit','Unit',VIB_UNITS,o.unit||'g_peak'));on('vibration-unit','change',()=>action(async()=>{o.unit=$('vibration-unit').value;o.freeze=false;$('freeze').checked=false;o.ymin=o.ymax='';o.yscale='linear';o.rev=(o.rev||0)+1;lastKey='';await persistGraph(page,o);draw()}));on('layout','change',()=>{o.layout=$('layout').value;lastKey='';draw()});",1),
 ("function spectrumDraw(){let o=plotOpts(),r=state,el=$('spectrum');","function spectrumDraw(){let o=plotOpts(),r=vibrationDisplay(state,page,o),el=$('spectrum');if(r.dbAxis)o={...o,yscale:'linear'};",1),
 ("r.rms?fmt(r.rms[i])+' g':'—',r.peak?'Peak '+fmt(r.peak[i])+' g':'RMS'","r.rms?fmt(r.rms[i])+' '+r.rmsUnit:'—',r.peak?'Peak '+fmt(r.peak[i])+' '+r.peakUnit:'RMS'",1),
 ("'Amplitude (g)','Quality'","'Amplitude ('+r.featureUnit+')','Quality'",1),
 ("'Simulator','Optional Features']};","'Simulator','Optional Features','LabVIEW Test Control','System Monitor']};",1),
 ("function configPage(){if(page==='Optional Features')","function configPage(){if(page==='LabVIEW Test Control'){labviewControlPage();return}if(page==='System Monitor'){systemMonitorPage();return}if(page==='Optional Features')",1),
 ("$('start').disabled=!!state.running;$('stop').disabled=!state.running;$('source').disabled=!!state.running;","const ext=!!cfg?.labview_control?.enabled;$('start').disabled=ext||!!state.running;$('stop').disabled=ext||!state.running;$('source').disabled=ext||!!state.running;integrationStatus();",1)
])
p=root/'ui/app.js';s=p.read_text(encoding='utf-8')
s,n=re.subn(r"let ytitle=page==='Power Spectrum'.*?;let xmax=","let ytitle=r.yUnit;let xmax=",s)
if n!=1:raise RuntimeError('spectrum axis patch anchor')
p.write_text(s,encoding='utf-8')
change('ui/index.html',[('Condition Monitoring 0.10.3','Condition Monitoring 0.11.0',1),('CM · v0.10.3','CM · v0.11.0',1)])
with (root/'requirements_web.txt').open('a',encoding='utf-8') as f:f.write('\npsutil>=6,<9\n')
print('V0.11.0 integration patch applied')
