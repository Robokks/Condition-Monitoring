// V0.7 responsive chart workspace. All resize operations are local.
let trendPage=0;
const chartSizes=new WeakMap();
const chartObserver=new ResizeObserver(entries=>{
 for(const entry of entries){
  const el=entry.target,w=Math.round(entry.contentRect.width),h=Math.round(entry.contentRect.height);
  if(w<20||h<20)continue;
  const old=chartSizes.get(el);if(old&&old[0]===w&&old[1]===h)continue;
  chartSizes.set(el,[w,h]);
  requestAnimationFrame(()=>{if(el.isConnected&&el._fullLayout&&el.clientHeight>20)Promise.resolve(Plotly.Plots.resize(el)).catch(()=>{});});
 }
});
function fitWorkspace(){
 const main=$('main');chartObserver.disconnect();
 main.classList.toggle('fit-workspace',group!=='Configuration');
 if(group==='Configuration')return;
 if(page==='GMF'||page==='BMF'){
  const panels=Array.from(main.children).filter(x=>x.classList.contains('panel'));
  if(panels.length===2){const wrap=document.createElement('div');wrap.className='feature-workspace';main.insertBefore(wrap,panels[0]);panels.forEach(x=>wrap.append(x));}
 }else if(group==='Prognosis'){
  const graph=$('prognosis-plot').closest('.panel'),table=$('prognosis-table').closest('.panel'),old=table.parentElement;
  const wrap=document.createElement('div');wrap.className='fit-prognosis-body';main.insertBefore(wrap,graph);wrap.append(graph,table);if(old!==main)old.remove();
 }else if(page==='Telegram Data'){
  const grid=$('trendgrid'),table=$('telegram-values').closest('.panel'),old=table.parentElement;
  const wrap=document.createElement('div');wrap.className='fit-telegram-body';main.insertBefore(wrap,grid);wrap.append(grid,table);if(old!==main)old.remove();
  const toolbar=main.querySelector('.pagehead .toolbar');
  const prev=document.createElement('button'),next=document.createElement('button'),label=document.createElement('span');
  prev.id='trend-prev';next.id='trend-next';label.id='trend-page-label';prev.textContent='Previous';next.textContent='Next';toolbar.prepend(prev,label,next);
  prev.onclick=()=>{trendPage--;showTrendPage();lastKey='';draw()};next.onclick=()=>{trendPage++;showTrendPage();lastKey='';draw()};
  showTrendPage();
 }
 main.querySelectorAll('.chart').forEach(el=>chartObserver.observe(el));
}
function showTrendPage(){
 const grid=$('trendgrid');if(!grid)return;
 const panels=[...grid.children],total=Math.max(1,Math.ceil(panels.length/4));
 trendPage=Math.max(0,Math.min(trendPage,total-1));
 panels.forEach((el,i)=>{el.hidden=Math.floor(i/4)!==trendPage});
 grid.classList.toggle('one-trend',panels.filter(el=>!el.hidden).length===1);
 $('trend-prev').disabled=trendPage===0;$('trend-next').disabled=trendPage===total-1;
 $('trend-page-label').textContent=(trendPage+1)+' / '+total;
}
function fitGridColumns(count){
 if(count<=2)return 2;
 const el=$('spectrum');return count>=5&&el&&el.clientWidth>=850?3:2;
}
const drawBeforeFit=draw;
draw=function(){
 const main=$('main');const scrolls=[...main.querySelectorAll('.tablewrap')].map(x=>[x.scrollTop,x.scrollLeft]);
 drawBeforeFit();
 main.querySelectorAll('.tablewrap').forEach((x,i)=>{if(scrolls[i]){x.scrollTop=scrolls[i][0];x.scrollLeft=scrolls[i][1]}});
};
