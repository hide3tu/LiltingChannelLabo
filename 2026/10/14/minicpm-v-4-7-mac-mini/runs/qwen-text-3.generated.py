import math

def merge_intervals(intervals):
    if not isinstance(intervals, (list, tuple)):
        raise ValueError('intervals must be a list or tuple')
    parsed = []
    for iv in intervals:
        if not isinstance(iv, (list, tuple)) or len(iv) != 2:
            raise ValueError('Each interval must be a list or tuple of length 2')
        s, e = iv[0], iv[1]
        if type(s) is bool or type(e) is bool:
            raise ValueError('bool endpoints are not allowed')
        if not isinstance(s, (int, float)) or not isinstance(e, (int, float)):
            raise ValueError('Endpoints must be int or float')
        if math.isnan(s) or math.isnan(e) or math.isinf(s) or math.isinf(e):
            raise ValueError('Endpoints must be finite numbers')
        if s > e:
            raise ValueError('start must be <= end')
        if s == e:
            continue
        parsed.append((s, e))
    parsed.sort(key=lambda x: x[0])
    result = []
    for s, e in parsed:
        if result and s < result[-1][1]:
            if e > result[-1][1]:
                result[-1] = [result[-1][0], e]
        else:
            result.append([s, e])
    return result