"""V0.10.2: synchronize configuration saves with the actual response."""
import sys
from pathlib import Path
root=Path(sys.argv[1])
p=root/'ui/app.js';s=p.read_text(encoding='utf-8')
def replace(s,a,b):
    if s.count(a)!=1:raise RuntimeError(f'Expected one patch anchor: {a[:100]}')
    return s.replace(a,b)
s=replace(s,"async function save(c){const r=await api('config',{config:c});cfg=r.config;syncFeatureNav();toast('Configuration saved');render()}","let configSavePending=false;\nasync function save(c){if(configSavePending)throw Error('Configuration save already in progress');configSavePending=true;clearTimeout(timer);$('toast').textContent='';$('toast').hidden=true;const controls=[...document.querySelectorAll('#main button.primary,#dialog button.primary')].filter(b=>!b.disabled);controls.forEach(b=>b.disabled=true);try{const r=await api('config',{config:c});cfg=r.config;syncFeatureNav();render();toast('Configuration saved')}finally{configSavePending=false;controls.forEach(b=>{if(b.isConnected)b.disabled=false})}}")
p.write_text(s,encoding='utf-8')
p=root/'tests/browser_smoke.py';s=p.read_text(encoding='utf-8')
s=replace(s,"                def go(group,sub):",'''                def config_save(label):
                    with page.expect_response(lambda r:r.url.endswith('/api/config') and r.request.method=='POST') as saved:
                        click(label)
                    response=saved.value
                    assert response.ok,response.text()
                    result=response.json()['config']
                    expect(page.locator('#toast')).to_be_visible()
                    expect(page.locator('#toast')).to_have_text('Configuration saved')
                    return result
                def go(group,sub):''')
s=replace(s,"click('Apply list');click('Save mapping');expect(page.locator('#toast')).to_have_text('Configuration saved');assert len(rt.c['tags'])==256;shot('20_mapping_256')","click('Apply list');expect(page.locator('#map-count')).to_contain_text('256');result=config_save('Save mapping');assert len(result['tags'])==256;assert len(rt.c['tags'])==256;assert Runtime(d).c['tags']==result['tags'];expect(page.locator('#map-count')).to_contain_text('256');shot('20_mapping_256')")
s=replace(s,"click('Save configuration');shot('16_path')","config_save('Save configuration');shot('16_path')")
s=replace(s,"click('Save configuration');shot('17_logging')","config_save('Save configuration');shot('17_logging')")
s=replace(s,"click('Save features');expect(page.locator('#toast')).to_have_text('Configuration saved');shot('24_optional_features')","config_save('Save features');shot('24_optional_features')")
s=replace(s,"                except Exception:shot('99_failure');raise","                except Exception:\n                    try:shot('99_failure')\n                    except Exception as capture_error:print('Failure screenshot unavailable:',capture_error)\n                    raise")
p.write_text(s,encoding='utf-8')
