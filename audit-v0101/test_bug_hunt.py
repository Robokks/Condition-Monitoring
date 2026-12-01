import copy,csv,time,threading
import numpy as np
import pytest
import session as session_module
from web_desktop import Runtime,make_config,normalize
from session import Session
from extensions import HistoricalReader
from recording import Recorder
STAMP=1700000000.
def telegram(i,c):return tuple([i,STAMP+i*.05]+[float(i)]*len(c['tags']))
def wait_until(fn,timeout=4):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if fn():return
        time.sleep(.02)
    assert fn()
def test_tuple_telegram_and_stop_flush(tmp_path,monkeypatch):
    c=make_config();c['recording'].update(folder=str(tmp_path),telegram=True)
    emitted=threading.Event()
    def source(stop,emit,c):
        for i in range(40):emit('telegram',telegram(i,c))
        emitted.set();stop.wait(5)
    monkeypatch.setattr(session_module,'datasocket',source)
    s=Session(c,'DataSocket');s.start();assert emitted.wait(2);s.stop.set();s.rx.join(3);s.work.join(5)
    assert not s.work.is_alive() and not s.last_error
    rows=list(csv.reader(next(s.recorder.dir.glob('*telegram.csv')).open()))
    assert len(rows)==41 and float(rows[-1][0])==39
    assert s.history_view[-1][0]==39
def test_stop_drains_pending_waveform(tmp_path,monkeypatch):
    c=make_config();c['recording'].update(folder=str(tmp_path),features=True)
    emitted=threading.Event()
    def source(stop,emit,c):
        for i in range(20):emit('telegram',telegram(i,c))
        emit('vibration',np.r_[1,STAMP,np.zeros(60000)]);emitted.set();stop.wait(5)
    monkeypatch.setattr(session_module,'datasocket',source)
    s=Session(c,'DataSocket');s.start();assert emitted.wait(2);s.stop.set();s.rx.join(3);s.work.join(5)
    assert not s.work.is_alive() and s.wseq==1
    assert next(s.recorder.dir.glob('*features.csv')).exists()
def test_failed_source_retires_and_can_restart(tmp_path,monkeypatch):
    def fail(*args):raise RuntimeError('Disconnected')
    monkeypatch.setattr(session_module,'datasocket',fail)
    rt=Runtime(tmp_path);rt.start('DataSocket');s=rt.session;s.rx.join(3);s.work.join(3)
    status=rt.state('status');assert not status['running'] and 'Disconnected' in status['error']
    rt.start('Simulator');rt.stop();rt.retired.rx.join(3);rt.retired.work.join(3)
def test_stopped_schema_change_clears_old_data(tmp_path):
    rt=Runtime(tmp_path);rt.start('Simulator');wait_until(lambda:bool(rt.state('telegram').get('history')));rt.stop();rt.retired.rx.join(3);rt.retired.work.join(3)
    c=copy.deepcopy(rt.c);c['tags'].append('New parameter');rt.save(c)
    result=rt.state('telegram');assert not result['latest'] and not result.get('history')
def test_rename_preserves_limit(tmp_path):
    rt=Runtime(tmp_path);c=copy.deepcopy(rt.c);i=c['tags'].index('Oil temperature');c['tags'][i]='Oil temp';c['tag_meta']['Oil temp']=c['tag_meta'].pop('Oil temperature');rt.save(c)
    assert rt.c['limits']['Oil temp']['high']==80 and 'Oil temperature' not in rt.c['limits']
@pytest.mark.parametrize('name',['timestamp','sequence','Timestamp',' sequence '])
def test_reserved_telegram_headers(name):
    c=make_config();c['tags'].append(name)
    with pytest.raises(ValueError,match='reserved'):normalize(c)
def test_invalid_limits_and_harmonics():
    c=make_config();c['limits']['Oil temperature']['high']=float('nan')
    with pytest.raises(ValueError):normalize(c)
    c=make_config();c['masters']['bmf'][0]['definitions'][0]['harmonics']=1.5
    with pytest.raises(ValueError):normalize(c)
def test_historical_duplicate_csv_header(tmp_path):
    (tmp_path/'bad.csv').write_text('timestamp,Speed,Speed\n1,10,20\n')
    with pytest.raises(ValueError,match='Duplicate'):HistoricalReader(tmp_path).read('bad.csv',['Speed'])
def test_recorder_failure_counts_lost_rows(tmp_path):
    c=make_config();c['recording'].update(folder=str(tmp_path),telegram=True)
    r=Recorder(c);r.closed=True;r.offer('telegram',telegram(0,c));r.close();assert r.dropped==1
