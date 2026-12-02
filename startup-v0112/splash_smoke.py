"""Exercise the real frozen native splash, including animated frame updates."""
import json,subprocess,sys,tempfile
from pathlib import Path
exe=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    report=Path(tmp)/'splash.json'
    p=subprocess.run([str(exe),'--splash-smoke',str(report)],timeout=35)
    assert p.returncode==0,p.returncode
    d=json.loads(report.read_text(encoding='utf-8'))
    assert d['visible'] and d['logo_loaded'],d
    assert d['frames']>=15 and d['elapsed']>=1.4 and d['phase']>0,d
    print('Frozen native splash animation PASS',d)
    Path('splash-validation.json').write_text(json.dumps(d,indent=2),encoding='utf-8')
