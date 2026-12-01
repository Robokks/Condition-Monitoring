import copy, json, http.cookiejar, threading, urllib.request
from web_desktop import Runtime, Server

def test_mapping_bulk_import_http_and_persistence(tmp_path):
    rt=Runtime(tmp_path);s=Server(rt)
    threading.Thread(target=s.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{s.server_port}'
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    def req(path,d=None):
        request=urllib.request.Request(base+'/api/'+path,data=json.dumps(d).encode() if d is not None else None,headers={'Origin':base,'Content-Type':'application/json'})
        with opener.open(request,timeout=10) as response:return json.load(response)
    try:
        req('login',{'username':'operator','password':'LongPassword123'})
        c=copy.deepcopy(req('config')['config'])
        old=list(c['tags'])
        c['tags'] += [f'Parameter {i}' for i in range(len(old),256)]
        c['tag_meta'].update({t:{'unit':'Nm','group':'Additional'} for t in c['tags'][len(old):]})
        saved=req('config',{'config':c})['config']
        assert len(saved['tags'])==256 and saved['tags'][:len(old)]==old
        assert saved['tags'][255]=='Parameter 255'
        assert len({v['id'] for v in saved['tag_meta'].values()})==256
        assert Runtime(tmp_path).c['tags']==saved['tags']==req('config')['config']['tags']
    finally:s.shutdown();s.server_close()
