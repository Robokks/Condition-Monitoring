"""Run an actual simulated session and log resource and data-quality measurements."""
import argparse,csv,time,tempfile,json
from pathlib import Path
import psutil
from web_desktop import Runtime
def run(seconds,output):
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='cm-endurance-') as tmp:
        rt=Runtime(Path(tmp)/'profile');c=rt.c
        c['recording'].update(folder=str(output/'recordings'),raw=True,telegram=True,prognosis=True,rotate_mb=50)
        rt.save(c);rt.start('Simulator');session=rt.session;start=time.monotonic();p=psutil.Process()
        try:
            with (output/'resources.csv').open('w',newline='',encoding='utf-8') as f:
                w=csv.writer(f);w.writerow(['elapsed_s','cpu_percent','rss_bytes','frame','queue_drops','log_drops','telegram_gaps','wave_gaps','error','log_error'])
                while time.monotonic()-start<seconds:
                    time.sleep(1);s=rt.state('status');w.writerow([round(time.monotonic()-start,3),p.cpu_percent(),p.memory_info().rss,s['frame'],s['dropped'],s['log_drops'],s['telegram_gaps'],s['wave_gaps'],s['error'],s['log_error']]);f.flush()
                    if not s['running'] or s['error'] or s['log_error']:raise RuntimeError('Acquisition/recording failure: '+str(s['error'] or s['log_error']))
        finally:
            rt.stop();session.rx.join(10);session.work.join(30)
        assert not session.rx.is_alive() and not session.work.is_alive(),'Shutdown timeout'
        assert not session.recorder.error and not session.last_error
        assert session.dropped==0 and session.recorder.dropped==0,'Dropped records'
        assert session.proc.gaps==0 and session.wgaps==0,'Missing sequence records'
        assert session.wseq is not None and session.wseq>=max(1,int(seconds)-5),'Insufficient vibration frames'
        report={'requested_seconds':seconds,'elapsed_seconds':time.monotonic()-start,'last_frame':session.wseq,'queue_drops':session.dropped,'recording_drops':session.recorder.dropped,'telegram_gaps':session.proc.gaps,'wave_gaps':session.wgaps}
        (output/'summary.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print('Endurance PASS',report)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seconds',type=int,default=60);p.add_argument('--output',required=True);a=p.parse_args()
    if not 5<=a.seconds<=259200:raise ValueError('Duration must be 5 seconds to 72 hours')
    run(a.seconds,a.output)
