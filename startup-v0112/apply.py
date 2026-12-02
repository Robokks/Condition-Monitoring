"""Add native animated startup without changing the acquisition or UI runtime."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);here=Path(__file__).parent
p=root/'web_desktop.py';s=p.read_text(encoding='utf-8')
assert s.count('def main():')==1
s=s.replace('def main():','def prepare():',1)
anchor='    rt.resources.start();rt.csv_control.start()'
assert s.count(anchor)==1
s=s.replace(anchor,'    return a,rt,server,url\n\ndef main(prepared=None):\n    a,rt,server,url=prepared if prepared is not None else prepare()\n'+anchor,1)
p.write_text(s,encoding='utf-8')
p=root/'ui/index.html';s=p.read_text(encoding='utf-8')
assert s.count('Condition Monitoring 0.11.1')==1 and s.count('CM · v0.11.1')==1
p.write_text(s.replace('Condition Monitoring 0.11.1','Condition Monitoring 0.11.2').replace('CM · v0.11.1','CM · v0.11.2'),encoding='utf-8')
(root/'launcher.py').write_bytes((here/'launcher.py').read_bytes())
(root/'tests/splash_smoke.py').write_bytes((here/'splash_smoke.py').read_bytes())
print('V0.11.2 animated splash integrated')
