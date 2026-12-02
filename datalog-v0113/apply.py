"""Apply row-wise prognosis CSV logging after V0.11.2."""
from pathlib import Path
import sys
root=Path(sys.argv[1]);here=Path(__file__).parent
def replace(file,pairs):
    p=root/file;s=p.read_text(encoding='utf-8')
    for a,b in pairs:
        if s.count(a)!=1:raise RuntimeError(f'{file}: expected one anchor {a[:100]!r}; got {s.count(a)}')
        s=s.replace(a,b)
    p.write_text(s,encoding='utf-8')
(root/'wide_report.py').write_bytes((here/'wide_report.py').read_bytes())
(root/'tests/test_wide_report.py').write_bytes((here/'test_wide_report.py').read_bytes())
replace('rotation.py',[
 ('from security_utils import safe_csv_cell','from security_utils import safe_csv_cell\nfrom wide_report import WideReport, A_FIELDS, B_FIELDS, readable_timestamp, cell'),
 ('writers={};td=None;tdfile=None;tdpath=None;part=0;started=0;segments=0;checked=0','writers={};td=None;tdfile=None;tdpath=None;part=0;started=0;segments=0;checked=0\n    report_a=WideReport(A_FIELDS);report_b=WideReport(B_FIELDS)'),
 ("""                write('prognosis_a',['timestamp','parameter','current','min','max','mean','std','slope_per_s','status'],[(stamp,*r) for r in rows])
                write('prognosis_b',['timestamp','relationship','correlation'],[(stamp,*r) for r in rel])
                write('usage',['timestamp','running_s','revolutions','overload_s','missing','records'],[(stamp,*[u.get(x,'') for x in ('running_s','revolutions','overload_s','missing','records')])])""",
 """                for name,report,values in [('prognosis_a',report_a,rows),('prognosis_b',report_b,rel)]:
                    encoded=report.encode(stamp,values)
                    if encoded is not None:
                        header,row=encoded
                        write(name,header,[row])
                if u:
                    fields=['running_s','revolutions','overload_s','missing','records']
                    write('usage',['datetime_local','timestamp',*fields],[[readable_timestamp(stamp),float(stamp),*[cell(u.get(x,'')) for x in fields]]])""")
])
replace('playback.py',[
 ("n=[x for x in h if x!='timestamp'];k='csv'","n=[x for x in h if x not in ('timestamp','datetime_local') and not x.endswith(' | Status')];k='csv'")
])
replace('ui/index.html',[
 ('Condition Monitoring 0.11.2','Condition Monitoring 0.11.3'),
 ('CM · v0.11.2','CM · v0.11.3')
])
replace('launcher.py',[("VERSION='0.11.2'","VERSION='0.11.3'")])
replace('ui/app.js',[
 ('Prognosis A/B & usage · CSV','Prognosis A/B & usage · row-wise CSV')
])
print('V0.11.3 row-wise prognosis logging applied')
