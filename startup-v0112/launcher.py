"""Native animated splash before importing the monitoring engine."""
import sys
import time
import math
import queue
import threading
from pathlib import Path
import json

BASE=Path(getattr(sys,'_MEIPASS',Path(__file__).parent))
VERSION='0.11.2'

def splash(initialize,minimum=1.4,observe=None):
    import tkinter as tk
    from tkinter import messagebox
    root=tk.Tk()
    root.withdraw()
    root.title('Dynaspede Condition Monitoring')
    root.overrideredirect(True)
    root.configure(bg='#101e30')
    root.attributes('-topmost',True)
    width,height=570,300
    root.geometry(f'{width}x{height}+{max(0,(root.winfo_screenwidth()-width)//2)}+{max(0,(root.winfo_screenheight()-height)//2)}')
    canvas=tk.Canvas(root,width=width,height=height,bg='#101e30',highlightthickness=1,highlightbackground='#41546b')
    canvas.pack(fill='both',expand=True)
    logo=tk.PhotoImage(file=str(BASE/'assets/dynaspede.png'))
    if logo.width()>96:
        scale=max(1,math.ceil(logo.width()/80))
        logo=logo.subsample(scale,scale)
    canvas.create_image(30,31,image=logo,anchor='nw')
    canvas.create_text(112,40,text='DYNASPEDE',anchor='nw',font=('Segoe UI',22,'bold'),fill='#ffffff')
    canvas.create_text(114,78,text='Dynaspede Integrated Systems Pvt. Ltd.',anchor='nw',font=('Segoe UI',10),fill='#b9c8da')
    canvas.create_text(30,126,text='Condition Monitoring',anchor='nw',font=('Segoe UI',23,'bold'),fill='#ffffff')
    canvas.create_text(32,166,text='VIBRATION  /  ANALYSIS  /  PROGNOSIS',anchor='nw',font=('Segoe UI',9),fill='#9cb0c8')
    for y in (198,214,230):
        canvas.create_line(32,y,538,y,fill='#26384e')
    wave=canvas.create_line(32,214,538,214,fill='#ff671d',width=2,smooth=True)
    canvas.create_rectangle(32,248,538,252,fill='#293b50',outline='')
    progress=canvas.create_rectangle(32,248,110,252,fill='#ff671d',outline='')
    status=canvas.create_text(32,265,text='Initializing monitoring engine…',anchor='nw',font=('Segoe UI',10),fill='#dce6f2')
    canvas.create_text(538,267,text='v'+VERSION,anchor='ne',font=('Segoe UI',9),fill='#9cb0c8')
    result=queue.Queue(maxsize=1)
    started=time.monotonic();frames=0;finished=None;last_phase=None
    def worker():
        try:result.put((True,initialize()))
        except BaseException as exc:result.put((False,exc))
    def tick():
        nonlocal frames,finished,last_phase
        elapsed=time.monotonic()-started;phase=elapsed*5
        points=[]
        for i in range(170):
            x=32+i*506/169
            envelope=.45+.55*math.sin(i*.038-phase*.65)**2
            y=214+envelope*(11*math.sin(i*.24-phase)+4*math.sin(i*.79+phase*1.4))
            points.extend((x,y))
        canvas.coords(wave,*points)
        p=(elapsed*180)%584-78
        canvas.coords(progress,32+max(0,p),248,32+min(506,p+78),252)
        frames+=1;last_phase=phase
        if finished is None:
            try:finished=result.get_nowait()
            except queue.Empty:pass
        if finished is not None:
            canvas.itemconfigure(status,text='Opening application…' if finished[0] else 'Startup error')
            if elapsed>=minimum:
                if observe:observe(root,canvas,{'frames':frames,'elapsed':elapsed,'logo_loaded':logo.width()>0,'phase':last_phase})
                root.destroy();return
        root.after(33,tick)
    root.deiconify()
    root.update_idletasks()
    root.after(0,lambda:threading.Thread(target=worker,daemon=True,name='Startup').start())
    root.after(0,tick)
    root.mainloop()
    if finished is None:raise RuntimeError('Startup interrupted')
    if not finished[0]:raise finished[1]
    return finished[1]

def main():
    # Existing automated server mode deliberately bypasses GUI startup.
    if '--browser' in sys.argv or '--help' in sys.argv or '-h' in sys.argv:
        import web_desktop
        return web_desktop.main()
    if '--splash-smoke' in sys.argv:
        i=sys.argv.index('--splash-smoke')
        target=Path(sys.argv[i+1])
        def observe(root,canvas,metrics):
            metrics['visible']=bool(root.winfo_viewable())
            target.write_text(json.dumps(metrics),encoding='utf-8')
        splash(lambda:time.sleep(.4),minimum=1.4,observe=observe)
        return
    def initialize():
        import web_desktop
        return web_desktop,web_desktop.prepare()
    try:
        module,prepared=splash(initialize)
        module.main(prepared)
    except Exception as exc:
        import tkinter as tk
        from tkinter import messagebox
        root=tk.Tk();root.withdraw()
        try:messagebox.showerror('Condition Monitoring — startup error',str(exc),parent=root)
        finally:root.destroy()
        raise

if __name__=='__main__':main()
