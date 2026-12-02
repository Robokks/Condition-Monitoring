import threading
from playwright.sync_api import sync_playwright,expect
from web_desktop import Runtime,Server

def test_prognosis_search_and_playback_ui(tmp_path):
    rt=Runtime(tmp_path/'app');rt.c['extensions']['history']=True
    rt.c['recording']['folder']=str(tmp_path)
    (tmp_path/'record.csv').write_text('timestamp,RPM,Oil\n1700000000,10,30\n1700000001,20,40\n')
    server=Server(rt);threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            b=p.chromium.launch(headless=True);page_=b.new_page(viewport={'width':1500,'height':930})
            page_.goto(f'http://127.0.0.1:{server.server_port}/')
            page_.fill('#user','operator');page_.fill('#password','LongPassword123')
            page_.get_by_role('button',name='Continue').click()
            expect(page_.locator('#start')).to_be_visible()
            page_.evaluate("() => {group='Prognosis';page='Prognosis A';render()}")
            page_.fill('#prognosis-search','Oil')
            expect(page_.locator('#pa option')).to_have_count(2)
            page_.fill('#prognosis-search','not-a-parameter')
            expect(page_.locator('#pa option')).to_have_count(0)
            page_.evaluate("() => {group='Historical Analysis';page='Timestamp Playback';render()}")
            expect(page_.locator('#pb-file option')).to_have_count(2)
            page_.select_option('#pb-file','record.csv')
            expect(page_.locator('#pb-columns option')).to_have_count(2)
            page_.select_option('#pb-columns','RPM')
            page_.get_by_role('button',name='Load',exact=True).click()
            expect(page_.locator('#pb-graph')).to_have_attribute('data-traces','1',timeout=30000)
            page_.get_by_role('button',name='Next',exact=True).click()
            expect(page_.locator('#pb-info')).to_contain_text('End of recording')
            b.close()
    finally:server.shutdown();server.server_close()
