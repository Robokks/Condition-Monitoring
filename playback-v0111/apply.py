"""V0.11.1: timestamp playback, network metrics, search and per-stream rotation."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);here=Path(__file__).parent
def change(file,pairs):
    p=root/file;s=p.read_text(encoding='utf-8')
    for a,b,n in pairs:
        if s.count(a)!=n:raise RuntimeError(f'{file}: expected {n} anchors for {a[:100]!r}; got {s.count(a)}')
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
for name in ('rotation.py','playback.py'):
    (root/name).write_bytes((here/name).read_bytes())
for name in ('test_playback_rotation.py','test_playback_ui.py'):
    (root/'tests'/name).write_bytes((here/name).read_bytes())
p=root/'recording.py';s=p.read_text(encoding='utf-8')
anchor='    def run(self):'
if s.count(anchor)!=1:raise RuntimeError('Recorder run anchor')
s=s[:s.index(anchor)]+'''    def run(self):
        from rotation import run_recording
        run_recording(self)
'''
p.write_text(s,encoding='utf-8')
change('rotation.py',[
 ('if td:td.close()','if td:td.__exit__(None,None,None)',1),
 ('td=TdmsWriter(tdfile);td.open();started=time.monotonic();segments=0','td=TdmsWriter(tdfile);td.__enter__();started=time.monotonic();segments=0',1)
])
change('integration.py',[
 ('self.data={};self.last_io=None','self.data={};self.last_io=None;self.last_net={}',1),
 ("        d['cpu_warning']=cpu>=85;",'''        try:
            counters=psutil.net_io_counters(pernic=True) or {};stats=psutil.net_if_stats()
            interfaces=[];rx=tx=0.;valid=False
            for name,v in sorted(counters.items()):
                old=self.last_net.get(name);r=w=None
                if old:
                    prev,stamp=old;dt=max(.001,now-stamp)
                    r=max(0,v.bytes_recv-prev.bytes_recv)/dt;w=max(0,v.bytes_sent-prev.bytes_sent)/dt
                    valid=True
                    if name.casefold()!='lo' and 'loopback' not in name.casefold():rx+=r;tx+=w
                stat=stats.get(name)
                interfaces.append({'name':name,'rx_bps':r,'tx_bps':w,'rx_bytes':v.bytes_recv,'tx_bytes':v.bytes_sent,
                                   'speed':stat.speed if stat else 0,'up':stat.isup if stat else False})
            self.last_net={name:(v,now) for name,v in counters.items()}
            d['network']={'interfaces':interfaces,'rx_bps':rx if valid else None,'tx_bps':tx if valid else None}
        except (OSError,RuntimeError,psutil.Error) as exc:d['network']={'error':str(exc),'interfaces':[]}
        d['cpu_warning']=cpu>=85;''',1)
])
change('web_desktop.py',[
 ('from integration import normalize_control, CSVControl, ResourceMonitor','from integration import normalize_control, CSVControl, ResourceMonitor\nfrom playback import timeline, read_time, parts',1),
 ("                if op=='describe':result=h.describe(d['file'])",'''                if op in ('timeline','read_time'):
                    selected=parts(h,d['file'])
                    with rt.lock:
                        for session in (rt.session,rt.retired):
                            if session and hasattr(session.recorder,'dir') and session.recorder.thread and session.recorder.thread.is_alive():
                                if any(p.parent==session.recorder.dir.resolve() for p in selected):
                                    raise ValueError('Stop recording before timestamp playback')
                    if op=='timeline':result=timeline(h,d['file'],d.get('columns'))
                    else:result=read_time(h,d['file'],d['columns'],d['start'],d.get('window',1),d.get('label',''))
                elif op=='describe':result=h.describe(d['file'])''',1)
])
change('ui/app.js',[
 ('function prognosisPage(){',(here/'features.js').read_text(encoding='utf-8')+'\nfunction prognosisPage(){',1),
 (";on('propp','click',()=>properties(page));",";installPrognosisSearch(A);on('propp','click',()=>properties(page));",1),
 ("state.rows||[]):table(['Relationship','Correlation'],state.relationships||[]);let h=state.history;","prognosisRows(true,state.rows||[])):table(['Relationship','Correlation'],prognosisRows(false,state.relationships||[]));if($(A?'pa':'relation').value===''){const el=$('prognosis-plot');if(el.data)Plotly.purge(el);el.innerHTML='<div class=\"empty\">No matching parameters</div>';return}let h=state.history;",1),
 ("Rotate after MB (0 = off)","Maximum file size (MiB; 0 = off)",1),
 ("Independent recording worker. Logging changes require a stopped acquisition.","Each stream rotates independently. Numbered files use _0001, _0002, etc. CSV rows and TDMS frames are never split; one TDMS frame may exceed the size threshold. Logging changes require a stopped acquisition.",1),
 ("function render(){closeGraphMenu();","function render(){if(page!=='Timestamp Playback')stopTimestampPlayback();closeGraphMenu();",1),
 ("function systemMonitorPage(){","function systemMonitorPage(){",1),
 ("panel('Storage and acquisition diagnostics','<div id=\"sys-details\" class=\"panelbody\"></div>');integrationStatus();","panel('Storage and acquisition diagnostics','<div id=\"sys-details\" class=\"panelbody\"></div>')+'<div id=\"net-summary\" class=\"metrics\"></div>'+panel('Network interfaces','<div id=\"net-details\" class=\"panelbody\"></div>');integrationStatus();",1),
 ("function integrationStatus(){","function integrationStatus(){networkStatus();",1)
])
change('ui/extensions.js',[
 ("nav['Historical Analysis']=['Historical Analysis']","nav['Historical Analysis']=['Historical Analysis','Timestamp Playback']",1),
 ("function historicalPage(){clearInterval(historicalTimer);","function historicalPage(){clearInterval(historicalTimer);if(page==='Timestamp Playback'){timestampPlaybackPage();return}",1)
])
change('ui/index.html',[('Condition Monitoring 0.11.0','Condition Monitoring 0.11.1',1),('CM · v0.11.0','CM · v0.11.1',1)])
change('tests/test_extensions.py',[("glob('*telegram_part*.csv')","glob('*telegram_*.csv')",1)])
print('V0.11.1 patch applied')
