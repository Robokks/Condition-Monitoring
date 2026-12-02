"""V1.0 calibrated analysis, alarms, simulator sweep and recorded-unit display."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);here=Path(__file__).parent
def change(file,pairs):
    p=root/file;s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        if s.count(a)!=1:raise RuntimeError(f'{file}: expected one anchor {a[:100]!r}; got {s.count(a)}')
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
(root/'analysis_v1.py').write_bytes((here/'analysis_v1.py').read_bytes())
(root/'tests/test_analysis_v1.py').write_bytes((here/'test_analysis_v1.py').read_bytes())
change('web_desktop.py',[
 ('from accounts import Accounts','from accounts import Accounts\nfrom analysis_v1 import normalize_v1, gear_calculation'),
 ('return validate(normalize_extensions(normalize_control(c)))','return normalize_v1(validate(normalize_extensions(normalize_control(c))))'),
 ("if any(rec.get(k) for k in ('fft','power','envelope','raw','features','telegram','prognosis')) and not rec.get('folder'):","if any(rec.get(k) for k in ('fft','power','envelope','raw','features','telegram','prognosis','alarms')) and not rec.get('folder'):"),
 ('out["system"]=self.resources.snapshot();out["labview_control"]=self.csv_control.snapshot()','out["system"]=self.resources.snapshot();out["labview_control"]=self.csv_control.snapshot();out["alarms"]=s.alarms.snapshot() if s else {"active":[],"events":[]}'),
 ("        if p.path=='/api/history-files':","        if p.path=='/api/history-files':\n            if rt.accounts.principal(self.token())['must_change']:return self.send(403,{'error':'Change temporary password first'})"),
 ("            if p=='/api/start':rt.start(d['source'])",
 """            if p=='/api/drivetrain':return self.send(200,{'result':gear_calculation(d)})
            if p=='/api/ack':
                with rt.lock:
                    s=rt.session or rt.retired
                    if not s:raise ValueError('No active or retired session')
                    if type(d.get('id')) is not int:raise ValueError('Invalid event ID')
                    event=s.alarms.acknowledge(d['id'],rt.accounts.principal(self.token())['username'])
                    if rt.session:s.recorder.offer('alarm',dict(event,timestamp=time.time(),state='ACKNOWLEDGED'))
                    rt.accounts.audit(event['acknowledged_by'],'alarm acknowledged',event['name'])
                return self.send(200,{'event':event})
            if p=='/api/start':rt.start(d['source'])""")
])
change('accounts.py',[
 ("'config','start','stop','viewprefs','history','simulator','users','ack'","'config','start','stop','viewprefs','history','simulator','users','ack','drivetrain'"),
 ("'config','start','stop','viewprefs','history','simulator','ack'","'config','start','stop','viewprefs','history','simulator','ack','drivetrain'"),
 ("'Operator':{'start','stop','history','ack'},'Viewer':{'history'}","'Operator':{'start','stop','history','ack','drivetrain'},'Viewer':{'history','drivetrain'}")
])
change('session.py',[
 ('from extensions import AdvancedBuffer','from extensions import AdvancedBuffer\nfrom analysis_v1 import AlarmMonitor'),
 ('self.advanced=AdvancedBuffer(c)','self.advanced=AdvancedBuffer(c);self.alarms=AlarmMonitor(c)'),
 ("self.recorder.offer('frame',r)","self.recorder.offer('frame',r)\n                    for event in self.alarms.process(r,self.proc.snapshot()):self.recorder.offer('alarm',event)")
])
change('recording.py',[
 ("('fft','power','envelope','raw','features','telegram','prognosis')","('fft','power','envelope','raw','features','telegram','prognosis','alarms')"),
 ("enabled=(self.cfg.get(kind) if kind in ('telegram','prognosis')","enabled=(self.cfg.get('alarms') if kind=='alarm' else self.cfg.get(kind) if kind in ('telegram','prognosis')")
])
change('rotation.py',[
 ("            if k=='frame':","""            if k=='alarm' and self.cfg.get('alarms'):
                write('alarms',['datetime_local','timestamp','event_id','rule','channel','state','rms_g','acknowledged_by'],
                      [[readable_timestamp(obj['timestamp']),obj['timestamp'],obj['id'],obj['name'],obj['channel'],obj['state'],obj['rms'],obj.get('acknowledged_by','')]])
            if k=='frame':""")
])
change('playback.py',[
 ('prognosis_a|prognosis_b|usage)$','prognosis_a|prognosis_b|usage|alarms)$')
])
change('simulator.py',[
 ("        if fault=='Speed ramp' and s.running: rpm*=.5+.5*((i%80)/79)",
 """        sweep=c.get('simulator_sweep',{})
        if sweep.get('enabled') and s.running:
            phase=(i*.05/sweep['seconds'])%1
            rpm=sweep['min']+(sweep['max']-sweep['min'])*(1-abs(2*phase-1))
        elif fault=='Speed ramp' and s.running: rpm*=.5+.5*((i%80)/79)""")
])
change('ui/app.js',[
 ("let currentUser=", (here/'analysis_ui.js').read_text(encoding='utf-8')+'\nlet currentUser='),
 ("n.Configuration=isEngineer()?[...nav.Configuration,'Change Password']:['System Monitor','Change Password'];",
  "n.Configuration=isEngineer()?[...nav.Configuration,'Drivetrain Calculator','Vibration Alarms','Simulator Sweep','Change Password']:['System Monitor','Drivetrain Calculator','Vibration Alarms','Change Password'];"),
 ("function configPage(){if(page==='Change Password')",
  "function configPage(){if(page==='Drivetrain Calculator'){drivetrainPage();return}if(page==='Vibration Alarms'){alarmPage();return}if(page==='Simulator Sweep'){sweepPage();return}if(page==='Change Password')"),
 ("['prognosis','Prognosis A/B & usage · row-wise CSV']","['prognosis','Prognosis A/B & usage · row-wise CSV'],['alarms','Vibration alarm events · CSV']"),
 ("function integrationStatus(){networkStatus();","function integrationStatus(){networkStatus();alarmStatus();"),
 ("async function persistGraph(key,o){if(key==='inspection')return;","async function persistGraph(key,o){if(!isEngineer()||key==='inspection')return;"),
 ("btn('pb-load','Load','primary')","sel('pb-unit','Vibration units',[['native','Native'],...VIB_UNITS],'native')+btn('pb-load','Load','primary')"),
 ("const a=await api('history',{op:'read_time',file:$('pb-file').value,columns:columns(),start:t,window:+$('pb-window').value,label:$('pb-filter').value});","let a=await api('history',{op:'read_time',file:$('pb-file').value,columns:columns(),start:t,window:+$('pb-window').value,label:$('pb-filter').value});\n     a=playbackUnits(a);"),
 ("on('pb-time','change',stopTimestampPlayback);","on('pb-time','change',stopTimestampPlayback);on('pb-unit','change',()=>action(async()=>{stopTimestampPlayback();if(playbackRange)await read(getTime())}));")
])
# Raw playback timestamps are epoch milliseconds; only FFT endpoints use peak/RMS adjustment.
print('V1.0 analysis, alarms and simulator patch applied')
