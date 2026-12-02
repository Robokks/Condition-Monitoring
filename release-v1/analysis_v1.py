"""Optional calibrated analysis aids. Monitoring only; no machine control output."""
import math
from collections import deque
from threading import Lock
import numpy as np

def number(x,label):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x):raise ValueError('Invalid '+label)
    return float(x)
def teeth(x):
    if type(x) is not int or not 1<=x<=10000:raise ValueError('Teeth must be positive integers')
    return x
def gear_calculation(d):
    mode=d.get('mode')
    if mode=='External mesh':
        a,b=teeth(d['driver']),teeth(d['driven']);rpm=number(d['rpm'],'RPM')
        return {'driven_rpm':-rpm*a/b,'mesh_hz':abs(rpm)*a/60,'ratio':b/a}
    if mode=='Simple planetary':
        s,r,p=(teeth(d[k]) for k in ('sun','ring','planet'))
        if r!=s+2*p:raise ValueError('Simple planetary geometry inconsistent: ring must equal sun + 2 × planet. Use verified drawing or measured relative shaft speeds.')
        speeds={k:d.get(k+'_rpm') for k in ('sun','ring','carrier')}
        missing=[k for k,v in speeds.items() if v is None]
        if len(missing)!=1:raise ValueError('Enter exactly two shaft speeds')
        for k,v in speeds.items():
            if v is not None:speeds[k]=number(v,k+' RPM')
        k=missing[0]
        if k=='sun':speeds[k]=((s+r)*speeds['carrier']-r*speeds['ring'])/s
        elif k=='ring':speeds[k]=((s+r)*speeds['carrier']-s*speeds['sun'])/r
        else:speeds[k]=(s*speeds['sun']+r*speeds['ring'])/(s+r)
        return {**{k+'_rpm':v for k,v in speeds.items()},'mesh_hz':abs(speeds['sun']-speeds['carrier'])*s/60,'planet_relative_rpm':-(speeds['sun']-speeds['carrier'])*s/p}
    if mode=='Symmetric differential':
        left=number(d['left_rpm'],'Left RPM');right=number(d['right_rpm'],'Right RPM')
        carrier=(left+right)/2
        return {'carrier_rpm':carrier,'left_relative_rpm':left-carrier,'right_relative_rpm':right-carrier}
    if mode=='Measured relative mesh':
        a=teeth(d['driver']);rpm=number(d['rpm'],'Shaft RPM');carrier=number(d['carrier_rpm'],'Carrier RPM')
        return {'mesh_hz':abs(rpm-carrier)*a/60}
    raise ValueError('Unknown drivetrain calculation')

def normalize_v1(c):
    a=c.get('vibration_alarms',[])
    if not isinstance(a,list) or len(a)>100:raise ValueError('Maximum 100 vibration alarm rules')
    seen=set();ids={m['id'] for m in c['tag_meta'].values()}
    for rule in a:
        if not isinstance(rule,dict):raise ValueError('Invalid alarm rule')
        name=rule.get('name')
        if not isinstance(name,str) or not name.strip() or len(name)>80 or name in seen:raise ValueError('Unique alarm rule name required')
        seen.add(name)
        if type(rule.get('channel')) is not int or not 1<=rule['channel']<=6 or type(rule.get('enabled')) is not bool:raise ValueError('Invalid alarm channel or enable')
        w=number(rule.get('warning'),'warning');h=number(rule.get('critical'),'critical')
        if not 0<w<h:raise ValueError('Require 0 < warning < critical (g RMS)')
        for field in ('rpm','load','gear'):
            tag=rule.get(field+'_id','')
            if tag and tag not in ids:raise ValueError('Alarm references unknown parameter ID')
            if field!='gear':
                lo=number(rule.get(field+'_min',0),field+' minimum');hi=number(rule.get(field+'_max',0),field+' maximum')
                if tag and lo>hi:raise ValueError('Invalid alarm range')
            elif tag:number(rule.get('gear_value'), 'gear')
    c['vibration_alarms']=a
    sweep=c.get('simulator_sweep',{'enabled':False,'min':600,'max':2500,'seconds':60})
    if not isinstance(sweep,dict) or type(sweep.get('enabled')) is not bool:raise ValueError('Invalid sweep')
    lo,hi,duration=(number(sweep.get(k),k) for k in ('min','max','seconds'))
    if not 600<=lo<hi<=2500 or not 2<=duration<=3600:raise ValueError('Sweep range 600–2500 RPM, period 2–3600 s')
    c['simulator_sweep']=sweep
    return c

class AlarmMonitor:
    def __init__(self,c):
        self.rules=c.get('vibration_alarms',[]);self.indices={m['id']:i for i,t in enumerate(c['tags']) for m in [c['tag_meta'][t]]}
        self.active={};self.events=deque(maxlen=2000);self.lock=Lock();self.seq=0
    def process(self,r,history):
        if not self.rules:return []
        t=r['t'];h=[x for x in history if t<=x[1]<t+1]
        context_ok=(len(h)>=18 and h[0][1]-t<=.12 and t+1-h[-1][1]<=.15 and all(b[0]==a[0]+1 and b[1]-a[1]<=.12 for a,b in zip(h,h[1:])))
        rms=np.sqrt(np.mean(np.asarray(r['waveform'])**2,axis=1))
        changes=[]
        with self.lock:
            for rule in self.rules:
                if not rule['enabled']:continue
                name=rule['name'];v=float(rms[rule['channel']-1]);state='OK'
                scoped=any(rule.get(k+'_id') for k in ('rpm','load','gear'))
                if scoped and not context_ok:state='MISSING CONTEXT'
                elif scoped:
                    for field in ('rpm','load','gear'):
                        tag=rule.get(field+'_id')
                        if not tag:continue
                        vals=[x[2][self.indices[tag]] for x in h]
                        if field=='gear':
                            if any(x!=rule['gear_value'] for x in vals):state='OUTSIDE RANGE'
                        elif min(vals)<rule[field+'_min'] or max(vals)>rule[field+'_max']:state='OUTSIDE RANGE'
                if state=='OK':state='CRITICAL' if v>=rule['critical'] else 'WARNING' if v>=rule['warning'] else 'OK'
                previous=self.active.get(name)
                if previous is None or previous['state']!=state:
                    self.seq+=1
                    event={'id':self.seq,'timestamp':t,'name':name,'channel':rule['channel'],'state':state,'rms':v,'acknowledged':False}
                    self.events.append(event);changes.append(event.copy())
                    self.active[name]=event.copy()
                else:previous['rms']=v
        return changes
    def snapshot(self):
        with self.lock:return {'active':[a.copy() for a in self.active.values()],'events':[a.copy() for a in self.events]}
    def acknowledge(self,event_id,actor):
        with self.lock:
            for event in self.events:
                if event['id']==event_id:
                    event['acknowledged']=True;event['acknowledged_by']=actor
                    if self.active.get(event['name'],{}).get('id')==event_id:self.active[event['name']].update(acknowledged=True,acknowledged_by=actor)
                    return event.copy()
            raise ValueError('Alarm event no longer available')
