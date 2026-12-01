import os,sys,tempfile,threading,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from web_desktop import Runtime,Server
from playwright.sync_api import sync_playwright,expect

def smoke(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        rt=Runtime(d);server=Server(rt);threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as p:
                browser=p.chromium.launch(headless=True,**({'executable_path':os.environ['CHROMIUM_PATH']} if os.environ.get('CHROMIUM_PATH') else {}))
                page=browser.new_page(viewport={'width':1600,'height':930},device_scale_factor=1)
                page.set_default_timeout(20000)
                errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
                def click(text):page.get_by_role('button',name=text,exact=True).click()
                def graph(id,count):
                    expect(page.locator('#'+id)).to_have_attribute('data-traces',str(count),timeout=25000)
                    expect(page.locator('#'+id+'[data-plot-error]')).to_have_count(0)
                def shot(name):
                    page.screenshot(path=str(out/(name+'.png')),animations='disabled')
                def go(group,sub=None):
                    click(group)
                    if sub:click(sub)
                def save():
                    click('Save configuration');expect(page.locator('#toast')).to_have_text('Configuration saved')
                def stopped():
                    click('■ Stop');expect(page.locator('#start')).to_be_enabled(timeout=15000);time.sleep(.8)
                try:
                    page.goto(f'http://127.0.0.1:{server.server_port}/');expect(page.locator('#login-title')).to_have_text('Create local account');shot('01_login')
                    page.fill('#user','operator');page.fill('#password','TestPassword123');click('Continue');expect(page.locator('#start')).to_be_visible();click('▶ Start')
                    graph('spectrum',6);shot('02_vibration')
                    click('Frequency Domain');graph('spectrum',6);shot('03_fft')
                    page.select_option('#layout','Overlay');graph('spectrum',6);page.uncheck('#ch5');graph('spectrum',5);page.check('#ch5');graph('spectrum',6);page.select_option('#layout','Single');graph('spectrum',1);page.select_option('#layout','Grid');graph('spectrum',6)
                    click('Plot properties');page.fill('#xmin','2500');page.fill('#xmax','100');click('Apply');expect(page.locator('#dialog-error')).to_contain_text('Minimum');page.fill('#xmin','0');page.fill('#xmax','2500');click('Apply');expect(page.locator('#dialog')).not_to_be_visible();graph('spectrum',6)
                    page.check('#freeze');page.uncheck('#freeze')
                    click('GMF');graph('spectrum',2);expect(page.locator('#features tbody tr').first).to_be_visible();page.locator('#features tbody tr').first.click();expect(page.locator('#spectrum')).to_have_attribute('data-selected-marker','true',timeout=20000);shot('04_gmf')
                    page.check('#sidebands');page.uncheck('#sidebands');click('BMF');graph('spectrum',2);expect(page.locator('#features tbody tr').first).to_be_visible();shot('05_bmf')
                    click('Power Spectrum');graph('spectrum',6);page.select_option('#powmode','PSD');graph('spectrum',6);shot('06_power_psd')
                    go('Time Domain','Telegram Data');graph('trend0',2);graph('trend1',2);click('+ Add trend');page.fill('#tname','Oil system');page.uncheck('#tc0');page.check('#tc6');page.check('#tc7');click('Save trend');graph('trend2',2);shot('07_telegram');page.locator('#edittrend2').click();page.fill('#tname','Oil channels');click('Save trend');expect(page.get_by_role('heading',name='Oil channels')).to_be_visible();page.locator('#deltrend2').click();expect(page.locator('#trend2')).to_have_count(0)
                    click('Prognosis');graph('prognosis-plot',1);shot('08_prognosis_a');click('Prognosis B');graph('prognosis-plot',1);shot('09_prognosis_b');stopped()
                    go('Configuration','BMF Master');click('+ Add bearing');page.fill('#dn','Output bearing');page.select_option('#dr','2');page.fill('#part','Demo model');shot('10_bearing_entry');click('Save');expect(page.locator('#defs tbody tr')).to_have_count(2);page.locator('#defs tbody tr').last.press('Enter');click('Duplicate');expect(page.locator('#defs tbody tr')).to_have_count(3);page.locator('#defs tbody tr').last.click();click('Delete');expect(page.locator('#defs tbody tr')).to_have_count(2);shot('11_bmf_master')
                    click('+ Add model');page.fill('#nm','AGB test model');page.select_option('#nc','AGB');click('Add');expect(page.get_by_role('heading',name='AGB test model')).to_be_visible();page.on('dialog',lambda d:d.accept());click('Delete model');expect(page.get_by_role('heading',name='Demo transmission')).to_be_visible()
                    click('GMF Master');click('+ Add mesh');page.fill('#dn','Second mesh');page.fill('#dt','26');page.fill('#dd','36');click('Save');expect(page.locator('#defs tbody tr')).to_have_count(2);shot('12_gmf_master')
                    click('Data Path & File Name');page.fill('#folder',str(Path(d)/'logs'));page.fill('#filename','run_06');save();shot('13_path')
                    click('Datalog Configuration');page.check('#rec-telegram');page.check('#rec-fft');page.check('#rec-prognosis');save();shot('14_logging')
                    click('FFT Settings');page.select_option('#window','hamming');save();shot('15_fft_settings')
                    click('Vibration Sensors');page.fill('#sn0','Transmission housing A');save();shot('16_sensors')
                    click('Telegram Mapping');save();shot('17_telegram_mapping')
                    click('Simulator');page.fill('#rpm','2000');click('Apply simulator');expect(page.locator('#toast')).to_have_text('Simulator settings applied');shot('18_simulator')
                    click('▶ Start');go('Frequency Domain','FFT');graph('spectrum',6);click('Toggle dark mode');expect(page.locator('body')).to_have_class('dark');shot('19_dark_fft')
                    for g,s,n in [('Time Domain','Telegram Data','20_dark_telegram'),('Prognosis','Prognosis A','21_dark_prognosis'),('Frequency Domain','GMF','22_dark_gmf'),('Configuration','BMF Master','23_dark_bmf_master')]:
                        go(g,s)
                        if s=='Telegram Data':graph('trend0',2)
                        elif s=='Prognosis A':graph('prognosis-plot',1)
                        elif s=='GMF':graph('spectrum',2)
                        shot(n)
                    for width,height in [(1366,768),(1040,700)]:
                        page.set_viewport_size({'width':width,'height':height});go('Frequency Domain','FFT');graph('spectrum',6);shot(f'24_fft_{width}')
                        go('Configuration','Vibration Sensors');expect(page.locator('#saveconfig')).to_be_visible();shot(f'25_sensors_{width}')
                    stopped();click('Sign out');expect(page.locator('#login')).to_be_visible();time.sleep(.6)
                    page.fill('#user','operator');page.fill('#password','wrong-password');click('Continue');expect(page.locator('#login-error')).to_contain_text('Invalid');time.sleep(.6);page.fill('#password','TestPassword123');click('Continue');expect(page.locator('#start')).to_be_visible()
                    go('Configuration','FFT Settings');expect(page.locator('#window')).to_have_value('hamming');go('Configuration','BMF Master');expect(page.locator('#defs tbody tr')).to_have_count(2)
                    assert not errors,errors
                    print('PASS: login, 16 pages, 6 simultaneous plots, overlay, single, freeze, plot validation, expected markers, PSD, live trends CRUD, prognosis, bearing CRUD, GMF editor, configuration save, logging, dark mode, desktop sizes, restart and persistence')
                except Exception:
                    shot('99_failure');raise
                finally:browser.close()
        finally:
            rt.stop();server.shutdown();server.server_close()
            if rt.retired:rt.retired.work.join(8);rt.retired.rx.join(8)
if __name__=='__main__':smoke(sys.argv[1] if len(sys.argv)>1 else 'screenshots')
