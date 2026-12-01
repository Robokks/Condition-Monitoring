"""Apply the reviewed V0.6 desktop polish overlay to exact V0.5 sources."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/'ui'/'style.css'
p.write_text(p.read_text(encoding='utf-8')+'\n'+Path(__file__).with_name('desktop.css').read_text(encoding='utf-8'),encoding='utf-8')
def edit(path, pairs):
    p=root/path
    s=p.read_text(encoding='utf-8')
    for old,new in pairs:
        if old not in s: raise RuntimeError(f'Patch anchor missing: {path}: {old[:70]}')
        s=s.replace(old,new)
    p.write_text(s,encoding='utf-8')
edit('ui/index.html',[
 ('Monitor.<br>Understand.<br>Diagnose.','Condition<br>monitoring'),
 ('0.5','0.6'),('v0.5','v0.6'),
 ('<nav id="main-nav">','<nav id="main-nav" aria-label="Main modules">'),
 ('<div id="sub-nav">','<div id="sub-nav" aria-label="Module pages">'),
 ('<select id="source">','<select id="source" aria-label="Acquisition source">'),
 ('title="Toggle dark mode"','title="Toggle dark mode" aria-label="Toggle dark mode" aria-pressed="false"'),
 ('<div id="toast" hidden>','<div id="toast" role="status" hidden>'),
 ('class="error" id="login-error"','class="error" role="alert" id="login-error"'),
 ('<dialog id="dialog">','<dialog id="dialog" aria-labelledby="dialog-title">')])
edit('ui/app.js',[
 ("catch(e){toast(e.message)}","catch(e){const box=$('dialog');if(box.open){let a=$('dialog-error');if(!a){a=document.createElement('p');a.id='dialog-error';a.className='error';a.setAttribute('role','alert');box.querySelector('.form-actions')?.before(a)}a.textContent=e.message}toast(e.message)}"),
 ("$('dialog').showModal();","$('dialog-body').querySelector('h2')?.setAttribute('id','dialog-title');$('dialog').showModal();"),
 ("document.body.classList.toggle('dark');lastKey","document.body.classList.toggle('dark');$('theme').setAttribute('aria-pressed',String(document.body.classList.contains('dark')));localStorage.setItem('cm-theme',document.body.classList.contains('dark')?'dark':'light');lastKey"),
 ("function render(){serial++;","function render(){for(const el of $('main').querySelectorAll('.js-plotly-plot'))Plotly.purge(el);serial++;"),
 ("class=\"\${x===group?'active':''}\"","class=\"\${x===group?'active':''}\" aria-current=\"\${x===group?'page':'false'}\""),
 ("class=\"\${x===page?'active':''}\"","class=\"\${x===page?'active':''}\" aria-current=\"\${x===page?'page':'false'}\""),
 ("Plotly.react(","renderPlot("),
 ("tr.style.cursor='pointer';","tr.style.cursor='pointer';tr.tabIndex=0;tr.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();tr.click()}});"),
 ("btn('deltrend'+i,'×','danger')","btn('deltrend'+i,'Remove','danger')"),
 ("if(i<0)c.trends.push(d);else c.trends[i]=d;delete opts['trend'+i];","if(i<0)c.trends.push(d);else c.trends[i]=d;delete opts['trend'+i];delete c.view_preferences['trend'+i];"),
 ("c.trends.splice(i,1);await save(c)","c.trends.splice(i,1);for(const k of Object.keys(opts))if(/^trend\\d+$/.test(k))delete opts[k];for(const k of Object.keys(c.view_preferences))if(/^trend\\d+$/.test(k))delete c.view_preferences[k];await save(c)"),
 ("<input id=\"sn\${i}\"","<input aria-label=\"Channel \${i+1} label\" id=\"sn\${i}\""),
 ("<input id=\"sl\${i}\"","<input aria-label=\"Channel \${i+1} location\" id=\"sl\${i}\""),
 ("<input id=\"sc\${i}\"","<input aria-label=\"Channel \${i+1} color\" id=\"sc\${i}\""),
 ("<input id=\"sv\${i}\"","<input aria-label=\"Channel \${i+1} visibility\" id=\"sv\${i}\""),
 ("boot().catch(",'''function renderPlot(el,traces,layout,config){
    if(!el||el.dataset.rendering==='true')return;
    el.dataset.rendering='true';
    Promise.resolve(Plotly.react(el,traces,layout,config)).then(()=>{
        el.dataset.traces=String(el.data?.length??0);
        el.dataset.selectedMarker=String((el.layout?.shapes||[]).some(s=>s.line?.width===3));
    }).catch(e=>{el.dataset.plotError=e.message;console.error('Plot render:',e)}).finally(()=>{delete el.dataset.rendering});
}
const theme=localStorage.getItem('cm-theme');
if(theme==='dark'){document.body.classList.add('dark');$('theme').setAttribute('aria-pressed','true')}
const observer=new MutationObserver(()=>{
    if(!['GMF','BMF'].includes(page))return;
    const main=$('main');const panels=Array.from(main.children).filter(x=>x.classList.contains('panel'));
    if(panels.length===2){const wrap=document.createElement('div');wrap.className='feature-workspace';main.insertBefore(wrap,panels[0]);panels.forEach(x=>wrap.append(x))}
});
observer.observe($('main'),{childList:true});
boot().catch(''')])
