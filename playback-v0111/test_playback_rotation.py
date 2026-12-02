import csv, time
import numpy as np
import pytest
from rotation import RotatingCSV
from playback import timeline,read_time
from extensions import HistoricalReader
from web_desktop import make_config,Runtime
from recording import Recorder
from engine import analyze

def test_per_file_rotation_and_timestamp_playback(tmp_path):
    w=RotatingCSV(tmp_path,'GB_','telegram',96,0)
    rows=[(1700000000+i*.05,i,'x'*12) for i in range(30)]
    w.write(['timestamp','RPM','text'],rows);w.close()
    files=sorted(tmp_path.glob('GB_telegram_*.csv'))
    assert len(files)>2 and files[0].name=='GB_telegram_0001.csv'
    assert all(p.stat().st_size<=96 for p in files)
    actual=[]
    for p in files:
        with p.open(newline='',encoding='utf-8') as f:
            rd=csv.reader(f);assert next(rd)==['timestamp','RPM','text'];actual.extend(list(rd))
    assert len(actual)==30
    reader=HistoricalReader(tmp_path)
    t=timeline(reader,files[0].name)
    assert t['parts']==len(files) and t['start']==1700000000
    result=read_time(reader,files[0].name,['RPM'],1700000000,1)
    assert result['series'][0]['y']==list(range(20))
    assert result['next']==pytest.approx(1700000001)
    assert result['series'][0]['x'][0]==1700000000000

def test_legacy_parts_and_timestamp_filter(tmp_path):
    for i in range(2):
        (tmp_path/f'GB_prognosis_a_part{i+1:04}.csv').write_text(f'timestamp,parameter,current\n{100+i},RPM,{i}\n{100+i},Oil,{i+10}\n')
    h=HistoricalReader(tmp_path)
    assert timeline(h,'GB_prognosis_a_part0001.csv')['parts']==2
    r=read_time(h,'GB_prognosis_a_part0001.csv',['current'],100,2,'Oil')
    assert r['series'][0]['y']==[10,11]

def test_timestamp_tdms_rotation(tmp_path):
    c=make_config();c['recording'].update(folder=str(tmp_path),raw=True,fft=True,rotate_mb=1,file_name='GB')
    r=Recorder(c);w=np.tile(np.sin(2*np.pi*100*np.arange(10000)/10000),(6,1))
    for i in range(5):r.offer('frame',analyze(np.r_[i+1,1700000000+i,w.ravel()],[],c))
    r.close();assert not r.error
    files=sorted(r.dir.glob('GB_vibration_*.tdms'));assert len(files)>1
    h=HistoricalReader(tmp_path);file=str(files[0].relative_to(tmp_path))
    t=timeline(h,file,['raw_CH1/values']);assert t['start']==1700000000 and t['end']==1700000004
    a=read_time(h,file,['raw_CH1/values'],1700000003);assert a['timestamp']==1700000003 and a['next']==1700000004
    assert a['series'][0]['x'][0]==1700000003000
    assert len(a['series'][0]['y'])==10000
    b=read_time(h,file,['fft_CH1/values'],1700000003)
    assert b['series'][0]['x'][100]==100
    assert b['series'][0]['y'][100]==pytest.approx(1)
    assert all(p.stat().st_size<3*1024**2 for p in files)

def test_network_monitor_rates(tmp_path):
    rt=Runtime(tmp_path);a=rt.resources.sample();time.sleep(.05);b=rt.resources.sample()
    assert 'network' in a and isinstance(b['network']['interfaces'],list)
    for i in b['network']['interfaces']:
        assert i['rx_bps'] is None or i['rx_bps']>=0
        assert i['tx_bps'] is None or i['tx_bps']>=0

def test_invalid_timestamp_rejected(tmp_path):
    (tmp_path/'bad.csv').write_text('timestamp,RPM\n2,20\n1,10\n')
    with pytest.raises(ValueError,match='out of order'):timeline(HistoricalReader(tmp_path),'bad.csv')
