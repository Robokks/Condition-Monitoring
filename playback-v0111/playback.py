"""Bounded timestamp playback of a recorded stream, including rotated parts."""
import csv, math, re, bisect, threading
from pathlib import Path
from collections import OrderedDict
import numpy as np

_PART=re.compile(r'^(.*)_(?:part)?(\d{4,})$')
_STREAM=re.compile(r'(^|_)(telegram|vibration|features|prognosis_a|prognosis_b|usage)$')
_cache=OrderedDict()
_lock=threading.Lock()

def parts(reader,relative):
    p=reader.path(relative)
    m=_PART.fullmatch(p.stem)
    if not m or not _STREAM.search(m[1]):return [p]
    files=[]
    for candidate in p.parent.iterdir():
        q=_PART.fullmatch(candidate.stem)
        if candidate.suffix.lower()==p.suffix.lower() and q and q[1]==m[1]:
            files.append((int(q[2]),reader.path(str(candidate.relative_to(reader.root)))))
    if len(files)>10000:raise ValueError('Too many recording parts')
    files.sort()
    if len({x[0] for x in files})!=len(files):raise ValueError('Duplicate recording part numbers')
    return [x[1] for x in files]

def number(v):
    try:
        x=float(v)
        return x if math.isfinite(x) else None
    except (ValueError,TypeError):return None

def csv_index(path):
    stat=path.stat();key=(str(path),stat.st_size,stat.st_mtime_ns)
    with _lock:
        if key in _cache:
            _cache.move_to_end(key);return _cache[key]
    with path.open('r',encoding='utf-8-sig',newline='') as f:
        rows=csv.reader(iter(f.readline,''));header=next(rows,[])
        if len(set(header))!=len(header) or 'timestamp' not in header:raise ValueError('Unique CSV columns and timestamp required')
        j=header.index('timestamp');marks=[];first=last=None;n=0
        while True:
            pos=f.tell()
            try:row=next(rows)
            except StopIteration:break
            if len(row)!=len(header):raise ValueError('Incomplete CSV row')
            t=number(row[j])
            if t is None:raise ValueError('Invalid timestamp')
            if last is not None and t<last:raise ValueError('CSV timestamps are out of order')
            if first is None:first=t
            if n%1024==0:marks.append((t,pos))
            last=t;n+=1
        result=(header,marks,first,last)
    if path.stat().st_mtime_ns!=stat.st_mtime_ns or path.stat().st_size!=stat.st_size:raise ValueError('Recording is still changing; stop recording before playback')
    with _lock:
        _cache[key]=result
        while len(_cache)>16:_cache.popitem(last=False)
    return result

def tdms_info(path,columns):
    from nptdms import TdmsFile
    with TdmsFile.open(path) as f:
        names=[g.name+'/'+c.name for g in f.groups() for c in g.channels() if g.name!='Context']
        if not columns:columns=[names[0]] if names else []
        if not columns or any(x not in names for x in columns):raise ValueError('Select recorded TDMS channels')
        kind=columns[0].split('_CH',1)[0]
        if kind not in ('raw','fft','power','envelope') or any(x.split('_CH',1)[0]!=kind for x in columns):raise ValueError('Select channels of one recording type')
        ctx=f['Context'];tsname=kind+'_timestamp'
        stamp=np.asarray(ctx[tsname if tsname in [c.name for c in ctx.channels()] else 'timestamp'][:],dtype=float)
        count=10000 if kind=='raw' else 5001
        if not np.isfinite(stamp).all() or (np.diff(stamp)<0).any():raise ValueError('Invalid frame timestamps')
        for name in columns:
            g,ch=name.split('/',1)
            if len(f[g][ch])!=len(stamp)*count:raise ValueError('Recorded channel does not align with frame timestamps')
        return names,kind,stamp,count

def timeline(reader,relative,columns=None):
    files=parts(reader,relative);bounds=[];names=None;kind=None
    for p in files:
        if p.suffix.lower()=='.csv':
            h,_,a,b=csv_index(p);n=[x for x in h if x!='timestamp'];k='csv'
        else:
            n,k,t,_=tdms_info(p,columns)
            a=float(t[0]) if len(t) else None;b=float(t[-1]) if len(t) else None
        if names is None:names=n;kind=k
        if a is not None:bounds.append((a,b))
    if not bounds:raise ValueError('No timestamped records')
    return {'start':min(x[0] for x in bounds),'end':max(x[1] for x in bounds),'columns':names,'kind':kind,'parts':len(files)}

def read_time(reader,relative,columns,start,window=1,label=''):
    if not isinstance(columns,list) or not 1<=len(columns)<=16 or any(not isinstance(x,str) for x in columns):raise ValueError('Choose 1–16 channels')
    start=float(start);window=float(window)
    if not math.isfinite(start) or not math.isfinite(window) or not .05<=window<=60:raise ValueError('Invalid playback time/window')
    files=parts(reader,relative);end=start+window
    if files[0].suffix.lower()=='.csv':
        vals={c:[] for c in columns};times=[];next_time=None
        for p in files:
            header,marks,a,b=csv_index(p)
            if any(c not in header or c=='timestamp' for c in columns):raise ValueError('Unknown recorded column')
            if a is None or b<start:continue
            if a>=end:next_time=a;break
            j=header.index('timestamp');indices=[header.index(c) for c in columns]
            label_j=next((header.index(k) for k in ('parameter','relationship','mesh_or_bearing') if k in header),None)
            ix=max(0,bisect.bisect_left([x[0] for x in marks],start)-1)
            with p.open('r',encoding='utf-8-sig',newline='') as f:
                f.seek(marks[ix][1]);rows=csv.reader(iter(f.readline,''))
                for row in rows:
                    if len(row)!=len(header):raise ValueError('Incomplete CSV row')
                    t=number(row[j])
                    if t is None:raise ValueError('Invalid timestamp')
                    if t<start:continue
                    if t>=end:next_time=t;break
                    if label and label_j is not None and label.casefold() not in row[label_j].casefold():continue
                    if len(times)>=10000:raise ValueError('Too many rows in time window; use a shorter window or filter')
                    times.append(t*1000)
                    for c,i in zip(columns,indices):vals[c].append(number(row[i]))
            if next_time is not None:break
        return {'timestamp':times[0]/1000 if times else start,'next':next_time,'axis':'Recorded timestamp','date_axis':True,
                'series':[{'name':c,'x':times,'y':v} for c,v in vals.items()]}
    # Pick earliest actual frame at/after requested timestamp, not an invented uniform timeline.
    chosen=None;later=None
    for p in files:
        _,kind,t,count=tdms_info(p,columns)
        i=int(np.searchsorted(t,start,side='left'))
        if i>=len(t):continue
        candidate=(float(t[i]),p,i,kind,count)
        if chosen is None or candidate[0]<chosen[0]:chosen=candidate
    if chosen is None:return {'timestamp':start,'next':None,'axis':'Recorded timestamp','date_axis':True,'series':[]}
    stamp,p,i,kind,count=chosen
    for q in files:
        _,_,t,_=tdms_info(q,columns)
        k=int(np.searchsorted(t,stamp,side='right'))
        if k<len(t):later=float(t[k]) if later is None else min(later,float(t[k]))
    from nptdms import TdmsFile
    series=[]
    with TdmsFile.open(p) as f:
        for name in columns:
            g,ch=name.split('/',1);c=f[g][ch];a=np.asarray(c[i*count:(i+1)*count],dtype=float)
            dx=float(c.properties.get('wf_increment',0))
            if not math.isfinite(dx) or dx<=0:raise ValueError('Missing sample/bin interval')
            x=stamp*1000+np.arange(count)*dx*1000 if kind=='raw' else np.arange(count)*dx
            series.append({'name':name+' ('+str(c.properties.get('unit_string',''))+')','x':x,'y':a})
    return {'timestamp':stamp,'next':later,'axis':'Recorded timestamp' if kind=='raw' else 'Frequency (Hz)',
            'date_axis':kind=='raw','series':series}
