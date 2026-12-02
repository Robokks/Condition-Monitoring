"""Per-file rotation helpers. CSV limits are measured in encoded bytes."""
import csv, io, time
from pathlib import Path
from security_utils import safe_csv_cell

def csv_bytes(row):
    s=io.StringIO(newline='')
    csv.writer(s).writerow([safe_csv_cell(v) for v in row])
    return s.getvalue().encode('utf-8')

class RotatingCSV:
    def __init__(self,folder,prefix,name,limit,seconds):
        self.folder=Path(folder);self.prefix=prefix;self.name=name;self.limit=limit;self.seconds=seconds
        self.part=0;self.f=None;self.size=0;self.rows=0;self.started=0
    def path(self):
        suffix=f'_{self.part:04d}' if self.limit or self.seconds else ''
        return self.folder/(self.prefix+self.name+suffix+'.csv')
    def close(self):
        if self.f:self.f.close();self.f=None
    def open(self,header):
        self.part+=1;self.f=self.path().open('xb');self.started=time.monotonic();self.rows=0
        self.f.write(header);self.size=len(header)
    def write(self,header,rows):
        head=csv_bytes(header)
        for row in rows:
            line=csv_bytes(row)
            if self.f and self.rows and ((self.limit and self.size+len(line)>self.limit) or (self.seconds and time.monotonic()-self.started>=self.seconds)):
                self.close()
            if not self.f:self.open(head)
            self.f.write(line);self.size+=len(line);self.rows+=1
        if self.f:self.f.flush()

def run_recording(self):
    """One bounded writer; never split a CSV row or a TDMS acquisition segment."""
    import queue, shutil
    import numpy as np
    writers={};td=None;tdfile=None;tdpath=None;part=0;started=0;segments=0;checked=0
    def close_td():
        nonlocal td,tdfile
        try:
            if td:td.close()
        finally:
            if tdfile:tdfile.close()
            td=None;tdfile=None
    def write(name,header,rows):
        if name not in writers:writers[name]=RotatingCSV(self.dir,self.prefix,name,self.rotate_bytes,self.rotate_s)
        writers[name].write(header,rows)
    def ensure_td():
        nonlocal td,tdfile,tdpath,part,started,segments
        from nptdms import TdmsWriter
        if td and segments and ((self.rotate_bytes and tdfile.tell()>=self.rotate_bytes) or (self.rotate_s and time.monotonic()-started>=self.rotate_s)):
            close_td()
        if not td:
            part+=1;suffix=f'_{part:04d}' if self.rotate_bytes or self.rotate_s else ''
            tdpath=self.dir/(self.prefix+'vibration'+suffix+'.tdms')
            tdfile=tdpath.open('xb')
            td=TdmsWriter(tdfile);td.open();started=time.monotonic();segments=0
    try:
        while not self.closed or not self.q.empty():
            try:k,obj=self.q.get(timeout=.1)
            except queue.Empty:continue
            now=time.monotonic()
            if now-checked>=1:
                self.disk_free=shutil.disk_usage(self.dir).free;checked=now
                if self.min_free and self.disk_free<self.min_free:raise OSError('Recording stopped: free disk space below configured reserve')
            if k=='telegram' and self.cfg.get('telegram'):
                write('telegram',['sequence','timestamp',*self.c['tags']],[obj])
            if k=='prognosis' and self.cfg.get('prognosis'):
                stamp,rows,rel,u=obj
                write('prognosis_a',['timestamp','parameter','current','min','max','mean','std','slope_per_s','status'],[(stamp,*r) for r in rows])
                write('prognosis_b',['timestamp','relationship','correlation'],[(stamp,*r) for r in rel])
                write('usage',['timestamp','running_s','revolutions','overload_s','missing','records'],[(stamp,*[u.get(x,'') for x in ('running_s','revolutions','overload_s','missing','records')])])
            if k=='frame':
                r=obj;s=r['spectrum'];seq=r['seq'];t=r['t']
                if self.cfg.get('features'):
                    write('features',['frame','timestamp','type','mesh_or_bearing','channel','feature','expected_hz','peak_hz','amplitude','quality'],[(seq,t,*x) for x in r['features']])
                if any(self.cfg.get(x) for x in ('raw','fft','power','envelope')):
                    from nptdms import ChannelObject
                    channels=[];context=[]
                    for key,arr,unit,dx in [('fft',None if s is None else s.amplitude,'g peak',1.),('power',None if s is None else s.power,'g^2/bin',1.),('envelope',None if s is None else s.envelope,'g peak',1.),('raw',r['waveform'],'g',1/self.c['sample_rate'])]:
                        if self.cfg.get(key) and arr is not None:
                            context.append(ChannelObject('Context',key+'_timestamp',np.array([t],dtype=float)))
                            for i,row in enumerate(arr):
                                channels.append(ChannelObject(f'{key}_CH{i+1}','values',row,properties={'unit_string':unit,'wf_increment':dx}))
                    if channels:
                        ensure_td()
                        td.write_segment([ChannelObject('Context','frame',np.array([seq],dtype=np.int64)),ChannelObject('Context','timestamp',np.array([t])),*context,*channels])
                        tdfile.flush();segments+=1
    except Exception as e:
        self.error=str(e);self.closed=True;self.dropped+=self.q.qsize()+1
    finally:
        try:close_td()
        except Exception as e:self.error=self.error or str(e)
        for writer in writers.values():
            try:writer.close()
            except Exception as e:self.error=self.error or str(e)
