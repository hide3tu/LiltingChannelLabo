import math

def merge_intervals(intervals):
    if not isinstance(intervals, (list, tuple)):
        raise ValueError("intervals must be a list or tuple")
    parsed = []
    for iv in intervals:
        if not isinstance(iv, (list, tuple)) or len(iv) != 2:
            raise ValueError("Each interval must be a list or tuple of length 2")
        s, e = iv[0], iv[1]
        for v in (s, e):
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise ValueError("Endpoints must be int or float, not bool")
            if math.isnan(v) or math.isinf(v):
                raise ValueError("Endpoints must be finite numbers")
        if s > e:
            raise ValueError("start must not be greater than end")
        if s == e:
            continue
        parsed.append([float(s), float(e)])
    parsed.sort(key=lambda x: x[0])
    result = []
    for s, e in parsed:
        if result and s < result[-1][1]:
            if e > result[-1][1]:
                result[-1][1] = e
        else:
            result.append([s, e])
    out = []
    for s, e in result:
        si = int(s) if s == int(s) else s
        ei = int(e) if e == int(e) else e
        out.append([si, ei])
    return out