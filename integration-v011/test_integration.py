import csv,copy,time
import pytest
from integration import read_command, normalize_control
from web_desktop import Runtime,make_config

def snapshot(path,i,test,action,prefix=''):
    tmp=path.with_suffix('.tmp')
    with tmp.open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(['command_id','test_id','command','file_name']);w.writerow([i,test,action,prefix])
    tmp.replace(path)

def test_read_only_start_stop_and_prefix(tmp_path):
    rt=Runtime(tmp_path/'app');p=tmp_path/'test.csv'
    c=copy.deepcopy(rt.c);c['labview_control']={'enabled':True,'csv_path':str(p),'source':'Simulator'}
    c['recording'].update(folder=str(tmp_path/'logs'),telegram=True)
    rt.save(c)
    snapshot(p,10,'old','START','stale')
    ctl=rt.csv_control;ctl.poll()
    assert rt.session is None and ctl.last==10
    with pytest.raises(ValueError):rt.start('Simulator')
    snapshot(p,11,'T1','START','GB_Test_01');before=p.read_bytes();ctl.poll()
    assert rt.session and rt.session.c['recording']['file_name']=='GB_Test_01'
    assert rt.session.c['test_context']['test_id']=='T1'
    assert rt.c['recording']['file_name']!='GB_Test_01' and p.read_bytes()==before
    session=rt.session
    try:
        ctl.poll();assert rt.session is session
        time.sleep(.2)
        snapshot(p,12,'T2','STOP');ctl.poll();assert rt.session is session
        snapshot(p,13,'T1','STOP');before=p.read_bytes();ctl.poll()
        assert rt.session is None and p.read_bytes()==before
    finally:
        rt.stop();session.rx.join(5);session.work.join(10)
    assert not session.work.is_alive()
    assert list(session.recorder.dir.glob('GB_Test_01_telegram.csv'))
    assert not session.recorder.error

def test_incomplete_snapshot_and_path(tmp_path):
    p=tmp_path/'test.csv';snapshot(p,1,'T1','START','good')
    assert read_command(p).file_name=='good'
    p.write_bytes(b'command_id,test_id,command,file_name\n2,T1,START,partial')
    with pytest.raises(ValueError):read_command(p)
    snapshot(p,2,'T1','START','../bad')
    with pytest.raises(ValueError):read_command(p)
    c=make_config();c['labview_control']={'enabled':True,'csv_path':'relative.csv'}
    with pytest.raises(ValueError):normalize_control(c)

def test_resource_sample(tmp_path):
    rt=Runtime(tmp_path);a=rt.resources.sample()
    assert 0<=a['cpu_percent']<=100 and a['app_ram_bytes']>0
    assert a['disk_total_bytes']>=a['disk_free_bytes']>=0
    assert rt.state('status')['system']['timestamp']==a['timestamp']
    assert not rt.state('status')['labview_control']['enabled']
