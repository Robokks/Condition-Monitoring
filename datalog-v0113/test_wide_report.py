import csv,math
from datetime import datetime
import numpy as np
import pytest
from wide_report import WideReport,A_FIELDS,B_FIELDS
from web_desktop import make_config
from recording import Recorder
from engine import Process
from extensions import HistoricalReader
from playback import timeline,read_time

def read_csv(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def test_wide_one_row_per_snapshot_and_missing_data():
    report=WideReport(A_FIELDS)
    assert report.encode(1700000000,[]) is None
    header,row=report.encode(1700000000,[('RPM',1500,1400,1600,1500,5,np.nan,'OK'),('Oil',60,59,61,60,1,0,'NO LIMIT')])
    d=dict(zip(header,row))
    assert d['RPM | Current']==1500 and d['Oil | Max']==61
    assert d['RPM | Slope per s']=='' and d['RPM | Status']=='OK'
    assert datetime.fromisoformat(d['datetime_local']).timestamp()==1700000000
    h,r=report.encode(1700000001,[('Oil',61,59,61,60,1,0,'OK')])
    assert h==header and len(r)==len(header) and dict(zip(h,r))['RPM | Current']==''
    with pytest.raises(ValueError):report.encode(1700000002,[('unexpected',1,1,1,1,0,0,'OK')])

def test_actual_recording_and_timestamp_playback(tmp_path):
    c=make_config();c['recording'].update(folder=str(tmp_path),prognosis=True,file_name='AL',rotate_mb=1)
    r=Recorder(c);p=Process(c);st=1700000000
    try:
        r.offer('prognosis',(st-1,[],[],{}))
        for i in range(3):
            p.update(np.r_[i,st+i,np.arange(len(c['tags']))+i])
            a,b,u=p.report();r.offer('prognosis',(st+i,a,b,u))
    finally:r.close()
    assert not r.error
    pa=next(r.dir.glob('AL_prognosis_a_*.csv'));pb=next(r.dir.glob('AL_prognosis_b_*.csv'))
    a=read_csv(pa);b=read_csv(pb)
    assert len(a)==len(b)==3
    assert len(a[0])==2+7*len(c['tags'])
    assert len(b[0])==2+len(c['relationships'])
    assert [float(x['timestamp']) for x in a]==[st,st+1,st+2]
    assert float(a[0]['Input RPM | Current'])==0
    assert float(a[2]['Input RPM | Max'])==2
    assert a[0]['Input RPM | Slope per s']==''
    assert all(len(row)==len(a[0]) for row in a)
    h=HistoricalReader(tmp_path);name=str(pa.relative_to(tmp_path))
    t=timeline(h,name);assert 'datetime_local' not in t['columns']
    assert 'Input RPM | Status' not in t['columns']
    s=read_time(h,name,['Input RPM | Current','Input RPM | Mean'],st,3)
    assert s['series'][0]['y']==[0,1,2]
    assert s['series'][0]['x']==[st*1000,(st+1)*1000,(st+2)*1000]

def test_wide_large_mapping():
    report=WideReport(A_FIELDS)
    names=[f'Parameter {i:04}' for i in range(1024)]
    header,row=report.encode(1700000000,[(name,i,i,i,i,0,math.nan,'NO LIMIT') for i,name in enumerate(names)])
    assert len(header)==len(row)==7170 and len(set(header))==7170
    assert dict(zip(header,row))['Parameter 1023 | Current']==1023
