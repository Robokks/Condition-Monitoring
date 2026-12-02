"""Independent resource monitoring and read-only LabVIEW test control."""
import csv, io, re, time, threading
from pathlib import Path
from dataclasses import dataclass, asdict
import psutil

FIELDS=['command_id','test_id','command','file_name']
SAFE=re.compile(r'[A-Za-z0-9_-]{1,64}')

@dataclass(frozen=True)
class Command:
    command_id:int
    test_id:str
    command:str
    file_name:str

def normalize_control(c):
    v=c.get('labview_control',{})
    if not isinstance(v,dict):raise ValueError('Invalid LabVIEW control settings')
    enabled=v.get('enabled',False);path=v.get('csv_path','');source=v.get('source','DataSocket')
    if type(enabled) is not bool or not isinstance(path,str) or len(path)>2048 or any(ord(x)<32 for x in path):
        raise ValueError('Invalid LabVIEW control settings')
    if source not in ('DataSocket','Simulator'):raise ValueError('Invalid LabVIEW source')
    if enabled and (not Path(path).is_absolute() or Path(path).suffix.lower()!='.csv'):
        raise ValueError('Select an absolute CSV command path')
    c['labview_control']={'enabled':enabled,'csv_path':path,'source':source}
    return c

def read_command(path):
    with Path(path).open('rb') as f:raw=f.read(65537)
    if len(raw)>65536 or not raw.endswith(b'\n'):raise ValueError('CSV too large or incomplete')
    rows=list(csv.reader(io.StringIO(raw.decode('utf-8-sig'),newline=''),strict=True))
    if len(rows)!=2 or rows[0]!=FIELDS or len(rows[1])!=4:raise ValueError('Expected one header and one command row')
    i,test,action,name=rows[1]
    if not re.fullmatch(r'[0-9]{1,19}',i) or not 0<=int(i)<=2**63-1:raise ValueError('Invalid command ID')
    if not SAFE.fullmatch(test) or action not in ('START','STOP'):raise ValueError('Invalid test ID or command')
    if (action=='START' or name) and not SAFE.fullmatch(name):raise ValueError('Invalid file prefix: use 1–64 letters, digits, underscores or hyphens')
    return Command(int(i),test,action,name)

class CSVControl:
    def __init__(self,rt):
        self.rt=rt;self.signature=None;self.last=None;self.pending=None;self.active=None
        self.status='Disabled';self.error='';self.gaps=0;self.last_seen=None
        self.stop_event=threading.Event();self.thread=None
    def snapshot(self):
        return {'enabled':self.rt.c['labview_control']['enabled'],'status':self.status,'error':self.error,
                'command_id':str(self.last) if self.last is not None else None,'test_id':self.active.test_id if self.active else None,
                'file_name':self.active.file_name if self.active else None,'missed_ids':self.gaps,'last_seen':self.last_seen,
                'pending':self.pending.test_id if self.pending else None}
    def poll(self):
        rt=self.rt
        with rt.lock:
            cfg=dict(rt.c['labview_control']);sig=(cfg['enabled'],cfg['csv_path'],cfg['source'])
            if self.signature!=sig:
                self.signature=sig;self.last=None;self.pending=None;self.active=None;self.gaps=0;self.last_seen=None;self.error=''
                self.status='Waiting for initial snapshot' if cfg['enabled'] else 'Disabled'
            if not cfg['enabled']:return
        try:cmd=read_command(cfg['csv_path'])
        except (OSError,ValueError,UnicodeError,csv.Error) as exc:
            with rt.lock:self.error=str(exc)
            return
        with rt.lock:
            if rt.c['labview_control']!=cfg or self.stop_event.is_set():return
            self.last_seen=time.time()
            rt._retire_failed()
            if self.active and not rt.session:
                self.active=None;self.status='Acquisition ended; waiting for new START'
            if self.last is None:
                self.last=cmd.command_id;self.error=''
                self.status='Armed; waiting for new command (existing snapshot not replayed)';return
            if cmd.command_id<self.last:
                self.error='Command ID moved backwards; re-arm while stopped';return
            if cmd.command_id>self.last:
                self.error='';self.gaps+=max(0,cmd.command_id-self.last-1);self.last=cmd.command_id
                self.pending=None
                if cmd.command=='STOP':
                    if self.active and self.active.test_id==cmd.test_id:
                        rt.stop();self.active=None;self.status='STOP accepted; draining recording'
                    elif self.active:self.error='STOP ignored: test ID does not match active test'
                    else:self.status='Stopped; waiting for START'
                    return
                if rt.session:
                    self.error='START ignored: another acquisition is running; STOP it first';return
                self.pending=cmd
            if self.pending:
                if rt.retired and (rt.retired.rx.is_alive() or rt.retired.work.is_alive()):
                    self.status='Waiting for previous recording to finish';return
                current=self.pending;self.pending=None
                try:
                    rt.start(cfg['source'],external=True,filename=current.file_name,test_id=current.test_id,command_id=current.command_id)
                    self.active=current;self.status='START accepted; acquisition running';self.error=''
                except Exception as exc:
                    self.status='START failed; issue new command ID to retry';self.error=str(exc)
    def loop(self):
        while not self.stop_event.is_set():
            try:self.poll()
            except Exception as exc:
                with self.rt.lock:self.error=str(exc)
            self.stop_event.wait(.5)
    def start(self):
        if self.thread and self.thread.is_alive():return
        self.thread=threading.Thread(target=self.loop,daemon=True,name='LabVIEW-CSV');self.thread.start()
    def close(self):
        self.stop_event.set()
        if self.thread:self.thread.join(2)

class ResourceMonitor:
    def __init__(self,rt):
        self.rt=rt;self.process=psutil.Process();self.data={};self.last_io=None
        self.stop_event=threading.Event();self.thread=None
        psutil.cpu_percent(None);self.process.cpu_percent(None)
    def snapshot(self):return self.data.copy()
    def sample(self):
        c=self.rt.c;now=time.monotonic();mem=psutil.virtual_memory();cores=psutil.cpu_count(logical=True) or 1
        cpu=psutil.cpu_percent(None)
        d={'timestamp':time.time(),'cpu_percent':cpu,'app_cpu_percent':self.process.cpu_percent(None)/cores,
           'ram_percent':mem.percent,'app_ram_bytes':self.process.memory_info().rss,
           'ram_total_bytes':mem.total,'ram_available_bytes':mem.available,
           'disk_read_bps':None,'disk_write_bps':None}
        try:
            path=Path(c['recording'].get('folder') or self.rt.root).expanduser().absolute()
            while not path.exists() and path!=path.parent:path=path.parent
            disk=psutil.disk_usage(str(path));reserve=int(c['recording'].get('min_free_mb',0))*1024**2
            d.update(disk_path=str(path),disk_total_bytes=disk.total,disk_free_bytes=disk.free,
                     disk_percent=disk.percent,disk_warning=disk.percent>=90 or bool(reserve and disk.free<reserve))
        except (OSError,ValueError) as exc:d['disk_error']=str(exc)
        try:
            di=psutil.disk_io_counters()
            if di:
                if self.last_io:
                    old,stamp=self.last_io;dt=max(.001,now-stamp)
                    d['disk_read_bps']=max(0,di.read_bytes-old.read_bytes)/dt
                    d['disk_write_bps']=max(0,di.write_bytes-old.write_bytes)/dt
                self.last_io=(di,now)
        except (OSError,RuntimeError):pass
        d['cpu_warning']=cpu>=85;d['ram_warning']=mem.percent>=90;self.data=d;return d
    def loop(self):
        while not self.stop_event.wait(1):
            try:self.sample()
            except Exception as exc:self.data={'error':str(exc),'timestamp':time.time()}
    def start(self):
        if self.thread and self.thread.is_alive():return
        self.thread=threading.Thread(target=self.loop,daemon=True,name='System-Monitor');self.thread.start()
    def close(self):
        self.stop_event.set()
        if self.thread:self.thread.join(2)
