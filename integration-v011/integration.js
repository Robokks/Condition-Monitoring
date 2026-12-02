/* Presentation units only; native g waveform and TDMS are unchanged. */
const VIB_UNITS=[['g_peak','g peak'],['g_rms','g RMS'],['si_peak','m/s² peak'],['si_rms','m/s² RMS'],['mg_peak','mg peak'],['mg_rms','mg RMS'],['db_g','dB re 1 g RMS'],['db_si','dB re 1 m/s² RMS'],['db_micro','dB re 1 µm/s² RMS']];
function vibrationDisplay(s,page,o){
 const unit=VIB_UNITS.some(x=>x[0]===o.unit)?o.unit:'g_peak',db=unit.startsWith('db_'),rms=db||unit.endsWith('_rms');
 const factor=unit.startsWith('si_')||unit==='db_si'||unit==='db_micro'?9.80665:unit.startsWith('mg_')?1000:1;
 const base=factor===9.80665?'m/s²':factor===1000?'mg':'g',ref=unit==='db_micro'?1e-6:1,refLabel=unit==='db_micro'?'1 µm/s²':'1 '+base;
 const raw=page==='Vibration Data',power=page==='Power Spectrum',band=o.mode==='PSD'?'Hz':'bin';
 const finite=v=>typeof v==='number'&&Number.isFinite(v),dbval=(v,k)=>v>0?k*Math.log10(v):null;
 const amp=(v,endpoint=false)=>{if(!finite(v))return null;const a=v*factor*(rms&&!endpoint?Math.SQRT1_2:1);return db?dbval(a/ref,20):a};
 const rmsValue=v=>!finite(v)?null:db?dbval(v*factor/ref,20):v*factor,linear=v=>finite(v)?v*factor:null;
 const spec=db?'dB re '+refLabel+' RMS':base+(rms?' RMS':' peak'),sq=factor===9.80665?'(m/s²)²':base+'²';
 const result={...s,rmsUnit:db?'dB re '+refLabel+' RMS':base+' RMS',peakUnit:base+' peak',
 yUnit:raw?base+' (instantaneous)':power?(db?'dB re ('+refLabel+')²/'+band:sq+'/'+band):spec+(page==='BMF'?(s.bmf_raw_fallback?' (raw FFT)':' (envelope)'):''),
 featureUnit:spec,dbAxis:db&&!raw};
 if(s.rms)result.rms=s.rms.map(rmsValue);
 if(s.peak)result.peak=s.peak.map(linear);
 if(s.plot){const x=s.plot.x;result.plot={...s.plot,y:s.plot.y.map(row=>row.map((v,i)=>{
 if(raw)return linear(v);
 if(power){if(!finite(v))return null;return db?dbval(v*factor*factor/(ref*ref),10):v*factor*factor}
 return amp(v,x[i]===0||x[i]===5000);
 }))}}
 if(s.features)result.features=s.features.map(f=>{const a=f.slice();a[6]=amp(a[6]);return a});
 return result;
}
function labviewControlPage(){
 const c=cfg.labview_control||{enabled:false,csv_path:'',source:'DataSocket'};
 $('main').innerHTML=pagehead('LabVIEW test control','One-way CSV command interface · no acknowledgement or return handshake')+
 panel('Command source','<div class="panelbody formgrid">'+check('lv-enabled','Enable external test control',c.enabled)+field('lv-path','Absolute CSV file path',c.csv_path)+sel('lv-source','Acquisition source',['DataSocket','Simulator'],c.source)+
 '<div class="full note">Create an initial STOP snapshot before enabling. Replace the CSV atomically with increasing command IDs; hold each command for at least two seconds. START captures the filename prefix. STOP must match the active test ID. Configure recording separately.</div><div class="full"><code>command_id,test_id,command,file_name</code><pre>100,T001,STOP,\n101,T002,START,GB_Endurance_001\n102,T002,STOP,</pre><small>Examples are separate snapshots, not three rows in one file. No data is written back.</small></div><div class="form-actions">'+btn('lv-save','Save LabVIEW control','primary')+'</div></div>')+
 panel('Live command status','<div id="lv-status" class="panelbody"></div>');
 on('lv-save','click',()=>action(async()=>{let c=clone(cfg);c.labview_control={enabled:$('lv-enabled').checked,csv_path:$('lv-path').value,source:$('lv-source').value};await save(c)}));
 integrationStatus();
}
function systemMonitorPage(){
 $('main').innerHTML=pagehead('System monitor','Resource monitoring · one-second sampling, independent of acquisition')+
 '<div id="sys-metrics" class="metrics"></div>'+panel('Storage and acquisition diagnostics','<div id="sys-details" class="panelbody"></div>');integrationStatus();
}
function integrationStatus(){
 const s=state.system||{},lv=state.labview_control||{};
 const gb=x=>Number.isFinite(x)?fmt(x/1024**3)+' GiB':'—',mb=x=>Number.isFinite(x)?fmt(x/1024**2)+' MiB':'—',rate=x=>Number.isFinite(x)?fmt(x/1024**2)+' MiB/s':'—',pct=x=>Number.isFinite(x)?fmt(x)+'%':'—';
 if($('sys-metrics'))$('sys-metrics').innerHTML=[
 ['System CPU',pct(s.cpu_percent),s.cpu_warning?'HIGH · ≥85%':'Warning at 85%'],['Application CPU',pct(s.app_cpu_percent),'Share of all logical cores'],
 ['System RAM',pct(s.ram_percent),s.ram_warning?'HIGH · ≥90%':gb(s.ram_available_bytes)+' available'],['Application RAM',mb(s.app_ram_bytes),'Resident memory'],
 ['Disk usage',pct(s.disk_percent),s.disk_warning?'LOW SPACE / HIGH USAGE':gb(s.disk_free_bytes)+' free'],['Disk read / write',rate(s.disk_read_bps),rate(s.disk_write_bps)]
 ].map(x=>metric(...x)).join('');
 if($('sys-details'))$('sys-details').innerHTML=table(['Item','Value'],[
 ['Recording volume',s.disk_path||'—'],['Total space',gb(s.disk_total_bytes)],['Free space',gb(s.disk_free_bytes)],
 ['System disk write rate',rate(s.disk_write_bps)],['Queue drops',state.dropped||0],['Log drops',state.log_drops||0],
 ['Last sample',s.timestamp?new Date(s.timestamp*1000).toLocaleString():'Waiting for sample'],['Resource error',s.disk_error||s.error||'None']]);
 if($('lv-status'))$('lv-status').innerHTML=table(['Item','Value'],[
 ['Mode',lv.enabled?'LabVIEW CSV':'Manual'],['Status',lv.status||'Waiting'],['Command ID',lv.command_id??'—'],
 ['Active test',lv.test_id||'—'],['Recording prefix',lv.file_name||'—'],['Missed command IDs',lv.missed_ids||0],
 ['Last valid read',lv.last_seen?new Date(lv.last_seen*1000).toLocaleString():'—'],['Error',lv.error||'None']]);
}
