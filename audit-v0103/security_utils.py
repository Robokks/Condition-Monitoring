"""Helpers shared by HTTP boundary, recorder and playback."""
from urllib.parse import urlparse

def reject_constant(value):
    raise ValueError('Non-finite JSON number: '+value)

def safe_csv_cell(value):
    # Numeric DSP results remain numeric. Only user-controlled text is escaped.
    if isinstance(value,str) and value and (value[0] in "'\t\r\n" or value.lstrip(' \t\r\n').startswith(('=','+','-','@'))):
        return "'"+value
    return value

def validate_dstp_url(value):
    if not isinstance(value,str) or not 1<=len(value)<=2048 or any(ord(c)<32 for c in value):
        raise ValueError('Invalid DataSocket URL')
    u=urlparse(value)
    if u.scheme.lower()!='dstp' or not u.hostname or u.username or u.password or not u.path.strip('/') or u.fragment:
        raise ValueError('Use dstp://host/tag for live DataSocket acquisition')
    if u.port is not None and not 1<=u.port<=65535:raise ValueError('Invalid DataSocket port')
    return value
