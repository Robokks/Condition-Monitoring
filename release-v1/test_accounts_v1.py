import time,threading,json,http.cookiejar,urllib.request,urllib.error
import pytest
from web_desktop import Runtime,Server
from accounts import password_record
from playwright.sync_api import sync_playwright,expect

def test_migration_and_role_lifecycle(tmp_path):
    (tmp_path/'account.json').write_text(json.dumps({'username':'legacy',**password_record('LegacyPassword123')}))
    rt=Runtime(tmp_path);admin=rt.login('legacy','LegacyPassword123')
    assert rt.accounts.principal(admin)['role']=='Administrator'
    rt.accounts.manage(admin,{'action':'create','username':'viewer','role':'Viewer','password':'Temporary123'})
    time.sleep(.51);v=rt.login('viewer','Temporary123')
    assert rt.accounts.principal(v)['must_change']
    assert not rt.accounts.allowed(v,'history')
    rt.accounts.change_password(v,{'old_password':'Temporary123','new_password':'ChangedPassword123'})
    assert rt.accounts.allowed(v,'history') and not rt.accounts.allowed(v,'config') and not rt.accounts.allowed(v,'start')
    with pytest.raises(PermissionError):rt.accounts.manage(v,{'action':'delete','username':'legacy'})
    with pytest.raises(ValueError):rt.accounts.manage(admin,{'action':'delete','username':'legacy'})
    rt.accounts.manage(admin,{'action':'update','username':'viewer','role':'Operator','enabled':True})
    assert not rt.valid_token(v)
    time.sleep(.51);v=rt.login('viewer','ChangedPassword123')
    assert rt.accounts.allowed(v,'start') and not rt.accounts.allowed(v,'config')
    assert all('hash' not in x and 'salt' not in x for x in rt.accounts.list())
    assert len(rt.accounts.history())>=4

def test_http_server_permission_and_top_menu(tmp_path):
    rt=Runtime(tmp_path);s=Server(rt)
    threading.Thread(target=s.serve_forever,daemon=True).start()
    url=f'http://127.0.0.1:{s.server_port}'
    try:
        with sync_playwright() as p:
            b=p.chromium.launch(headless=True);pg=b.new_page(viewport={'width':1500,'height':930})
            pg.goto(url);pg.fill('#user','admin');pg.fill('#password','AdminPassword123');pg.get_by_role('button',name='Continue').click()
            expect(pg.locator('#top-nav')).to_be_visible()
            pg.locator('#top-nav select[aria-label="Configuration"]').select_option('User Management')
            expect(pg.locator('#account-table tbody tr')).to_have_count(1)
            pg.fill('#account-name','viewer');pg.select_option('#account-role','Viewer');pg.fill('#account-password','TempPassword123')
            pg.locator('#account-create').click()
            expect(pg.locator('#account-table tbody tr')).to_have_count(2)
            pg.locator('#logout').click();time.sleep(.6)
            pg.fill('#user','viewer');pg.fill('#password','TempPassword123');pg.get_by_role('button',name='Continue').click()
            expect(pg.locator('#old-password')).to_be_visible()
            pg.fill('#old-password','TempPassword123');pg.fill('#new-password','NewPassword123');pg.fill('#confirm-password','NewPassword123')
            pg.locator('#change-password-save').click()
            expect(pg.locator('#signed-user')).to_contain_text('Viewer')
            assert pg.evaluate("async () => (await fetch('/api/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({source:'Simulator'})})).status")==403
            assert pg.evaluate("async () => (await fetch('/api/users')).status")==403
            expect(pg.locator('#start')).to_be_disabled()
            assert 'User Management' not in pg.locator('#top-nav').inner_text()
            b.close()
    finally:s.shutdown();s.server_close()
