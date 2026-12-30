import math

def merge_intervals(intervals):
    if not isinstance(intervals, (list, tuple)):
        raise ValueError('intervals must be a list or tuple')
    parsed = []
    for iv in intervals:
        if not isinstance(iv, (list, tuple)) or len(iv) != 2:
            raise ValueError('Each interval must be a list or tuple of length 2')
        s, e = iv[0], iv[1]
        if isinstance(s, bool) or isinstance(e, bool):
            raise ValueError('bool is not allowed')
        if not isinstance(s, (int, float)) or not isinstance(e, (int, float)):
            raise ValueError('Endpoints must be int or float')
        if math.isnan(s) or math.isnan(e) or math.isinf(s) or math.isinf(e):
            raise ValueError('NaN and infinity are not allowed')
        if s > e:
            raise ValueError('start must not be greater than end')
        if s == e:
            continue
        parsed.append([s, e])
    parsed.sort(key=lambda x: x[0])
    result = []
    for s, e in parsed:
        if result and s < result[-1][1]:
            if e > result[-1][1]:
                result[-1][1] = e
        else:
            result.append([s, e])
    return result