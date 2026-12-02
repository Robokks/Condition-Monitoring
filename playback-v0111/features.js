/* Search is presentation-only: all telegrams still feed prognosis calculations. */
let prognosisQuery={A:'',B:''};
function prognosisMatch(A,i,q){
 const t=q.trim().toLowerCase();if(!t)return true;
 const names=A?[cfg.tags[i]]:[cfg.relationships[i]?.name,cfg.tags[cfg.relationships[i]?.x],cfg.tags[cfg.relationships[i]?.y]];
 return names.some(n=>n!=null&&[n,meta(n).id,meta(n).group,meta(n).unit].some(v=>String(v??'').toLowerCase().includes(t)));
}
function prognosisRows(A,rows){
 const q=prognosisQuery[A?'A':'B'];return rows.filter(row=>{const i=A?cfg.tags.indexOf(row[0]):cfg.relationships.findIndex(r=>r.name===row[0]);return i>=0&&prognosisMatch(A,i,q)});
}
function installPrognosisSearch(A){
 const key=A?'A':'B',id=A?'pa':'relation',select=$ (id);
 if(!select)return;
 const label=document.createElement('label');label.textContent=A?'Search parameter':'Search relationship';
 const input=document.createElement('input');input.type='search';input.id='prognosis-search';input.placeholder='Name, ID, unit or group';input.value=prognosisQuery[key];label.appendChild(input);
 select.closest('label').before(label);
 const count=document.createElement('span');count.className='subtle';count.id='prognosis-count';select.closest('label').after(count);
 function filter(){
   const old=select.value;prognosisQuery[key]=input.value;
   const items=(A?cfg.tags:cfg.relationships.map(r=>r.name)).map((n,i)=>[n,i]).filter(([n,i])=>prognosisMatch(A,i,input.value));
   select.replaceChildren(...items.map(([n,i])=>new Option(n,String(i))));
   if(items.some(([,i])=>String(i)===old))select.value=old;
   count.textContent=items.length+' matches';
   lastKey='';draw();poll();
 }
 input.addEventListener('input',filter);filter();
}
let playbackGeneration=0,playbackTimer=null,playbackPlaying=false,playbackBusy=false,playbackNext=null,playbackRange=null;
function stopTimestampPlayback(){
 playbackGeneration++;clearTimeout(playbackTimer);playbackTimer=null;playbackPlaying=false;playbackBusy=false;
 if($('pb-play'))$('pb-play').textContent='Play';
}
function timestampPlaybackPage(){
 stopTimestampPlayback();playbackRange=null;playbackNext=null;
 $('main').innerHTML=pagehead('Timestamp playback','Review recorded data and numbered parts · absolute recorded timestamps')+
 panel('Recording and channels','<div class="panelbody toolbar"><label>Recording<select id="pb-file"><option value="">Select recording</option></select></label><label>Channels<select multiple size="3" id="pb-columns" aria-label="Playback channels"></select></label>'+
 field('pb-filter','CSV parameter / relationship filter','')+field('pb-window','CSV window (s)',1,'number','min="0.05" max="60" step="0.05"')+
 sel('pb-speed','Playback speed',[['0.5','0.5×'],['1','1×'],['2','2×'],['5','5×'],['10','10×']],'1')+
 btn('pb-load','Load','primary')+btn('pb-play','Play')+btn('pb-next','Next')+btn('pb-refresh','Refresh files')+'</div><div class="panelbody"><div class="row"><label>Recorded time (local)<input type="datetime-local" step="0.001" id="pb-time"></label><span id="pb-info" class="subtle"></span></div><input aria-label="Playback timeline" id="pb-seek" type="range" min="0" max="0" step="0.001" value="0" style="width:100%"></div>')+
 panel('Recorded signal','<div id="pb-graph" class="chart big"></div>');
 const columns=()=>[...$('pb-columns').selectedOptions].map(x=>x.value);
 const localTime=t=>{let d=new Date(t*1000);return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,23)};
 function setTime(t){$('pb-time').value=localTime(t);$('pb-seek').value=Math.max(0,t-playbackRange.start)}
 function getTime(){const t=new Date($('pb-time').value).getTime()/1000;if(!Number.isFinite(t))throw Error('Select a valid recorded timestamp');return t}
 async function files(){
   stopTimestampPlayback();const g=playbackGeneration,a=await api('history-files');if(g!==playbackGeneration||!$('pb-file'))return;
   $('pb-file').replaceChildren(new Option('Select recording',''),...a.files.map(f=>new Option(f.name,f.name)));
 }
 async function describe(){
   stopTimestampPlayback();playbackRange=null;const g=playbackGeneration,file=$('pb-file').value;if(!file)return;
   const a=await api('history',{op:'timeline',file});if(g!==playbackGeneration||!$('pb-file'))return;
   $('pb-columns').replaceChildren(...a.columns.map((v,i)=>{let op=new Option(v,v);op.selected=i===0;return op}));
   playbackRange=a;$('pb-seek').max=Math.max(0,a.end-a.start);setTime(a.start);
   $('pb-info').textContent=new Date(a.start*1000).toLocaleString()+' — '+new Date(a.end*1000).toLocaleString()+' · '+a.parts+' file(s)';
 }
 async function read(t){
   if(!playbackRange||!columns().length)throw Error('Select recording and channels');
   if(playbackBusy)return null;
   const g=playbackGeneration;playbackBusy=true;
   try{
     const a=await api('history',{op:'read_time',file:$('pb-file').value,columns:columns(),start:t,window:+$('pb-window').value,label:$('pb-filter').value});
     if(g!==playbackGeneration||!$('pb-graph'))return null;
     playbackNext=a.next;setTime(a.timestamp);
     $('pb-info').textContent=new Date(a.timestamp*1000).toLocaleString()+' · '+playbackRange.parts+' file(s)'+(a.next==null?' · End of recording':'');
     const L=baseLayout(plotOpts('Historical Analysis'),a.axis,'Recorded value');
     if(a.date_axis)L.xaxis.type='date';
     renderPlot($('pb-graph'),a.series.map((s,i)=>({type:'scatter',mode:'lines',name:s.name,x:s.x,y:s.y,line:{color:colors[i%6]}})),L,plotConfig);
     return a;
   }finally{if(g===playbackGeneration)playbackBusy=false}
 }
 async function advance(t,g){
   if(!playbackPlaying||g!==playbackGeneration||page!=='Timestamp Playback'){stopTimestampPlayback();return}
   try{
     const a=await read(t);
     if(g!==playbackGeneration)return;
     if(!a||a.next==null){stopTimestampPlayback();return}
     const delay=Math.max(50,Math.min(2147483647,(a.next-t)*1000/(+$('pb-speed').value||1)));
     playbackTimer=setTimeout(()=>advance(a.next,g),delay);
   }catch(e){stopTimestampPlayback();toast(e.message)}
 }
 on('pb-refresh','click',()=>action(files));on('pb-file','change',()=>action(describe));
 on('pb-columns','change',()=>action(async()=>{
   stopTimestampPlayback();if(!playbackRange||!columns().length)return;
   const g=playbackGeneration,a=await api('history',{op:'timeline',file:$('pb-file').value,columns:columns()});
   if(g!==playbackGeneration)return;
   playbackRange=a;$('pb-seek').max=Math.max(0,a.end-a.start);setTime(a.start);
 }));
 on('pb-load','click',()=>action(async()=>{stopTimestampPlayback();await read(getTime())}));
 on('pb-next','click',()=>action(async()=>{stopTimestampPlayback();if(playbackNext!=null)await read(playbackNext)}));
 on('pb-seek','input',()=>{stopTimestampPlayback();if(playbackRange)setTime(playbackRange.start+ +$('pb-seek').value)});
 on('pb-time','change',stopTimestampPlayback);
 on('pb-play','click',()=>action(async()=>{if(playbackPlaying){stopTimestampPlayback();return}if(!playbackRange)throw Error('Select a recording');stopTimestampPlayback();playbackPlaying=true;$('pb-play').textContent='Pause';await advance(getTime(),playbackGeneration)}));
 files().catch(e=>toast(e.message));
}
function networkStatus(){
 const s=state.system||{},n=s.network||{},mb=x=>Number.isFinite(x)?fmt(x*8/1e6)+' Mb/s':'—',total=x=>Number.isFinite(x)?fmt(x/1024**2)+' MiB':'—';
 if($('net-details'))$('net-details').innerHTML=table(['Interface','Receive','Transmit','Link','Received total','Sent total'],
 (n.interfaces||[]).map(i=>[i.name,mb(i.rx_bps),mb(i.tx_bps),i.speed>0?i.speed+' Mb/s':i.up?'Up':'Down',total(i.rx_bytes),total(i.tx_bytes)]));
 if($('net-summary'))$('net-summary').innerHTML=[['Network receive',mb(n.rx_bps),'System-wide interfaces'],['Network transmit',mb(n.tx_bps),'System-wide interfaces']].map(x=>metric(...x)).join('');
}
