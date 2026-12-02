function drivetrainPage(){
 const modes=['External mesh','Simple planetary','Symmetric differential','Measured relative mesh'];
 $('main').innerHTML=pagehead('Drivetrain calculator','Engineering verification · calculated shaft speeds and gear mesh frequencies')+
 panel('Calculation','<div class="panelbody formgrid">'+sel('dt-mode','Model',modes,modes[0])+'<div id="dt-fields" class="full formgrid"></div><div class="full note">Signed speeds use a common rotation convention. Simple planetary assumes concentric unshifted geometry. Enter verified shaft speeds and tooth counts. Results do not automatically modify GMF masters or rig control.</div><div class="form-actions">'+btn('dt-calc','Calculate','primary')+'</div><div id="dt-result" class="full"></div></div>');
 const fields=()=>{const m=$('dt-mode').value;
 const items=m===modes[0]?[['driver','Driver teeth',26],['driven','Driven teeth',36],['rpm','Driver RPM',2000]]:
 m===modes[1]?[['sun','Sun teeth',46],['ring','Ring teeth',114],['planet','Planet teeth',33],['sun_rpm','Sun RPM',2000],['ring_rpm','Ring RPM',0],['carrier_rpm','Carrier RPM (one speed blank)','']]:
 m===modes[2]?[['left_rpm','Left RPM',500],['right_rpm','Right RPM',600]]:[['driver','Teeth',46],['rpm','Shaft RPM',2000],['carrier_rpm','Carrier RPM',500]];
 $('dt-fields').innerHTML=items.map(([k,n,v])=>field('dt-'+k,n,v,'number','step="any"')).join('');$('dt-result').innerHTML='';
 };
 on('dt-mode','change',fields);fields();
 on('dt-calc','click',()=>action(async()=>{let d={mode:$('dt-mode').value};$('dt-fields').querySelectorAll('input').forEach(i=>d[i.id.slice(3)]=i.value===''?null:Number(i.value));
 const r=await api('drivetrain',d);$('dt-result').innerHTML=table(['Quantity','Calculated value'],Object.entries(r.result).map(([k,v])=>[k.replaceAll('_',' '),v]));}));
}
let alarmEdit=-1;
function alarmPage(){
 const rules=cfg.vibration_alarms||[],editor=isEngineer();
 $('main').innerHTML=pagehead('Vibration alarms','Independent channel RMS monitoring · not a safety interlock')+
 panel('Live alarms','<div id="alarm-live" class="panelbody"></div>')+
 panel('Alarm history','<div id="alarm-events" class="panelbody"></div>')+
 (editor?panel('Alarm configuration','<div class="panelbody formgrid"><div class="full">'+sel('alarm-rule','Rule',[[-1,'New rule'],...rules.map((r,i)=>[i,r.name])],alarmEdit)+'</div><div class="full formgrid" id="alarm-fields"></div><div class="full row">'+btn('alarm-save','Save rule','primary')+btn('alarm-delete','Delete rule')+'</div><div class="full note">All amplitudes are native g RMS. An empty operating parameter applies the rule unconditionally. Scoped rules require complete, stable telegram context; outside range or missing context is not reported as a healthy measurement.</div></div>'):'');
 if(editor){
 const fields=()=>{alarmEdit=Number($('alarm-rule').value);const r=rules[alarmEdit]||{name:'',channel:1,enabled:true,warning:0.5,critical:1,rpm_id:'',load_id:'',gear_id:'',rpm_min:600,rpm_max:2500,load_min:0,load_max:3000,gear_value:1};
 const tags=[['','Any'],...cfg.tags.map(t=>[meta(t).id,t])];
 $('alarm-fields').innerHTML=field('alarm-name','Name',r.name)+sel('alarm-channel','Channel',Array.from({length:6},(_,i)=>[i+1,'CH '+(i+1)]),r.channel)+check('alarm-enabled','Enabled',r.enabled)+field('alarm-warning','Warning (g RMS)',r.warning,'number','step="any"')+field('alarm-critical','Critical (g RMS)',r.critical,'number','step="any"')+
 sel('alarm-rpm','RPM parameter',tags,r.rpm_id||'')+field('alarm-rpm-min','RPM minimum',r.rpm_min??600,'number')+field('alarm-rpm-max','RPM maximum',r.rpm_max??2500,'number')+
 sel('alarm-load','Load parameter',tags,r.load_id||'')+field('alarm-load-min','Load minimum',r.load_min??0,'number')+field('alarm-load-max','Load maximum',r.load_max??3000,'number')+
 sel('alarm-gear','Gear parameter',tags,r.gear_id||'')+field('alarm-gear-value','Gear number',r.gear_value??1,'number');
 };
 on('alarm-rule','change',fields);fields();
 on('alarm-save','click',()=>action(async()=>{const c=clone(cfg),v={name:$('alarm-name').value,channel:+$('alarm-channel').value,enabled:$('alarm-enabled').checked,warning:+$('alarm-warning').value,critical:+$('alarm-critical').value,rpm_id:$('alarm-rpm').value,load_id:$('alarm-load').value,gear_id:$('alarm-gear').value,rpm_min:+$('alarm-rpm-min').value,rpm_max:+$('alarm-rpm-max').value,load_min:+$('alarm-load-min').value,load_max:+$('alarm-load-max').value,gear_value:+$('alarm-gear-value').value};if(alarmEdit<0)c.vibration_alarms.push(v);else c.vibration_alarms[alarmEdit]=v;alarmEdit=-1;await save(c)}));
 on('alarm-delete','click',()=>action(async()=>{if(alarmEdit<0)return;const c=clone(cfg);c.vibration_alarms.splice(alarmEdit,1);alarmEdit=-1;await save(c)}));
 }alarmStatus();
}
function alarmStatus(){
 if(!$('alarm-live'))return;const a=state.alarms||{active:[],events:[]};
 $('alarm-live').innerHTML=table(['Rule','Channel','RMS (g)','State','Acknowledged'],a.active.map(r=>[r.name,r.channel,r.rms,r.state,r.acknowledged?'Yes':'No']));
 const events=a.events.slice(-100).reverse();
 $('alarm-events').innerHTML=table(['Time','Rule','Channel','State','RMS (g)','Ack'],events.map(r=>[new Date(r.timestamp*1000).toLocaleString(),r.name,r.channel,r.state,r.rms,r.acknowledged?'Yes':'No']));
 if(canControl())$('alarm-events').querySelectorAll('tbody tr').forEach((tr,i)=>{const e=events[i];if(!e.acknowledged&&['WARNING','CRITICAL'].includes(e.state)){const b=document.createElement('button');b.textContent='Acknowledge';b.onclick=()=>action(async()=>{await api('ack',{id:e.id});await poll()});tr.lastElementChild.replaceChildren(b)}});
}
function sweepPage(){
 const s=cfg.simulator_sweep;
 $('main').innerHTML=pagehead('Simulator sweep','Automatic triangular speed profile · simulator only')+
 panel('Profile','<div class="panelbody formgrid">'+check('sweep-enable','Enable speed sweep',s.enabled)+field('sweep-lo','Minimum RPM',s.min,'number')+field('sweep-hi','Maximum RPM',s.max,'number')+field('sweep-seconds','Full sweep period (s)',s.seconds,'number')+'<div class="full note">Applies to the next simulated test. Does not send a setpoint to LabVIEW or hardware.</div><div class="form-actions">'+btn('sweep-save','Save sweep','primary')+'</div></div>');
 on('sweep-save','click',()=>action(async()=>{const c=clone(cfg);c.simulator_sweep={enabled:$('sweep-enable').checked,min:+$('sweep-lo').value,max:+$('sweep-hi').value,seconds:+$('sweep-seconds').value};await save(c)}));
}
function playbackUnits(a){
 const unit=$('pb-unit')?.value;if(!unit||unit==='native'||!a.series.length)return a;
 const kind=a.series[0].name.split('_CH')[0];if(!['raw','fft','power','envelope'].includes(kind))return a;
 const view=kind==='raw'?'Vibration Data':kind==='power'?'Power Spectrum':kind==='envelope'?'BMF':'FFT';
 const series=a.series.map(s=>{const r=vibrationDisplay({plot:{x:s.x,y:[s.y]}},view,{unit,mode:'Power'});return {...s,name:s.name.split(' (')[0]+' · '+r.yUnit,y:r.plot.y[0]}});
 return {...a,series};
}
