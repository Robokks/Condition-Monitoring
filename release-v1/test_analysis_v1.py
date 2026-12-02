import copy
import numpy as np
import pytest
from analysis_v1 import gear_calculation,AlarmMonitor,normalize_v1
from web_desktop import make_config,normalize
from simulator import Plant,Settings

def test_drivetrain_reference_and_geometry_guard():
    a=gear_calculation(dict(mode='External mesh',driver=26,driven=36,rpm=2000))
    assert a['mesh_hz']==pytest.approx(866.6666667)
    assert a['driven_rpm']==pytest.approx(-1444.444444)
    a=gear_calculation(dict(mode='Simple planetary',sun=40,ring=100,planet=30,sun_rpm=1400,ring_rpm=0,carrier_rpm=None))
    assert a['carrier_rpm']==400 and a['mesh_hz']==pytest.approx(666.6666667)
    with pytest.raises(ValueError,match='geometry inconsistent'):
        gear_calculation(dict(mode='Simple planetary',sun=46,ring=114,planet=33,sun_rpm=2000,ring_rpm=0,carrier_rpm=None))
    assert gear_calculation(dict(mode='Symmetric differential',left_rpm=400,right_rpm=600))['carrier_rpm']==500

def test_alarm_context_and_ack():
    c=make_config();tag=c['tag_meta']['Input RPM']['id']
    c['vibration_alarms']=[dict(name='CH1 high',channel=1,enabled=True,warning=.5,critical=1,rpm_id=tag,rpm_min=600,rpm_max=2500)]
    c=normalize(c);m=AlarmMonitor(c);stamp=1700000000
    r=dict(t=stamp,waveform=np.ones((6,10000))*1.2)
    assert m.process(r,[])[0]['state']=='MISSING CONTEXT'
    v=np.zeros(len(c['tags']));v[c['tags'].index('Input RPM')]=1500
    h=[(i,stamp+i*.05,v.copy()) for i in range(20)]
    e=m.process(r,h)[0];assert e['state']=='CRITICAL'
    assert m.acknowledge(e['id'],'operator')['acknowledged']
    assert m.process(r,h)==[]
    r['waveform']*=.1;assert m.process(r,h)[0]['state']=='OK'

def test_sweep_simulator():
    c=make_config();c['simulator_sweep']={'enabled':True,'min':600,'max':2500,'seconds':2}
    c=normalize(c);p=Plant(c);samples=[]
    for i in range(21):
        for k,v in p.step(Settings(),1700000000):
            if k=='telegram':samples.append(v[2+c['tags'].index('Input RPM')])
    assert samples[0]==pytest.approx(600) and samples[-1]==pytest.approx(2500)
