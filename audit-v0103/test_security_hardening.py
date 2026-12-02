import copy, csv, json, time, threading, urllib.request, urllib.error, http.cookiejar
import pytest
import numpy as np
from security_utils import safe_csv_cell, validate_dstp_url
from web_desktop import Runtime, Server, make_config
from recording import Recorder
from simulator import Controls
from extensions import HistoricalReader

@pytest.mark.parametrize('text',['=1+1','  =1+1','+1','-1','@SUM(A1)','\t=1','\n=1',"'=1"])
def test_csv_text_escaped(text):
    assert safe_csv_cell(text)=="'"+text
    assert safe_csv_cell(-1)==-1

def test_actual_csv_recording_escapes_header(tmp_path):
    c=make_config();c['tags'][0]='=1+1'
    c['recording'].update(folder=str(tmp_path),telegram=True)
    r=Recorder(c)
    r.offer('telegram',np.r_[1,1700000000,np.zeros(len(c['tags']))])
    r.close()
    assert not r.error
    with next(r.dir.glob('*telegram.csv')).open(newline='',encoding='utf-8') as f:
        header=next(csv.reader(f))
    assert header[2]=="'=1+1"

@pytest.mark.parametrize('url',['file:///C:/data.csv','http://example.invalid/tag','dstp://host','dstp://user:password@host/tag','dstp://host:99999/tag'])
def test_reject_non_dstp_or_invalid_url(url):
    with pytest.raises(ValueError):validate_dstp_url(url)

def test_valid_dstp():
    assert validate_dstp_url('dstp://localhost/CM_Telegram')=='dstp://localhost/CM_Telegram'

@pytest.mark.parametrize('changes',[{'channel':1.5},{'gear':1.5},{'running':'false'},{'channel':True}])
def test_simulator_types(changes):
    with pytest.raises(ValueError):Controls().set(**changes)

def test_unicode_login_token_expiry_and_length(tmp_path):
    rt=Runtime(tmp_path)
    token=rt.login('opérator','LongPassword123')
    assert rt.valid_token(token)
    rt.tokens[token]=time.monotonic()-1
    assert not rt.valid_token(token)
    assert token not in rt.tokens
    with pytest.raises(ValueError):rt.login('opérator','x'*10000)
    with pytest.raises(ValueError):rt.login([],{})
    time.sleep(.51)
    assert rt.valid_token(rt.login('opérator','LongPassword123'))

def test_http_json_and_expired_session(tmp_path):
    rt=Runtime(tmp_path);s=Server(rt)
    threading.Thread(target=s.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{s.server_port}'
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def req(path,raw=None,mime='application/json',origin=None):
        return opener.open(urllib.request.Request(base+'/api/'+path,data=raw,headers={'Origin':origin or base,'Content-Type':mime}),timeout=5)
    try:
        with pytest.raises(urllib.error.HTTPError) as e:req('login',b'{}','text/plain')
        assert e.value.code==415
        for invalid in (b'[]',b'{"username": NaN}',b'null'):
            with pytest.raises(urllib.error.HTTPError) as e:req('login',invalid)
            assert e.value.code==400
        with pytest.raises(urllib.error.HTTPError) as e:req('login',b'{}',origin='http://example.invalid')
        assert e.value.code==403
        with req('login',json.dumps({'username':'operator','password':'LongPassword123'}).encode()) as res:
            assert res.status==200
            cookie=res.headers['Set-Cookie']
            assert 'HttpOnly' in cookie and 'SameSite=Strict' in cookie and 'Path=/api' in cookie
        with req('config') as res:assert res.status==200
        for k in rt.tokens:rt.tokens[k]=time.monotonic()-1
        with pytest.raises(urllib.error.HTTPError) as e:req('config')
        assert e.value.code==401
        assert not rt.tokens
    finally:s.shutdown();s.server_close()

def test_historical_root_traversal(tmp_path):
    root=tmp_path/'recordings';root.mkdir()
    outside=tmp_path/'outside.csv';outside.write_text('timestamp,value\n1,2\n')
    h=HistoricalReader(root)
    with pytest.raises(ValueError):h.path('../outside.csv')
