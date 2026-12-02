"""Wide, Excel-readable prognosis records. A schema is fixed by the first valid report."""
from datetime import datetime, timezone
import math
from numbers import Real

A_FIELDS=('Current','Min','Max','Mean','Std Dev','Slope per s','Status')
B_FIELDS=('Correlation',)

def readable_timestamp(stamp):
    stamp=float(stamp)
    if not math.isfinite(stamp):raise ValueError('Invalid prognosis timestamp')
    return datetime.fromtimestamp(stamp,timezone.utc).astimezone().isoformat(sep=' ',timespec='milliseconds')

def cell(value):
    if isinstance(value,Real) and not math.isfinite(float(value)):return ''
    return '' if value is None else value

class WideReport:
    def __init__(self,fields):
        self.fields=tuple(fields);self.names=None
    def encode(self,stamp,rows):
        """Return a stable header and exactly one data row; skip empty reports."""
        if not rows:return None
        by_name={}
        for name,*values in rows:
            if not isinstance(name,str) or not name or name in by_name or len(values)!=len(self.fields):
                raise ValueError('Invalid prognosis report schema')
            by_name[name]=values
        if self.names is None:self.names=tuple(by_name)
        if any(n not in self.names for n in by_name):
            raise ValueError('Prognosis parameters changed during recording; start a new test')
        header=['datetime_local','timestamp']+[f'{name} | {field}' for name in self.names for field in self.fields]
        values=[cell(v) for n in self.names for v in by_name.get(n,['']*len(self.fields))]
        return header,[readable_timestamp(stamp),float(stamp),*values]
