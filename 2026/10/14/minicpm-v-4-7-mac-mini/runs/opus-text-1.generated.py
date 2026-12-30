import math


def merge_intervals(intervals):
    if not isinstance(intervals, (list, tuple)):
        raise ValueError("intervals must be a list or tuple")
    cleaned = []
    for iv in intervals:
        if not isinstance(iv, (list, tuple)) or len(iv) != 2:
            raise ValueError("each interval must be a list or tuple of length 2")
        s, e = iv[0], iv[1]
        for x in (s, e):
            if isinstance(x, bool) or not isinstance(x, (int, float)):
                raise ValueError("endpoints must be int or float")
            if isinstance(x, float) and not math.isfinite(x):
                raise ValueError("endpoints must be finite")
        if s > e:
            raise ValueError("start must not exceed end")
        if s < e:
            cleaned.append((s, e))
    cleaned.sort(key=lambda p: (p[0], p[1]))
    result = []
    for s, e in cleaned:
        if result and s < result[-1][1]:
            if e > result[-1][1]:
                result[-1][1] = e
        else:
            result.append([s, e])
    return result
