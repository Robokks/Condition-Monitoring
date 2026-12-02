"""Actual browser executes the live FFT/GMF/BMF conversion function."""
import threading
import pytest
from web_desktop import Runtime,Server
from playwright.sync_api import sync_playwright

def test_live_vibration_unit_conversion(tmp_path):
    rt=Runtime(tmp_path);server=Server(rt)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            page=browser.new_page()
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            page.wait_for_function("typeof vibrationDisplay === 'function'")
            vals=page.evaluate("""() => {
              const s={rms:[1],peak:[Math.SQRT2],plot:{x:[0,1,5000],y:[[1,Math.SQRT2,1]]},features:[[0,0,0,0,0,0,Math.SQRT2,'OK']]};
              return {g:vibrationDisplay(s,'FFT',{unit:'g_rms'}),
                si:vibrationDisplay(s,'FFT',{unit:'si_rms'}),
                db:vibrationDisplay(s,'FFT',{unit:'db_g'}),
                raw:vibrationDisplay({...s,plot:{x:[0],y:[[-1]]}},'Vibration Data',{unit:'db_si'}),
                power:vibrationDisplay(s,'Power Spectrum',{unit:'si_rms',mode:'PSD'}),
                zero:vibrationDisplay({...s,plot:{x:[1],y:[[0]]}},'FFT',{unit:'db_g'}),
                original:s.plot.y[0][1]};
            }""")
            assert vals['g']['plot']['y'][0]==pytest.approx([1,1,1])
            assert vals['si']['rms'][0]==pytest.approx(9.80665)
            assert vals['db']['plot']['y'][0][1]==pytest.approx(0,abs=1e-10)
            assert vals['db']['features'][0][6]==pytest.approx(0,abs=1e-10)
            assert vals['raw']['plot']['y'][0][0]==pytest.approx(-9.80665)
            assert vals['power']['plot']['y'][0][0]==pytest.approx(9.80665**2)
            assert vals['zero']['plot']['y'][0][0] is None
            assert vals['original']==pytest.approx(2**.5)
            browser.close()
    finally:server.shutdown();server.server_close()
