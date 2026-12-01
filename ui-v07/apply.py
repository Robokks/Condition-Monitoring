"""Apply responsive viewport layout to V0.6 UI without changing DSP."""
from pathlib import Path
import sys
root=Path(sys.argv[1]); here=Path(__file__).parent
p=root/'ui/style.css';p.write_text(p.read_text(encoding='utf-8')+'\n'+(here/'fit.css').read_text(encoding='utf-8'),encoding='utf-8')
p=root/'ui/index.html';p.write_text(p.read_text(encoding='utf-8').replace('0.6','0.7'),encoding='utf-8')
p=root/'ui/app.js';s=p.read_text(encoding='utf-8')
def rep(a,b):
 global s
 if a not in s:raise RuntimeError('Missing viewport patch anchor: '+a[:100])
 s=s.replace(a,b)
rep("else spectrumPage();updateStatus();poll()","else spectrumPage();fitWorkspace();updateStatus();poll()")
rep("function render(){","function render(){chartObserver.disconnect();")
rep("if(o.layout==='Grid'&&ch.length>1){L.grid={rows:Math.ceil(ch.length/2),columns:2,pattern:'independent',roworder:'top to bottom'};L.margin={l:50,r:30,t:35,b:40};","if(o.layout==='Grid'&&ch.length>1){const cols=fitGridColumns(ch.length);L.grid={rows:Math.ceil(ch.length/cols),columns:cols,pattern:'independent',roworder:'top to bottom',xgap:.10,ygap:.20};L.margin={l:48,r:18,t:22,b:32};")
rep("j>=ch.length-2?","j>=ch.length-cols?")
rep("L.annotations.push({xref:'x'+s+' domain',yref:'y'+s+' domain',x:.02,y:1.04","L.annotations.push({xref:'x'+s+' domain',yref:'y'+s+' domain',x:.02,y:1.04")
rep("margin:{l:62,r:22,t:30,b:46}","margin:{l:56,r:18,t:28,b:38}")
rep("L.margin={l:58,r:20,t:36,b:40}","L.margin={l:50,r:12,t:32,b:34}")
rep("function trendDraw(el,t,key){","function trendDraw(el,t,key){if(!el||el.closest('[hidden]'))return;")
rep("if(i<0)c.trends.push(d);else c.trends[i]=d;","if(i<0){c.trends.push(d);trendPage=Math.floor((c.trends.length-1)/4)}else{c.trends[i]=d;trendPage=Math.floor(i/4)}")
# Insert declarations before boot; existing observer remains harmless because panels are grouped synchronously.
rep("boot().catch(",(here/'fit.js').read_text(encoding='utf-8')+"\nboot().catch(")
p.write_text(s,encoding='utf-8')
# Extend existing successful regression with fit geometry checks. No JS eval under CSP.
p=root/'tests/browser_smoke.py';s=p.read_text(encoding='utf-8')
anchor="                    stopped();click('Sign out');"
assert anchor in s
s=s.replace(anchor,(here/'viewport_tests.txt').read_text(encoding='utf-8')+"\n"+anchor)
p.write_text(s,encoding='utf-8')
